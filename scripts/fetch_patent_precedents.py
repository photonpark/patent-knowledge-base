import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import requests

# ==========================================
# 1. 환경 설정 (LAW_API_OC 환경변수 또는 직접 입력)
# ==========================================
OC_KEY = os.getenv("LAW_API_OC", "여기에_발급받은_OC_아이디_입력")
BASE_DIR = Path(__file__).resolve().parent.parent

SEARCH_URL = "http://www.law.go.kr/DRF/lawSearch.do"
SERVICE_URL = "http://www.law.go.kr/DRF/lawService.do"
TODAY = datetime.now().strftime("%Y-%m-%d")

# 수집 그룹 정의: (출력 상대경로, 제목, 도메인, 세부도메인, priority, [(주제명, 검색어, 최대건수), ...])
PRECEDENT_GROUPS = [
    (
        "02_core_guidelines/collected_core_precedents.md",
        "공통 특허 핵심 판례 모음 (API 자동 수집)",
        '["all"]',
        "[]",
        2,
        [
            ("진보성 - 사후적 고찰 금지 및 결합 동기", "사후적 고찰 진보성", 5),
            ("명세서 기재불비 - 청구범위 명확성 및 뒷받침요건", "명세서 기재불비", 5),
            ("수치한정 발명의 진보성 및 임계적 의의", "수치한정 진보성", 5),
            ("보정 범위 - 신규사항 추가 금지", "신규사항 보정", 5),
        ],
    ),
    (
        "03_domains/semiconductor/collected_semicon_precedents.md",
        "반도체(설비·패키지) 특허 판례 모음 (API 자동 수집)",
        '["semiconductor"]',
        '["equipment", "packaging"]',
        1,
        [
            ("반도체 설비 - 웨이퍼·챔버·공정 장치", "웨이퍼", 6),
            ("반도체 공정 - 식각·증착·세정", "반도체 식각", 6),
            ("반도체 공정 - 증착·플라즈마", "반도체 증착", 6),
            ("반도체 패키지 - 기판·적층·본딩·배선", "반도체 패키지", 6),
        ],
    ),
]


