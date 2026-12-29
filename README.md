# 말투 번역기 (Style Translator)

같은 문장도 상황에 따라 일반체, 격식체, SNS체처럼 다른 말투로 표현해야 할 때가 있습니다.
말투 번역기는 입력한 텍스트를 원하는 언어와 말투로 번역해 주는 AI 기반 서비스입니다.
FastAPI 백엔드와 React(Vite) 프론트엔드로 구성되어 있으며, Google Gemini API로 번역합니다.

> **현재 상태**: 핵심 기능 개발을 마치고 Cloud Run · Vercel 배포를 준비하고 있습니다. 자세한 내용은 [배포](#배포)와 [로드맵](#로드맵)을 참고하세요.

## 주요 기능

- **말투별 번역**: 일반체 / 격식체 / SNS체. 스타일마다 설명과 예시(few-shot)를 프롬프트에 넣어 번역합니다.
- **후보 3개 제시**: 1,000자 이하의 글은 서로 다른 번역 후보 3개 중에서 고를 수 있습니다.
- **장문 번역**: 최대 10,000자까지 문단 → 문장 단위로 나눠 병렬로 번역한 뒤 이어 붙입니다.
- **장문 문맥 유지**: 고유명사와 핵심 용어를 용어집으로 먼저 뽑고, 앞부분 원문을 함께 참고해 용어와 흐름을 맞춥니다.
- **캐싱** (선택): 1,000자 이하 번역은 같은 텍스트·언어·스타일로 다시 요청하면 Redis 캐시에서 돌려줍니다.
- **요청 횟수 제한** (선택): `/translate`를 IP당 60초에 10회까지 허용합니다.

캐싱과 요청 횟수 제한에는 Redis가 필요합니다. Redis가 없거나 장애가 나도 두 기능만 꺼지고 번역은 계속 동작합니다.

## 기술 스택

| 영역 | 사용 기술 |
|---|---|
| 백엔드 | Python 3.11, FastAPI, google-genai SDK, Redis (선택) |
| 프론트엔드 | React 19, Vite, CSS Modules |
| 번역 엔진 | Google Gemini API (`gemini-3.5-flash`) |
| 테스트 / CI | pytest, Vitest, GitHub Actions |
| 배포 (준비 중) | Cloud Run, Vercel |

## 실행 방법

### 사전 준비

- Python 3.11 이상
- Node.js 22.12 이상
- [Gemini API 키](https://aistudio.google.com/apikey)
- (선택) Redis

### 백엔드

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

`backend/.env` 파일을 만들고 API 키를 넣습니다. 이 파일은 커밋하지 마세요 (`.gitignore`에 등록되어 있습니다).

```
GEMINI_API_KEY=발급받은_키
```

```bash
uvicorn main:app --reload --port 8000
```

`http://localhost:8000/docs`에서 Swagger UI로 API를 바로 테스트할 수 있습니다.

### 프론트엔드

`npm install`은 반드시 `frontend/` 안에서 실행하세요.

```bash
cd frontend
npm install
npm run dev
```

`http://localhost:5173`에서 확인하세요.

## 환경변수

백엔드는 `backend/.env`에 설정합니다. `GEMINI_API_KEY` 외에는 생략해도 됩니다.

| 변수 | 기본값 | 설명 |
|---|---|---|
| `GEMINI_API_KEY` | (없음) | 없으면 서버는 뜨지만 번역 요청이 실패함 |
| `REDIS_URL` | (없음) | 예: `redis://localhost:6379/0`. 비어 있으면 캐시와 요청 횟수 제한이 꺼짐 |
| `REDIS_TIMEOUT_SECONDS` | `0.5` | Redis 연결·명령 타임아웃(초) |
| `CACHE_ENABLED` | `true` | `false`면 캐시 끔 |
| `CACHE_TTL_SECONDS` | `3600` | 캐시 만료 시간(초) |
| `RATE_LIMIT_ENABLED` | `true` | `false`면 요청 횟수 제한 끔 |
| `RATE_LIMIT_REQUESTS` | `10` | 제한 시간 안에 허용하는 요청 수 |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | 제한 시간(초) |
| `GLOSSARY_TIMEOUT_SECONDS` | `8` | 장문 용어집 추출 타임아웃(초). 넘기면 용어집 없이 번역 |

프론트엔드는 `frontend/.env`의 `VITE_API_BASE`로 백엔드 주소를 바꿀 수 있습니다 (기본값 `http://localhost:8000`).

## API

| 메서드 | 경로 | 설명 | 응답 `data` |
|---|---|---|---|
| `GET` | `/health` | 서버 상태와 API 키 설정 여부 | `{status, api_key_configured}` |
| `GET` | `/styles` | 사용 가능한 스타일 목록 | `{key: label}` |
| `POST` | `/translate` | 1,000자 이하 번역 | `{candidates, style}` (후보 3개) |
| `POST` | `/translate/long` | 10,000자 이하 장문 번역 | `{translation, style}` (결과 1개) |

프론트엔드는 글자 수에 따라 두 번역 API 중 하나를 자동으로 호출합니다.

```bash
curl -X POST http://localhost:8000/translate \
  -H "Content-Type: application/json" \
  -d '{"text": "내일 회의 몇 시야?", "target_lang": "en", "style": "formal"}'
```

모든 응답은 같은 형식으로 감싸져 있습니다.

```
성공  {"success": true, "data": ...}
실패  {"success": false, "error": {"code": "...", "message": "..."}}
```

에러 코드 목록은 [backend/CLAUDE.md](backend/CLAUDE.md#endpoints)에 있습니다.

## 프로젝트 구조

```
backend/
├── main.py            FastAPI 앱, CORS, 라우터 등록
├── styles.py          스타일 정의 (설명 + few-shot 예시)
├── api/               엔드포인트, 의존성 주입, 요청 횟수 제한 적용
├── services/          번역 로직, 장문 분할
├── clients/           Gemini, Redis, 캐시, rate limiter
├── core/              설정, 공통 응답 형식, 예외 처리
├── models/            요청·응답 스키마
├── scripts/           글자 수 한도 측정, 모델 설정 비교 스크립트
└── tests/             pytest
frontend/src/
├── App.jsx            상태와 화면 연결
├── api/               API 호출, 공통 응답 형식 해석
├── hooks/             번역 요청·후보 선택 상태
├── components/        UI 컴포넌트
├── constants/         언어 목록, 스타일 카드 표시 정보
└── styles/            디자인 토큰, 텍스트 스타일
.github/workflows/     백엔드·프론트엔드 CI
```

## 테스트

```bash
cd backend && pytest        # 가상환경 활성화 후. Gemini API 키와 Redis 없이 실행됩니다
```

```bash
cd frontend && npm test
```

`main` 또는 `develop`으로 PR을 열면 변경된 쪽(`backend/**`, `frontend/**`)의 테스트가 GitHub Actions에서 자동으로 실행됩니다.

## 스타일 추가하기

`backend/styles.py`의 `STYLES`에 항목을 추가하면 프론트엔드의 스타일 카드에 자동으로 반영됩니다.

```python
"your_key": {
    "label": "UI에 표시될 이름",
    "description": "시스템 프롬프트에 들어갈 스타일 설명",
    "examples": [{"source": "원문 예시", "target": "스타일 적용 예시"}],
},
```

## 배포

아직 배포 전이며, 팀원이 각자의 GCP·Vercel 계정에 아래 구조로 구성해 본 뒤 합칠 예정입니다 ([#32](https://github.com/Styletranslator/Style-translator/issues/32)).

```
사용자 브라우저
   ├─ 화면 → Vercel (React 빌드)
   └─ API  → Cloud Run (FastAPI)
               ├─ Redis: 캐시, 요청 횟수 제한
               └─ Gemini API: 번역

비밀값: Secret Manager    로그: Cloud Logging
```

Docker 이미지와 배포용 백엔드 설정은 [PR #36](https://github.com/Styletranslator/Style-translator/pull/36)에서 진행 중입니다.

배포 완료 기준:

- [ ] Vercel 주소에서 짧은 글과 장문 번역이 모두 동작
- [ ] API 키와 Redis URL을 Secret Manager에서만 주입
- [ ] Cloud Logging에서 로그를 레벨별로 조회 가능
- [ ] 요청 횟수 제한이 실제 클라이언트 IP 기준으로 동작

## 로드맵

### ✅ 1단계 — 핵심 MVP
- [x] 스타일별 프롬프트 기반 번역
- [x] 번역 후보 3개 제시
- [x] Figma 확정안 기준 UI 리디자인

### ✅ 2단계 — 장문 처리
- [x] 문단 → 문장 단위 분할과 병렬 번역

### ✅ 3단계 — 테스트 & QA 체계
- [x] 백엔드·프론트엔드 테스트
- [x] PR마다 CI 자동 실행

### 4단계 — 대용량 트래픽 대응
- [x] Redis 번역 캐싱
- [x] `/translate` 요청 횟수 제한
- [x] 비동기 처리(async I/O) 전환
- [ ] `/translate/long` 요청 횟수 제한 (적용 방식 논의 필요)
- [ ] 번역 호출 타임아웃 (현재는 Gemini 응답이 늦으면 요청이 계속 대기함)
- [ ] 부하 테스트(Locust 또는 k6)로 처리 가능한 동시 사용자 수 측정

### ✅ 5단계 — 문맥 일관성
- [x] 용어집 선추출과 앞 청크 문맥 참고 (처음 계획한 RAG 대신 채택, [#17](https://github.com/Styletranslator/Style-translator/issues/17))

### 6단계 — 배포 & 모니터링 (진행 중)
- [ ] 배포용 백엔드 설정: Docker 이미지, CORS, 클라이언트 IP, 구조화 로그 ([PR #36](https://github.com/Styletranslator/Style-translator/pull/36))
- [ ] Cloud Run · Vercel 배포 ([#31](https://github.com/Styletranslator/Style-translator/issues/31), [#35](https://github.com/Styletranslator/Style-translator/issues/35))
- [ ] 프로세스 내 L1 캐시
- [ ] GitHub Actions 자동 배포
- [ ] 로그·비용 모니터링

## 기여 방법

- `develop`에서 브랜치를 만들고 `develop`으로 PR을 보냅니다. `main`은 배포 기준 브랜치입니다.
- 세부 구조와 설계 원칙은 [backend/CLAUDE.md](backend/CLAUDE.md)와 [frontend/CLAUDE.md](frontend/CLAUDE.md)에 있습니다.
