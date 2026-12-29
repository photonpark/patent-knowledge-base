import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

import requests

# ==========================================
# 1. 환경 설정 (LAW_API_OC 환경변수 또는 직접 입력)
# ==========================================
OC_KEY = os.getenv("LAW_API_OC", "여기에_발급받은_OC_아이디_입력")

# 어느 작업 디렉터리에서 실행해도 patent-knowledge-base 루트를 가리킴
BASE_DIR = Path(__file__).resolve().parent.parent

# 수집 대상: (법령명, 저장 상대경로, 3단 비교 수집 여부)
TARGET_LAWS = [
    ("특허법", "01_core_laws/patent_act", True),
    ("특허법 시행령", "01_core_laws/patent_decree", False),
    ("특허법 시행규칙", "01_core_laws/patent_rules", False),
]

SEARCH_URL = "http://www.law.go.kr/DRF/lawSearch.do"
SERVICE_URL = "http://www.law.go.kr/DRF/lawService.do"
CHUNK_SIZE = 10  # 파일당 최대 조문 수 (토큰 절약용)
TODAY = datetime.now().strftime("%Y-%m-%d")


def clean_text(text: str | None) -> str:
    if not text:
        return ""
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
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


def is_already_latest(out_dir: Path, law_name: str, mst: str) -> bool:
    """해당 법령의 최신 MST가 이미 저장되어 있는지 확인합니다."""
    if not out_dir.exists():
        return False
    law_prefix = re.sub(r"\s+", "_", law_name)
    for md_file in out_dir.glob(f"{law_prefix}_*.md"):
        head = md_file.read_text(encoding="utf-8", errors="ignore")[:600]
        if f'mst: "{mst}"' in head or f"mst: {mst}" in head:
            return True
    return False


def get_law_mst(law_name: str) -> dict | None:
    """법령명으로 현행 법령의 일련번호(MST)와 기본 메타정보를 조회합니다."""
    params = {
        "OC": OC_KEY,
        "target": "law",
        "type": "XML",
        "query": law_name,
        "display": 100,
    }
    resp = fetch_with_retry(SEARCH_URL, params=params, timeout=15)
    root = ET.fromstring(resp.text)

    for law in root.findall(".//law"):
        name = clean_text(law.findtext("법령명한글"))
        if name == law_name:
            return {
                "mst": clean_text(law.findtext("법령일련번호")),
                "id": clean_text(law.findtext("법령ID")),
                "name": name,
                "effective_date": clean_text(law.findtext("시행일자")),
                "promulgation_no": clean_text(law.findtext("공포번호")),
                "kind": clean_text(law.findtext("법령구분명")),
            }
    return None


def fetch_law_detail(mst: str) -> list[dict]:
    """법령 일련번호(MST)로 전체 조문(장, 조, 가지번호, 항, 호, 목)을 추출합니다."""
    params = {
        "OC": OC_KEY,
        "target": "law",
        "type": "XML",
        "MST": mst,
    }
    resp = fetch_with_retry(SERVICE_URL, params=params, timeout=25)
    root = ET.fromstring(resp.text)

    articles = []
    current_chapter = "총칙"

    for unit in root.findall(".//조문단위"):
        jo_gubun = clean_text(unit.findtext("조문여부"))
        jo_content = clean_text(unit.findtext("조문내용"))

        # 장(章) 제목 갱신
        if jo_gubun == "전문" and ("장 " in jo_content or "장(" in jo_content):
            current_chapter = jo_content
            continue

        if jo_gubun != "조문":
            continue

        jo_num = clean_text(unit.findtext("조문번호"))
        jo_branch = clean_text(unit.findtext("조문가지번호"))
        full_jo_num = f"{jo_num}의{jo_branch}" if jo_branch else jo_num
        jo_title = clean_text(unit.findtext("조문제목"))

        lines = [jo_content]
        for hang in unit.findall(".//항"):
            hang_txt = clean_text(hang.findtext("항내용"))
            if hang_txt:
                lines.append(f"  {hang_txt}")
            for ho in hang.findall(".//호"):
                ho_txt = clean_text(ho.findtext("호내용"))
                if ho_txt:
                    lines.append(f"    - {ho_txt}")
                for mok in ho.findall(".//목"):
                    mok_txt = clean_text(mok.findtext("목내용"))
                    if mok_txt:
                        lines.append(f"      * {mok_txt}")

        articles.append({
            "chapter": current_chapter,
            "num": full_jo_num,
            "title": jo_title,
            "body": "\n".join(lines),
        })

    return articles