def clean_text(text: str | None) -> str:
    if not text:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def fetch_with_retry(url: str, params: dict, timeout: int = 20, retries: int = 3) -> requests.Response:
    """일시적 네트워크 오류나 429/503 응답 시 대기 후 재시도합니다."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code in (429, 503) and attempt < retries:
                time.sleep(2.5 * attempt)
                continue
            resp.raise_for_status()
            return resp
        except requests.RequestException:
            if attempt == retries:
                raise
            time.sleep(2.5 * attempt)
    raise RuntimeError("Unreachable")


def is_patent_case(court: str, case_no: str, ref_articles: str = "") -> bool:
    """대법원·특허법원의 실제 특허 관련 사건인지 필터링합니다."""
    valid_court = ("대법원" in court) or ("특허법원" in court)
    patent_code = bool(re.search(r"\d{4}[후허]\d+", case_no))
    mentions_patent = "특허법" in ref_articles
    return valid_court and (patent_code or mentions_patent)


def search_precedents(query: str, max_items: int = 5) -> list[dict]:
    """키워드로 판례 목록을 검색하고 대법원·특허법원 특허 사건만 추출합니다."""
    params = {
        "OC": OC_KEY,
        "target": "prec",
        "type": "XML",
        "query": query,
        "search": 2,  # 본문/요지 검색
        "display": 30,
    }
    resp = fetch_with_retry(SEARCH_URL, params=params, timeout=20)
    root = ET.fromstring(resp.text)

    results = []
    for item in root.findall(".//prec"):
        prec_id = clean_text(item.findtext("판례일련번호"))
        case_no = clean_text(item.findtext("사건번호"))
        court = clean_text(item.findtext("법원명"))
        case_name = clean_text(item.findtext("사건명"))
        decision_date = clean_text(item.findtext("선고일자"))

        if not prec_id or not is_patent_case(court, case_no):
            continue

        results.append({
            "id": prec_id,
            "case_no": case_no,
            "court": court,
            "case_name": case_name,
            "decision_date": decision_date,
        })
        if len(results) >= max_items:
            break

    return results


def fetch_precedent_detail(prec_id: str) -> dict | None:
    """판례 일련번호로 판시사항, 판결요지, 참조조문을 조회합니다."""
    params = {
        "OC": OC_KEY,
        "target": "prec",
        "type": "XML",
        "ID": prec_id,
    }
    resp = fetch_with_retry(SERVICE_URL, params=params, timeout=20)
    root = ET.fromstring(resp.text)

    case_no = clean_text(root.findtext(".//사건번호"))
    court = clean_text(root.findtext(".//법원명"))
    case_name = clean_text(root.findtext(".//사건명"))
    decision_date = clean_text(root.findtext(".//선고일자"))
    holdings = clean_text(root.findtext(".//판시사항"))
    summary = clean_text(root.findtext(".//판결요지"))
    ref_articles = clean_text(root.findtext(".//참조조문"))

    if not summary and not holdings:
        return None

    return {
        "id": prec_id,
        "case_no": case_no,
        "court": court,
        "case_name": case_name,
        "decision_date": decision_date,
        "holdings": holdings,
        "summary": summary,
        "ref_articles": ref_articles,
    }


def collect_group(
    rel_path: str,
    title: str,
    domain_yaml: str,
    sub_domain_yaml: str,
    priority: int,
    queries: list[tuple[str, str, int]],
):
    out_path = BASE_DIR / rel_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    seen_ids: set[str] = set()
    sections: list[str] = []
    all_case_numbers: list[str] = []
    total_count = 0

    for topic_title, query, max_items in queries:
        print(f"  [SEARCH] '{topic_title}' (query: {query}) ...")
        candidates = search_precedents(query, max_items=max_items * 2)
        topic_blocks = []

        for cand in candidates:
            if cand["id"] in seen_ids:
                continue
            detail = fetch_precedent_detail(cand["id"])
            time.sleep(0.7)
            if not detail:
                continue

            seen_ids.add(cand["id"])
            all_case_numbers.append(f"{detail['court']} {detail['case_no']}")
            total_count += 1

            block = [
                f"### {detail['court']} {detail['decision_date']} 선고 {detail['case_no']} 판결",
                f"* **사건명:** {detail['case_name']}",
                f"* **판례일련번호:** `{detail['id']}`",
            ]
            if detail["ref_articles"]:
                block.append(f"* **참조조문:** {detail['ref_articles']}")
            if detail["holdings"]:
                block.append("")
                block.append("#### 판시사항")
                block.append(detail["holdings"])
            if detail["summary"]:
                block.append("")
                block.append("#### 판결요지")
                block.append(detail["summary"])
            block.append("")

            topic_blocks.append("\n".join(block))
            if len(topic_blocks) >= max_items:
                break

        if topic_blocks:
            sections.append(f"## {topic_title}\n\n" + "\n---\n\n".join(topic_blocks))
        else:
            sections.append(f"## {topic_title}\n\n*(조건에 일치하는 대법원·특허법원 판례를 찾지 못했습니다.)*\n")

        time.sleep(0.8)

    cases_yaml = ", ".join(f'"{c}"' for c in all_case_numbers[:20])
    header = [
        "---",
        f'title: "{title}"',
        'doc_type: "precedent"',
        f"domain: {domain_yaml}",
        f"sub_domain: {sub_domain_yaml}",
        'related_articles: ["특허법 제29조", "특허법 제42조", "특허법 제47조"]',
        f"case_numbers: [{cases_yaml}]",
        f"priority: {priority}",
        f'last_updated: "{TODAY}"',
        "---",
        "",
        f"# {title}",
        f"> 국가법령정보 공동활용 Open API(`target=prec`)를 통해 수집된 검증 사건번호 판례 (총 {total_count}건, 갱신일: {TODAY})",
        "",
    ]

    out_path.write_text("\n".join(header) + "\n".join(sections), encoding="utf-8")
    print(f"  [OK]   총 {total_count}건 저장 완료 -> {rel_path}\n")


def main():
    if "여기에_" in OC_KEY or not OC_KEY.strip():
        print("[ERROR] LAW_API_OC 환경변수를 설정하거나 스크립트 상단 OC_KEY를 입력해 주세요.")
        print("        예) cmd: set LAW_API_OC=발급받은OC값")
        return

    print(f"[INFO] 특허 판례 자동 수집을 시작합니다 (저장 루트: {BASE_DIR})\n")
    for rel_path, title, domain_yaml, sub_domain_yaml, priority, queries in PRECEDENT_GROUPS:
        print(f"[INFO] 그룹 수집: {title}")
        collect_group(rel_path, title, domain_yaml, sub_domain_yaml, priority, queries)

    print("[DONE] 모든 특허 판례 수집이 완료되었습니다.")


if __name__ == "__main__":
    main()
