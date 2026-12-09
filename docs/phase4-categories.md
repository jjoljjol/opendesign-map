# Phase 4 데이터 정리 — 카테고리·서울·schedule_note·status

기준 SHA: `fc3ed17` (main HEAD, PR #3 머지 후) · 브랜치 `muse/phase4`
지시: 허브 #14 코멘트 7554817784 ([TO:MUSE], 2026-12-09 23:47 KST)
버전: `meta.json` 1.1.0 → **1.2.0** (`updated_at`은 마지막 큐레이션 시각이라 그대로 둔다)

## 1) category_label 정규화 (105종 → 10종)

`category` 키 21종은 유지하고, 사용자 노출용 `category_label`만 그룹 라벨 10종으로 통일했다.
세부 설명이 필요하면 원래 라벨에서 이모지를 뺀 값을 신규 필드 `category_detail`로 옮겼다
(174건). 그룹 라벨과 같은 말인 경우(`춘천 로컬 브릿지`, `인디 소품 & 마켓`)는 detail을 두지 않는다.

| 그룹 키 | 그룹 라벨 (category_label) | 묶은 category 키 | 건수 |
|---|---|---|---|
| ceramic | 🏺 도예·세라믹 | ceramic, ceramic_studio | 24 |
| textile | 🧵 텍스타일·염색 | textile | 15 |
| woodwork | 🪵 목공·우드 | woodwork | 9 |
| artspace | 🏛️ 미술관·복합문화 | artspace, art_gallery, gallery, design_center, design_complex, visual | 40 |
| indie_market | 🎪 인디 마켓·소품 | talat_makers, craft_atelier, craft | 30 |
| living | 🌿 리빙·업사이클 | living, product, lifestyle_craft | 26 |
| cafe | ☕ 카페·아티잔 | coffee | 10 |
| fashion | 🎒 패션·주얼리 | fashion, indie_boutique | 4 |
| chuncheon_bridge | 🇰🇷 춘천 브릿지 | chuncheon_bridge | 25 |
| cultural_event | 🖼️ 전시·행사 | cultural_event | 43 |
| **합계** | | **21종 전부** | **226** |

- `visual`(시각·독립출판)은 미술관·복합문화로, `craft_atelier`/`craft`(공방)는 인디 마켓·소품으로 묶었다.
  `craft_atelier` 라벨이 유리·청동·실크 등 재료 공예라 별도 그룹을 둘 수 없었고, 인디 소품(수제 상품)이 가장 가깝다.
- 문화행사 그룹 라벨은 `🖼️ 전시·행사`다. 지시대로 `category_label`에서 `📅` 접두를 제거했기 때문에
  `📅 전시·행사`로 쓸 수 없다 (grep 기준: `category_label`에 `📅` 0건).
- 매핑은 `data/categories.json`에 있고, 빌더가 DB에 `categories` 키로 넣는다.
  pill은 이 매핑에서 생성한다 (`templates/app.js` `renderCategoryPills()`).

### before / after

| 항목 | before | after |
|---|---|---|
| `category_label` 고유값 | 105종 | **10종** |
| pill 미커버 스팟 | 85건 (37.6%) — living 19 · craft_atelier 13 · visual 12 · ceramic_studio 10 · design_center 9 · woodwork 9 · lifestyle_craft 6 · art_gallery 3 · craft 1 · gallery 1 · indie_boutique 1 · design_complex 1 | **0건** — 10개 그룹 pill이 226건 전부 커버 |
| `category_label`에 `📅` | 43건 (문화행사 전건) | **0건** |
| `category_detail` | 없음 | 174건 (원래 라벨의 세부 설명 보존) |

## 2) pill — 데이터에서 생성

- 고정 pill 4개: 전체보기 · 📅 주말 문화 캘린더 (LIVE) · 🇰🇷 춘천 브릿지 · ⭐ 즐겨찾기 N
- 나머지 8개 그룹 pill은 `DB.categories`에서 JS로 렌더한다.
- 문화 캘린더 pill은 전 도시 대상(43건), 춘천 브릿지 pill은 클릭 시 춘천 탭으로 자동 전환(기존 동작 유지),
  즐겨찾기 pill은 전 도시 대상이며 0건이면 숨긴다.

## 3) 서울 2건 — 탭 분리 안 함 (3탭 고정)

종봉님 확정 2026-12-09 23:46 KST (Slack [JB]): "오픈 디자인맵은 방콕-치앙마이-춘천만 타겟이야."

- `kr-cc-27` 서울 창신 텍스타일 랩, `kr-cc-28` 성수 세라믹 & 오브제 아틀리에에 `area: "서울"` 필드를 추가했다.
- 카드·모달에 `서울` 배지를 표시하고, 모달에는 `district`(창신동/성수) 행을 함께 보여준다.
- `city`는 `chuncheon`(한국 탭) 그대로, 춘천 지도 범위를 넓히지 않는다.
  서울 2건은 춘천 탭 지도 뷰포트 밖이라 지도에서는 안 보이고 리스트·검색으로 도달한다.
- `airports.json`에 서울 앵커를 추가하지 않았고, city 키도 늘리지 않았다.

## 4) schedule_note 정리 (43건)

- 내부 메모 40건 제거 (`schedule_note` 키 삭제):
  `the source row states a topic but no schedule` 22건 · `seasonal pattern stated in the source row` 7건 ·
  `weekday stated in the source row` 7건 · 상설·연중 전시 메모 2건 ·
  `explicit date range in the source row` 1건 · `a single date was stated` 1건.
- 날짜·장소 정보가 실제로 들어 있는 3건은 남겼다 (메모 문구가 아니라 사실이라 지시 grep 기준을 만족한다):
  - `event-bangkok_bmci_2026_cultural_creative_showcase` — `2026.10.06 - 10.11 / BACC 1F Curve Gallery, Pathum Wan, Bangkok`
  - `event-bangkok_livable_scape_textile_living_design` — `2026 Autumn Season / Siam Discovery 3F ODS Art Space, Bangkok (Daily 10:00-22:00)`
  - `event-chuncheon_teachers_art_exhibition_50th` — `2026.10.02 - 10.07 / Chuncheon Art Museum, Seobudaeseong-ro 71, Chuncheon`
- grep 기준: `schedule_note`에 `the source row` 0건 · `Korean:` 0건.

## 5) status 필드 승격 (문화행사 43건)

`verification_status`를 화면 표시용 `status` 필드로 승격했다.

| verification_status | status | 건수 | 화면 배지 |
|---|---|---|---|
| LIVE_ACTIVE | live | 12 | 운영 중 |
| UPCOMING_PREVIEW | upcoming | 8 | 개최 예정 |
| UNVERIFIED | unverified | 22 | 일정 미확인 |
| EXPIRED | expired | 1 | 종료 |

`meta.json` `calendar_breakdown` 수치와 일치한다 (테스트 고정). 행사 외 스팟에는 `status`가 없다.
주말 문화 캘린더는 이번 PR 범위 밖(다음 턴 후보)이라, 이 필드는 지금 카드·모달 배지로만 쓴다.

## 6) 화면 문구 — 3도시 표기

- `<title>`: `🌿 OpenDesign Map | 치앙마이 · 방콕 · 춘천 인디 디자인 지도`
- `<meta name="description">` 신규: `치앙마이·방콕·춘천의 인디 디자인 샵·공방과 소규모 전시·행사를 한 장에 모은 지도. 검색·즐겨찾기·공유 지원. (@jjol_jjoli)`
- `manifest.json`: name `OpenDesign Map`, description `Chiang Mai · Bangkok · Chuncheon — Living Design & Craft Map (@jjol_jjoli)` (아이콘은 그대로 icons8 CDN)
- 검색 placeholder: `이름·지역·카테고리 검색 — 예: 도예, 춘천, 주말 마켓`
- 제보 모달 카테고리 선택지도 10개 그룹으로 맞췄다.

## 7) 이번 PR 범위 밖 (다음 턴 후보)

- **주말 문화 캘린더** — 지시에서 명시적으로 제외. `days`가 10건뿐이라 데이터 보강이 선행돼야 한다.
- `docs/phase2-data.md` §3 표의 SACIT 행 누락 (organizer 7건인데 표는 6행) — Phase 2 리뷰에서 지적된 문서 흠. 이번 지시에 없어 고치지 않았다.
- `manifest` 아이콘의 icons8 CDN URL을 로컬 아이콘으로 바꾸는 일 — 이번 지시에 없다.
- `kr-cc-26/27/28` `distance_str` 설명 문구를 "남춘천역에서 N km" 형식으로 맞추는 일 — 이번 지시에 없다.
  (서울 2건의 `distance_str`은 "서울 창신동 봉제거리"/"서울 성수동 주택가" 그대로이며, 서울 배지 + 모달 district 행으로 위치를 밝힌다.)
- 기존 `opendesign-map.pages.dev` → 새 주소 안내 문구 전환.