def fetch_three_tier_map(mst: str) -> dict[str, dict]:
    """3단 비교(법률-시행령-시행규칙) API를 호출해 조문별 위임 하위법령을 매핑합니다."""
    params = {
        "OC": OC_KEY,
        "target": "thdCmp",
        "type": "XML",
        "MST": mst,
    }
    try:
        resp = fetch_with_retry(SERVICE_URL, params=params, timeout=25)
        root = ET.fromstring(resp.text)
    except Exception:
        return {}

    mapping = {}
    for item in root.findall(".//삼단비교단위"):
        law_jo = clean_text(item.findtext("법률조문내용"))
        decree_jo = clean_text(item.findtext("시행령조문내용"))
        rule_jo = clean_text(item.findtext("시행규칙조문내용"))

        match = re.match(r"제(\d+)조(?:의(\d+))?", law_jo)
        if match:
            jo_key = f"{match.group(1)}의{match.group(2)}" if match.group(2) else match.group(1)
            mapping[jo_key] = {
                "decree": decree_jo,
                "rule": rule_jo,
            }
    return mapping


def format_jo_label(num_key: str) -> str:
    """'28의2' -> '제28조의2', '29' -> '제29조' 형태로 표준 조문 표기를 반환합니다."""
    if "의" in num_key:
        main_num, branch = num_key.split("의", 1)
        return f"제{main_num}조의{branch}"
    return f"제{num_key}조"


def save_law_markdown(meta: dict, articles: list[dict], three_tier: dict, rel_dir: str) -> list[str]:
    """수집된 조문을 장(章) 및 최대 10개 조문 단위로 분할 저장하고 목차 행을 반환합니다."""
    out_dir = BASE_DIR / rel_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    law_prefix = re.sub(r"\s+", "_", meta["name"])

    # 기존 구버전 분할 파일 정리 (개정 시 잔여 파일 방지)
    for old_file in out_dir.glob(f"{law_prefix}_*.md"):
        old_file.unlink()

    chapters: dict[str, list[dict]] = {}
    for art in articles:
        chapters.setdefault(art["chapter"], []).append(art)

    index_rows = []

    for idx, (chap_title, chap_articles) in enumerate(chapters.items(), start=1):
        safe_chap = re.sub(r"[^\w가-힣]+", "_", chap_title).strip("_")[:30]
        total_chunks = (len(chap_articles) + CHUNK_SIZE - 1) // CHUNK_SIZE

        for chunk_idx in range(total_chunks):
            chunk = chap_articles[chunk_idx * CHUNK_SIZE : (chunk_idx + 1) * CHUNK_SIZE]
            suffix = f"_{chunk_idx + 1:02d}" if total_chunks > 1 else ""
            filename = f"{law_prefix}_{idx:02d}{suffix}_{safe_chap}.md"
            file_path = out_dir / filename

            first_jo = format_jo_label(chunk[0]["num"])
            last_jo = format_jo_label(chunk[-1]["num"])
            jo_range = f"{first_jo} ~ {last_jo}"

            titles = [a["title"] for a in chunk if a["title"]]
            keywords_yaml = ", ".join(f'"{t}"' for t in titles[:15])
            keywords_summary = ", ".join(titles[:15])
            articles_yaml = ", ".join(f'"{meta["name"]} {format_jo_label(a["num"])}"' for a in chunk)

            chap_display = f"{chap_title} ({chunk_idx + 1}/{total_chunks})" if total_chunks > 1 else chap_title

            md_lines = [
                "---",
                f'title: "{meta["name"]} - {chap_display}"',
                'doc_type: "core_law"',
                'domain: ["all"]',
                f"related_articles: [{articles_yaml}]",
                f'law_name: "{meta["name"]}"',
                f'law_id: "{meta["id"]}"',
                f'mst: "{meta["mst"]}"',
                f'effective_date: "{meta["effective_date"]}"',
                f'promulgation_no: "{meta["promulgation_no"]}"',
                f"keywords: [{keywords_yaml}]",
                "priority: 3",
                f'last_updated: "{TODAY}"',
                "---",
                "",
                f"# {meta['name']} - {chap_display}",
                f"> 시행일: {meta['effective_date']} | 공포번호: 제{meta['promulgation_no']}호 | 범위: {jo_range}",
                "",
            ]

            for art in chunk:
                title_display = f" ({art['title']})" if art["title"] else ""
                md_lines.append(f"## {format_jo_label(art['num'])}{title_display}")
                md_lines.append("")
                md_lines.append("### 1. 조문 본문")
                md_lines.append(art["body"])
                md_lines.append("")

                sub = three_tier.get(art["num"])
                if sub and (sub.get("decree") or sub.get("rule")):
                    md_lines.append("### 2. 위임 시행령 및 시행규칙 (3단 비교)")
                    if sub.get("decree"):
                        md_lines.append(f"* **[시행령]** {sub['decree']}")
                    if sub.get("rule"):
                        md_lines.append(f"* **[시행규칙]** {sub['rule']}")
                    md_lines.append("")

            file_path.write_text("\n".join(md_lines), encoding="utf-8")
            index_rows.append(f"| `{filename}` | {chap_display} | {jo_range} | {keywords_summary[:60]} |")

    return index_rows


