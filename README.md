# Patent Knowledge Base (특허 출원·심사 대응 지식베이스)

**직접 특허 출원**과 **심사관 의견제출통지서(OA) 대응**을 위해 설계된 **AI(에이전트/RAG) 및 실무자 공용 지식베이스**입니다.
핵심 대상 분야는 **반도체(설비·패키지)**이며, 추후 다른 기술 분야(AI/SW, 이차전지, 바이오 등)로 쉽게 확장할 수 있도록 **공통 법령·심사기준·판례(Core)**와 **기술 분야별 특화 지침(Domains)**을 분리했습니다.

---

## 폴더 구조

```text
patent-knowledge-base/
├── README.md                        # 저장소 소개 및 사용 가이드
├── INDEX.md                         # AI 에이전트용 최상위 라우팅 지도 및 규칙
├── index.html                       # 사람 열람용 웹 뷰어 (GitHub Pages 대응)
├── .nojekyll                        # GitHub Pages 배포 시 '_' 파일·폴더 제외 방지
├── .gitignore                       # 환경변수(.env), Python 캐시 등 커밋 차단
├── 01_core_laws/                    # 공통 기본 법령 (API 자동 수집·장/10조문 분할)
│   ├── patent_act/                  # 특허법 (_index.md + 35개 분할 조문, 3단 비교)
│   ├── patent_decree/               # 특허법 시행령
│   └── patent_rules/                # 특허법 시행규칙
├── 02_core_guidelines/              # 출원 절차, 2026 심사기준(보정·분할·분리·우선심사), 검증 대법원 판례
├── 03_domains/                      # 기술 분야별 특화 지침·청구항 규칙·공식 O/X 사례·판례
│   ├── semiconductor/               # 반도체(설비·패키지) — 2026 공식 실무가이드 O/X 사례집 포함
│   └── _template_domain/            # 신규 도메인 확장 시 복사할 표준 템플릿
├── 04_templates/                    # 명세서 초안·청구항 점검·OA 대응 AI 프롬프트 3종
└── scripts/                         # 법령·판례 API 수집 자동화 스크립트
```

---

## 활용 예시

### 1. 사람 열람용 웹 뷰어 (`index.html`)
* **GitHub Pages:** `https://photonpark.github.io/patent-knowledge-base/`에서 검색·카테고리 필터·내장 마크다운 뷰어로 모든 문서를 바로 열람할 수 있습니다.
* **로컬 미리보기:** 저장소 루트에서 `python -m http.server 8000` 실행 후 `http://localhost:8000` 접속.

### 2. AI 에이전트(Gemini 등)에서 활용하기
> **프롬프트 예시 (명세서 초안):**  
> "`patent-knowledge-base/INDEX.md`의 AI 참조 규칙에 따라, `03_domains/semiconductor/`와 `04_templates/01_idea_to_spec_prompt.md`를 참조해 아래 반도체 패키지 휨 제어 구조 아이디어의 독립항·종속항 초안을 작성해 줘."

> **프롬프트 예시 (OA 의견제출통지서 대응):**  
> "`patent-knowledge-base/INDEX.md`를 먼저 읽고, `03_domains/semiconductor/semicon_kipo_cases_2026.md`, `02_core_guidelines/key_precedents_law.md`, `04_templates/03_oa_response_prompt.md`를 참조해 심사관의 진보성 거절이유에 대한 반박 논리와 보정안을 작성해 줘."

### 3. 최신 법령 및 판례 업데이트 (국가법령정보 Open API)
```cmd
cd D:\projects\patent-knowledge-base
set LAW_API_OC=발급받은OC값
python scripts/fetch_patent_laws.py
python scripts/fetch_patent_precedents.py
```

### 4. 신규 기술 분야 확장하기
1. `03_domains/_template_domain/` 폴더를 복사해 새 도메인명(예: `03_domains/software_ai/`)으로 생성합니다.
2. 폴더 내 문서들의 YAML `domain` 값을 새 분야명으로 수정하고 특화 내용을 채웁니다.
3. `INDEX.md`와 `index.html`에 새 도메인을 등록합니다.

---

*최종 갱신일: 2026-12-30*
