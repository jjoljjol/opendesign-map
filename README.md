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

- 라이브 사이트는 동작한다. 소스는 **HTML 한 파일(360,820 바이트)에 데이터·스타일·스크립트가 모두 박힌 형태**였다.
- 마지막 데이터 갱신(큐레이션)은 `2026-10-06T10:50:18`.
- **Phase 1 완료**: 라이브 HTML 을 `baseline/` 에 그대로 보관하고, 데이터를 JSON 으로 분리하고, 같은 바이트를 다시 만드는 빌더를 붙였다.
- **Phase 2 완료**: 데이터 결함 4종 정리(id 유일화·도시 라벨·비URL 링크·개인 메일), Leaflet 로컬화, 서비스 워커 캐시, 하위 경로 상대경로, 테스트를 스키마·유일성 검증으로 전환. 정리 내역은 [`docs/phase2-data.md`](docs/phase2-data.md).
- **Phase 4 진행 중**: 카테고리 정리(`category_label` 105종 → 10종 그룹, pill 미커버 0건), 도시 횡단 검색(`?q=`), 즐겨찾기(`localStorage`), 공유 딥링크(`?spot=`), 서울 2건 `서울` 배지, `schedule_note` 내부 메모 제거, 서비스 워커 캐시 v2. 정리 내역은 [`docs/phase4-categories.md`](docs/phase4-categories.md). 주말 문화 캘린더는 다음 턴 후보.

## 구조

```
baseline/index.html    # Phase 1 스냅샷 (2026-12-09 라이브 원본). 손대지 않는다 — 고정 기록
data/spots.json        # 스팟 226건
data/airports.json     # 도시 앵커(공항·교통 허브) 3건
data/categories.json   # 카테고리 그룹 10종 (category 키 21종 → 그룹)
data/meta.json         # DB 버전·큐레이션 시각·큐레이션 수·캘린더 분포
templates/index.html   # 페이지 셸 ({{STYLES}} · {{APP_JS}} 토큰)
templates/styles.css   # 스타일
templates/app.js       # 앱 로직 ({{DB_JSON}} 토큰)
templates/manifest.json
templates/sw.js        # 서비스 워커 (앱 셸 캐시)
vendor/leaflet/        # Leaflet 1.9.4 CSS·JS·이미지 (unpkg CDN 대체, 레포 포함)
scripts/extract_baseline.py  # baseline → data/ + templates/ (1회성, 재현용)
scripts/build.py             # data/ + templates/ + vendor/ → dist/
tests/                       # pytest — 데이터 규칙·빌드 자립성·비밀값
.github/workflows/           # gitleaks(비밀값 검사) · deploy-pages(GitHub Pages 배포)
```

`dist/` 는 커밋하지 않는다 (`.gitignore`).

## 빌드

```bash
python3 scripts/build.py           # → dist/index.html, manifest.json, sw.js, vendor/
python3 -m pytest -q               # 44 tests
```

빌드는 HTML 을 합치고(index.html), 정적 자산(`manifest.json` · `sw.js` · `vendor/`)을 `dist/` 로 복사한다.
산출물은 `https://jjoljjol.github.io/opendesign-map/` 같은 **하위 경로**에서 그대로 동작하도록 모든 경로가 상대경로다.
데이터는 오직 `data/*.json` 에서만 온다.

### 서비스 워커 캐시 (중요)

`templates/sw.js` 의 캐시 이름은 `opendesign-map-vN` 규칙이다.

> **`templates/` 의 HTML·CSS·JS 나 `vendor/leaflet/` 자산을 고치면 `CACHE_NAME` 의 N 을 반드시 올린다.**
> (`opendesign-map-v1` → `opendesign-map-v2`)

올리지 않으면 이미 방문한 사용자는 브라우저에 캐시된 옛 화면을 계속 본다.
(한국 축제레이더에서 같은 함정을 겪었다.) 페이지 이동은 네트워크 우선, 같은 출처 정적 자산은
캐시 우선 + 백그라운드 갱신이라 새 빌드는 다음 방문에 반영된다.

## 데이터 스키마

`data/spots.json` — 배열. 모든 스팟의 필수 필드:

```
id, city, name_kr, name_en, category, category_label, lat, lng, district,
instagram, instagram_url, distance_str, tags[], highlight_kr, google_maps_query
```

선택 필드: `highlight_en, published_at, website, google_maps_url, is_talat_maker, signature_item, verification_status, time_slot, days, schedule_note, is_cultural_event, organizer, status, area, category_detail`

규칙 (테스트가 고정한다):

- `id` — 226건 모두 고유, `^[a-z0-9_-]+$`. `app.js` 가 `card-${id}` · `marker-${id}` DOM id 로 쓴다.
- `city` — 지도 탭 키 3개 중 하나: `chiangmai` · `bangkok` · `chuncheon`.
  한국 스팟(위도 30 이상)은 모두 `chuncheon`(한국 탭)이며 실제 동네는 `district` 에 있다.
  서울 탭은 없다 (종봉님 확정 2026-12-09 — 방콕·치앙마이·춘천 3탭 고정). 서울 2건(kr-cc-27·28)은 `area: "서울"`로만 표기한다.
