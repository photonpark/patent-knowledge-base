---
title: "자동화 스크립트 안내"
doc_type: "index"
domain: ["all"]
priority: 3
last_updated: "2026-12-30"
---

# 자동화 스크립트 (`scripts/`)

| 파일명 | 설명 | 실행 예시 |
|---|---|---|
| `fetch_patent_laws.py` | 국가법령정보 API로 특허법·시행령·시행규칙을 장·10조문 단위로 수집하고 각 `_index.md`를 자동 갱신 (`mst` 비교 증분 업데이트 지원) | `set LAW_API_OC=OC값` 후 `python scripts/fetch_patent_laws.py` (강제 재수집: `--force`) |
| `fetch_patent_precedents.py` | 국가법령정보 판례 API(`target=prec`)로 대법원·특허법원 공통 및 반도체 핵심 판례의 실제 사건번호·판시사항·판결요지 자동 수집 | `set LAW_API_OC=OC값` 후 `python scripts/fetch_patent_precedents.py` |
