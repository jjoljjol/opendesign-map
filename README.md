# OpenDesign Map

치앙마이·방콕(그리고 춘천)의 **인디 디자인 샵·공방**과 그 주변의 **소규모 디자인 전시·행사**를 한 장에 모은 정적 PWA. (@jjol_jjoli)

- 라이브(기존): https://opendesign-map.pages.dev — Cloudflare Pages, 단일 HTML
- 새 배포지: https://jjoljjol.github.io/opendesign-map/ — GitHub Pages (Phase 3 에서 연결)
- 브랜드: AIorSI / 계정 jjoljjol

## 이 지도가 향하는 것

인디 디자이너·공방을 좋아하는 사람이 여행지에서 "지금 열려 있는 작은 곳"을 찾는 지도다.
앞으로(Phase 4)는 여기서 한 걸음 더 나간다.

- 방콕·치앙마이·춘천의 **인디 디자이너 교류** (한국-태국 로컬 브랜드 연결)
- **인디 상품 소개·판매** — 스팟을 상품·브랜드 단위로 소개
- **체험 공방 투어** — 공방 프로그램을 예약 가능한 형태로

같은 팀의 [`thailand-festival-radar`](https://github.com/jjoljjol/thailand-festival-radar) 가 디자인위크·비엔날레 같은 큰 행사를 다루므로, 이 지도는 그 사이의 **작은 전시·오픈 스튜디오·마켓**을 맡는다.

## 현재 상태 (2026-12-09)

- 라이브 사이트는 동작한다. 하지만 소스는 **HTML 한 파일(360,820 바이트)에 데이터·스타일·스크립트가 모두 박힌 형태**였다.
- 마지막 데이터 갱신은 `2026-10-06T10:50:18`.
- **Phase 1 완료**: 라이브 HTML 을 `baseline/` 에 그대로 보관하고, 데이터를 JSON 으로 분리하고, 같은 바이트를 다시 만드는 빌더를 붙였다. (아래 참고)

## 구조

```
baseline/index.html    # 라이브 스냅샷 (2026-12-09). 손대지 않는다 — 비교 기준
data/spots.json        # 스팟 226건
data/airports.json     # 도시 앵커(공항·교통 허브) 3건
data/meta.json         # DB 버전·갱신 시각·큐레이션 수·캘린더 분포
templates/index.html   # 페이지 셸 ({{STYLES}} · {{APP_JS}} 토큰)
templates/styles.css   # 스타일
templates/app.js       # 앱 로직 ({{DB_JSON}} 토큰)
templates/manifest.json
scripts/extract_baseline.py  # baseline → data/ + templates/ (1회성, 재현용)
scripts/build.py             # data/ + templates/ → dist/
tests/                       # pytest — 동일성·데이터 무결성·비밀값
```

`dist/` 는 커밋하지 않는다 (`.gitignore`).

## 빌드

```bash
python3 scripts/build.py           # → dist/index.html, dist/manifest.json
python3 -m pytest -q               # 19 tests
```

`dist/index.html` 은 `baseline/index.html` 과 **바이트 단위로 같아야** 한다.
SHA-256 `ea3d171b21524fc3f0099c0dd3e72d97a29955be6fd9c10f7159cf07da4e3f2d` (360,820 bytes).
데이터는 오직 `data/*.json` 에서만 온다.

## 데이터 스키마

`data/spots.json` — 배열. 모든 스팟의 필수 필드:

```
id, city, name_kr, name_en, category, category_label, lat, lng, district,
instagram, instagram_url, distance_str, tags[], highlight_kr, google_maps_query
```

선택 필드: `highlight_en, published_at, website, google_maps_url, is_talat_maker, signature_item, verification_status, time_slot, days, schedule_note, is_cultural_event`

`data/airports.json` — `chiangmai`(CNX) · `bangkok`(BKK) · `chuncheon`(CCN). 각 항목은 `code, name_en, name_kr, desc, icon, type, lat, lng, zoom, color, hubs[]`.

## Phase 1 에서 확인한 원본 결함

값을 바꾸지 않는 것이 원칙이라 **그대로 두었다.** Phase 2 데이터 검증에서 정리한다.

- `id` 충돌 18종 / 21행 — 같은 id 가 서로 다른 스팟에 붙어 있다 (`bk-105`~`bk-111`, `bk-119`~`bk-121` 등).
- `city` 라벨 오류 3건 — `bk-124`(춘천 약사천) · `bk-125`(서울 창신) · `bk-126`(성수) 가 `bangkok` 으로 들어가 있다.
- `instagram_url` 이 URL 이 아닌 값 3건 — `"CEA 주관"`, `"TCDC Chiang Mai"`, `"김유정문학촌"`.
- 푸터 `mailto:` 에 개인 메일이 남아 있다 — 공개 주소를 브랜드 메일로 바꾸는 것은 Phase 2.

## 규칙

- 비밀값(키·토큰)은 레포·이슈·로그에 남기지 않는다.
- `main` 직접 push 금지. 브랜치 → PR → 리뷰어 머지. 작성자는 자기 PR 을 머지하지 않는다.
- 실명·개인 메일 금지. `AIorSI` / `jjoljjol` 만 사용.

## 작업 계획

[`docs/PLAN.md`](docs/PLAN.md)
