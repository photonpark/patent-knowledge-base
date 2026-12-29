---
title: "특허 출원 및 심사 대응 AI·실무자 공용 지식베이스 (INDEX)"
doc_type: "index"
domain: ["all"]
last_updated: "2026-12-30"
---

# 특허 출원 및 심사 대응 지식베이스 (INDEX)

## 1. AI 참조 규칙 (System Instruction)

1. **2단계 선택 탐색**: 질문의 성격과 기술 분야를 파악해 아래 **[지식 라우팅 테이블]**에서 관련 경로만 찾고, 해당 폴더의 `_index.md`를 먼저 확인해 필요한 파일 1~3개만 선택적으로 읽는다.
2. **참조 우선순위**:
   * **1순위 (`priority: 1`)**: 해당 기술 분야(`domain`)의 특화 심사기준·청구항 규칙·판례 (`03_domains/<domain>/`)
   * **2순위 (`priority: 2`)**: 공통 출원 절차·심사기준·공통 판례 (`02_core_guidelines/`)
   * **3순위 (`priority: 3`)**: 법률·시행령·시행규칙 원문 조항 (`01_core_laws/`)
3. **복수 영역 교차 확인**: 거절이유 대응(OA)처럼 법령·심사기준·판례가 함께 필요한 경우 관련 문서를 교차 확인한다.
4. **근거 명시 및 할루시네이션 금지**:
   * 모든 답변에는 근거가 된 **법령명·조항 번호·시행일** 또는 **심사기준 파트**를 명시한다.
   * **문서에 수록되지 않았거나 검증되지 않은 대법원/특허법원 사건번호를 임의로 생성(추측)하여 인용하지 않는다.**

---

## 2. 지식 라우팅 테이블

### A. 공통 기본 법령 (`01_core_laws/` - API 분할 수집 영역)

| 법령명 | 경로 | 핵심 다루는 내용 |
|---|---|---|
| **특허법** | `01_core_laws/patent_act/_index.md` | 특허요건(제29조), 공지예외(제30조), 선출원(제36조), 명세서(제42조), 보정(제47조), 분할(제52조), 심사·재심사·심판 |
| **특허법 시행령** | `01_core_laws/patent_decree/_index.md` | 우선심사 대상(제9조), 서류 제출·기간·절차 세부 기준 |
| **특허법 시행규칙** | `01_core_laws/patent_rules/_index.md` | 출원서·명세서·요약서·도면 작성 서식, 기간 연장, 전자출원 절차 |

### B. 공통 절차·심사기준·판례 (`02_core_guidelines/`)

| 문서명 | 파일 경로 | 핵심 다루는 내용 |
|---|---|---|
| **직접 출원 절차·기한·수수료** | `02_core_guidelines/part1_filing_procedure.md` | 공지예외(12개월/30일), 우선권(1년), 심사청구(3년), OA 연장(최대 4개월), 분할/재심사(3개월), 수수료 감면 |
| **명세서·청구범위·도면 기재요건** | `02_core_guidelines/part2_specification.md` | 특허법 제42조(실시가능요건, 명확성, 뒷받침요건), 제45조(단일성), 도면 부호 정합성 |
| **신규성·진보성 판단기준** | `02_core_guidelines/part3_patentability.md` | 특허법 제29조 신규성·진보성, 확대된 선출원, 수치한정·선택발명·결합발명 판단 |
| **보정·분할·분리·재심사 기준** | `02_core_guidelines/part4_amendment.md` | 2026 심사기준: 제47조 신규사항·최후거절 보정, 제51조 보정각하·일체불가분·삭제예외, 분할(제52조)·분리(제52조의2)·재심사(제67조의2) |
| **우선심사·초고속 우선심사 지침** | `02_core_guidelines/fast_track_notice.md` | 2026 심사기준: 반도체 첨단기술(러목), 초고속 우선심사(고시 제4조 제2항), 실시/실시준비, 소부장·신특허분류(너목) |
| **공통 핵심 판례 법리집** | `02_core_guidelines/key_precedents_law.md` | 사후적 고찰 금지, 결합 동기 부존재, 명확성 판단 기준 및 OA 의견서 인용 템플릿 |
| **공통 특허 판례 모음 (API)** | `02_core_guidelines/collected_core_precedents.md` | 대법원·특허법원 검증 사건번호 판시사항·판결요지 (`scripts/fetch_patent_precedents.py` 자동 수집) |

### C. 기술 분야별 특화 지식 (`03_domains/`)

| 기술 분야 | 폴더 경로 | 세부 분야 및 수록 문서 |
|---|---|---|
| **반도체 (Semiconductor)** | `03_domains/semiconductor/_index.md` | 설비(`equipment`), 패키지(`packaging`) — 2026 공식 심사실무가이드 O/X 사례집, 청구항 작성 규칙, 특화·API 검증 판례 |
| **신규 도메인 템플릿** | `03_domains/_template_domain/_index.md` | 타 기술 분야 확장 시 복사하여 사용하는 표준 템플릿 |

### D. 작업용 AI 프롬프트 템플릿 (`04_templates/`)

| 용도 | 파일 경로 | 설명 |
|---|---|---|
| **명세서·청구항 초안 작성** | `04_templates/01_idea_to_spec_prompt.md` | 발명 아이디어 → 청구항 구조·발명의 설명·도면 구성안 생성 |
| **청구항 자가 점검** | `04_templates/02_claim_review_prompt.md` | 제42조 기재불비, 선행기술 회피, 권리범위 과도 한정 여부 점검 |
| **OA 의견서·보정서 대응** | `04_templates/03_oa_response_prompt.md` | 거절이유 분석 → 반박 논리(의견서) + 신규사항 없는 보정안 설계 |

---

## 3. 문서 작성 표준 규칙 (YAML Frontmatter)

모든 마크다운 문서 상단에는 아래 메타데이터를 기재합니다.

```yaml
---
title: "문서 제목"
doc_type: "core_law | core_guideline | domain_guideline | precedent | prompt_template"
domain: ["all"]                         # 공통은 ["all"], 특정 분야는 ["semiconductor"] 등
sub_domain: ["equipment", "packaging"]  # 세부 기술 분야 (선택)
related_articles: ["특허법 제29조", "특허법 제42조"]
case_number: ""                         # 검증된 실제 사건번호만 기재 (미확인 시 빈 값 유지)
priority: 2                             # 1: 도메인 특화, 2: 공통 심사기준/판례, 3: 법령 원문
last_updated: "YYYY-MM-DD"
---
```