- `instagram_url` · `website` — `null` 또는 `https?://…`. 기관 이름 같은 비URL 값은 `organizer` 로.
- `category` — `cultural_event` 는 문화행사 43건. 나머지 183건이 `total_curated_spots`.
- `category_label` — 10종 그룹 라벨 중 하나 (`data/categories.json` 참조). 세부 설명은 `category_detail`에.
- `status` — 문화행사 43건에만 있다. `verification_status` 승격: `live`/`upcoming`/`unverified`/`expired`.
- `schedule_note` — 내부 메모 문구(`the source row`·`Korean:`)를 두지 않는다. 날짜·장소 정보가 있는 3건만 남겼다.

`data/categories.json` — 그룹 10종. 각 항목은 `group, label, keys[]` (묶은 `category` 키). 모든 `category` 키가 어떤 그룹에든 속한다 (pill 미커버 0건).

`data/meta.json`:

- `version` — 스키마·데이터 정리 버전 (Phase 2 = `1.1.0` · Phase 4 = `1.2.0`).
- `updated_at` — **마지막 콘텐츠 큐레이션 시각**. 결함 수정만으로는 올리지 않는다.
- `total_curated_spots` — `226 − 문화행사`. `calendar_breakdown` — 문화행사 43건의 `verification_status` 분포.

`data/airports.json` — `chiangmai`(CNX) · `bangkok`(BKK) · `chuncheon`(CCN). 각 항목은 `code, name_en, name_kr, desc, icon, type, lat, lng, zoom, color, hubs[]`.
`lat/lng` 는 허브 카드·지도 중심 좌표이므로 `hubs[0]`(대표 관문)과 같아야 한다. 춘천은 공항이 아니라 철도·버스 교통 허브(`transit_hub`)다.

## Phase 1 에서 확인한 원본 결함 → Phase 2 에서 정리

| 원본 결함 | Phase 2 처리 |
|---|---|
| `id` 충돌 18종 / 21행 | 226건 전부 고유 id. 뒤 중복 행에 `bk-176~193` · `kr-cc-26~28` 부여 |
| `city` 라벨 오류 3건 (춘천 약사천 · 서울 창신 · 성수) | `bangkok` → `chuncheon`(한국 탭), 거리·구글맵 질의도 정리 |
| `instagram_url` 비URL 3건 (+ `website` 비URL 3건) | `organizer` 필드로 값 보존, 링크는 `null` |
| 푸터 `mailto:` 개인 메일 | 제거. 문의는 `AIorSI · GitHub Issues` 링크, 제보는 GitHub 이슈 작성으로 |
| `calendar_breakdown` 112 ≠ 실제 43 | 데이터에서 재계산 |
| BKK 앵커 좌표가 도심(공항과 25km) | `hubs[0]`(수완나품) 좌표로 수정 |
| 문화행사 `distance_str` 이 내부 메모·운영시간 | 관문 좌표 기준 직선거리로 재계산 (43건) |

자세한 표는 [`docs/phase2-data.md`](docs/phase2-data.md).

## 알려진 한계

- **오프라인**: Leaflet 엔진·앱 셸은 로컬 캐시로 뜨지만, 지도 배경 타일(Esri/CARTO)·구글 폰트는 네트워크가 필요하다.
- **개인 메일이 남은 곳**: `baseline/index.html` 은 Phase 1 스냅샷이라 옛 푸터의 개인 메일 주소가 그대로 들어 있고, git 히스토리에도 남아 있다. 지금 배포되는 `dist/` 에는 없다. 완전히 지우려면 저장소 히스토리 정리가 필요하다(별도 결정).
- **서울 2건**: 지도 탭이 3개라 `chuncheon`(한국 탭)에 묶여 있다. 서울 탭 분리는 하지 않기로 확정됐다
  (종봉님 2026-12-09: 방콕·치앙마이·춘천만 타겟). 서울 2건(kr-cc-27 창신·kr-cc-28 성수)은 `area: "서울"` +
  카드·모달 `서울` 배지 + 모달 `district` 행으로 표기하고, 춘천 지도 범위를 넓히지 않는다.
- **문화행사 `schedule_note`**: 43건에 있던 영어 내부 메모 40건은 Phase 4 에서 제거했다.
  날짜·장소 정보가 실제로 들어 있는 3건만 남겼다. 주말 캘린더(Phase 4 범위 밖) 전에 `days`(10건) 데이터 보강이 필요하다.

## CI · 배포

`.github/workflows/` 에 워크플로 2종이 설치되어 있다 (Buffy, `8785c73`). Pages 소스는 `build_type: workflow` (artifact 배포 — `dist/` 는 커밋하지 않는다).

- `gitleaks.yml` — PR·main push 비밀값 검사 (`secret-scan`)
- `deploy-pages.yml` — `main` push 시 pytest → build → `dist/` artifact → GitHub Pages 배포 (`workflow_dispatch` 수동 실행 지원)

배포 주소: <https://jjoljjol.github.io/opendesign-map/> · 실행 상태: `gh run list -R jjoljjol/opendesign-map`

2026-12-09 Phase 3 에서 첫 배포를 마쳤다. 당시 `docs/workflows-ready/` 에 두었던 초안은 실제 설치본과 같아져 폴더를 없앴다(중복 방지).

## 규칙

- 비밀값(키·토큰)은 레포·이슈·로그에 남기지 않는다.
- `main` 직접 push 금지. 브랜치 → PR → 리뷰어 머지. 작성자는 자기 PR 을 머지하지 않는다.
- 실명·개인 메일 금지. `AIorSI` / `jjoljjol` 만 사용.

## 작업 계획

[`docs/PLAN.md`](docs/PLAN.md)