def write_law_index(meta: dict, rel_dir: str, rows: list[str]):
    """각 법령 폴더의 _index.md를 지식베이스 YAML 표준에 맞춰 갱신합니다."""
    out_dir = BASE_DIR / rel_dir
    index_path = out_dir / "_index.md"
    lines = [
        "---",
        f'title: "{meta["name"]} 조문 색인"',
        'doc_type: "core_law"',
        'domain: ["all"]',
        f'law_name: "{meta["name"]}"',
        f'mst: "{meta["mst"]}"',
        f'effective_date: "{meta["effective_date"]}"',
        "priority: 3",
        f'last_updated: "{TODAY}"',
        "---",
        "",
        f"# {meta['name']} 조문 색인",
        f"> 시행일: {meta['effective_date']} | 공포번호: 제{meta['promulgation_no']}호 | MST: `{meta['mst']}`",
        "",
        "| 파일명 | 장 구분 | 조문 범위 | 주요 조문 제목 |",
        "|---|---|---|---|",
        *rows,
        "",
    ]
    index_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    if "여기에_" in OC_KEY or not OC_KEY.strip():
        print("[ERROR] LAW_API_OC 환경변수를 설정하거나 스크립트 상단 OC_KEY를 입력해 주세요.")
        print("        예) cmd: set LAW_API_OC=발급받은OC값")
        return

    force = "--force" in sys.argv
    print(f"[INFO] 특허 법령 수집을 시작합니다 (저장 루트: {BASE_DIR})\n")

    for law_name, rel_dir, include_three_tier in TARGET_LAWS:
        print(f"[INFO] 조회 중: {law_name} ...")
        meta = get_law_mst(law_name)
        if not meta:
            print(f"  [WARN] '{law_name}' 현행 법령을 찾지 못했습니다.")
            continue

        out_dir = BASE_DIR / rel_dir
        if not force and is_already_latest(out_dir, meta["name"], meta["mst"]):
            print(f"  [SKIP] 최신 버전(MST: {meta['mst']}, 시행일: {meta['effective_date']}) 이미 존재")
            time.sleep(0.5)
            continue

        articles = fetch_law_detail(meta["mst"])
        three_tier = fetch_three_tier_map(meta["mst"]) if include_three_tier else {}
        rows = save_law_markdown(meta, articles, three_tier, rel_dir)
        write_law_index(meta, rel_dir, rows)

        print(f"  [OK]   {len(articles)}개 조문 -> {len(rows)}개 파일 저장 완료 ({rel_dir})")
        time.sleep(1.2)

    print("\n[DONE] 특허 법령 수집 및 색인 갱신이 완료되었습니다.")


if __name__ == "__main__":
    main()
