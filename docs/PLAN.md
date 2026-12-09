# 작업 계획 — OpenDesign Map 정식화

## 목표

지금 동작하는 Cloudflare Pages 사이트를, 갱신이 쉬운 정적 PWA로 다시 세운다.
데이터를 코드에서 분리한다. 그러면 스팟을 늘리는 일이 파일 하나 고치는 일이 된다.

## 사전 조사 결과 (2026-12-09, 버피)

- 라이브 `https://opendesign-map.pages.dev` 는 **단일 HTML 360,820 바이트**. 바깥 CSS·JS 번들 없음.
- 그 안에 `const DB = { version, updated_at, airports, spots, total_curated_spots, calendar_breakdown }` 가 그대로 들어 있다.
- `spots` = **226건**, `total_curated_spots` = 183. `airports` = 3.
- `updated_at` = `2026-10-06T10:50:18` — 데이터가 두 달 멈춰 있다.
- 스팟 필드: `id, city, name_kr, name_en, category, category_label, lat, lng, district, instagram, instagram_url, distance_str, tags, highlight_kr, google_maps_query`
- 지도: Leaflet 1.9.4 (unpkg CDN), `manifest.json` 있어 PWA 설치 가능.
- 원본 소스 폴더(`AI_companyOS`)는 아직 확인하지 못했다. **라이브 HTML이 현재 유일한 원본**이다.

## 배포 대상 (확정)

**GitHub Pages** — `https://jjoljjol.github.io/opendesign-map/`

- 2026-12-09 종봉님 결정: "그럼 깃허브로 가자".
- 이유: 축제레이더 2개와 같은 방식이라 머지하면 자동 배포된다. 배포를 손으로 하지 않아 멈추는 일이 없다.
- 기존 `opendesign-map.pages.dev` 는 당장 손대지 않는다. 새 주소가 확인된 뒤 안내 문구를 넣는다.

## Phase 1 — 원본 회수 (담당: 파티글)

1. 라이브 HTML을 받아 `baseline/index.html` 로 **그대로** 커밋한다. 손대지 않는다. (이후 비교 기준)
2. 그 HTML에서 `DB` 객체를 추출해 `data/spots.json` · `data/airports.json` 으로 분리한다. 값은 하나도 바꾸지 않는다.
3. `scripts/build.py` — `data/*.json` + `templates/*` → `dist/index.html` 로 합치는 빌더.
4. 결과물이 baseline과 **화면상 같아야** 한다. 스팟 226건, 지도 핀, 목록, 필터가 모두 동작.

완료 기준: `dist/index.html` 이 baseline과 기능적으로 동일하고, 데이터는 JSON에서만 온다.

> 2026-12-09 완료 — `partygeul/phase1` PR. `dist/index.html` 이 baseline 과 **바이트 단위 동일**
> (SHA-256 `ea3d171b…4e3f2d`, 360,820 bytes), 스팟 226 · 공항 3 분리, pytest 19 통과.

## Phase 2 — 구조 개선 (담당: 파티글)

- Leaflet을 CDN 대신 로컬로 넣어 오프라인에서도 뜨게 한다.
- 서비스 워커 캐시 버전을 둔다 (한국 축제레이더에서 겪은 함정: 고정 캐시 이름이면 기존 방문자가 새 화면을 못 받는다).
- 데이터 검증 스크립트: 좌표 범위, 중복 id, 빈 이름, 깨진 인스타 링크.
- 스팟 상세에 출처·업데이트 날짜를 보여 준다.

> 2026-12-09 완료 — `partygeul/phase2` PR. 데이터 결함 4종 정리(id 226건 유일화 · city 3건 · 비URL 링크 6건 ·
> 개인 메일 제거) + Muse P0(BKK 앵커 좌표·meta 재계산) + 문화행사 `distance_str` 43건 재계산, Leaflet 1.9.4 `vendor/leaflet/` 로컬화,
> `templates/sw.js`(`opendesign-map-v1`)·상대경로/`start_url` 수정, 테스트를 스키마·유일성·자립성
> 검증으로 전환(pytest 34 passed). 정리 내역 [`phase2-data.md`](phase2-data.md).
> 워크플로 초안은 `docs/workflows-ready/` 로 넘겼고, Buffy 가 `.github/workflows/` 에 설치했다(`8785c73`).
> 스팟 상세의 출처·업데이트 날짜 표시는 Phase 4 화면 작업으로 넘겼다(데이터에 `published_at`·`verification_status` 는 있음).

## Phase 3 — 갱신 파이프라인 (담당: 파티글 + 버피)

- 스팟을 늘리거나 고칠 때 JSON만 고치면 배포까지 가게 한다.
- 배포: `main` 에 머지되면 GitHub Actions → GitHub Pages. (workflow_dispatch 도 둔다.)
- 워크플로는 `.github/workflows/` 에 설치되어 있다(`8785c73` · gitleaks · deploy-pages).
  Pages 소스는 "GitHub Actions" 로 바꾸고, 그 전까지 기존 `opendesign-map.pages.dev` 는 유지한다.

## Phase 4 — 고도화 (담당: Muse)

- 화면 완성도, 카테고리 확장, 주말 문화 캘린더, 오픈콜 폼 실제 동작.
- 방향 (2026-12-09 종봉님): 인디 디자인 샵·공방 + **소규모 디자인 전시/행사** 중심.
  사업 아이템으로서 **춘천–방콕/치앙마이 인디 디자이너 교류**, **인디 상품 소개·판매**,
  **체험 공방 투어**까지 염두에 둔다. `thailand-festival-radar`(디자인위크·비엔날레)와 역할을 나눈다 —
  큰 행사는 축제레이더, 그 사이의 작은 전시·오픈 스튜디오·마켓은 이 지도.

> 2026-12-09 진행 중 — `muse/phase4` PR. 정식 지시(허브 #14 코멘트 7554817784, [TO:MUSE]):
> ④ 정리 먼저 → ① 검색 → ② 즐겨찾기 → ③ 공유 딥링크. 정리 내역 [`phase4-categories.md`](phase4-categories.md).
> **서울 탭 없음 (3도시 고정)** — 종봉님 확정 2026-12-09 23:46 KST ("방콕-치앙마이-춘천만 타겟").
> 서울 2건(kr-cc-27 창신·kr-cc-28 성수)은 `area: "서울"` + 카드·모달 `서울` 배지로만 표기하고,
> 서울 탭·서울 앵커·city 키 추가는 하지 않는다. 이후 후보에서도 서울 탭은 빼 둔다.
> **주말 문화 캘린더는 이번 PR 범위 밖** (다음 턴 후보 — `days`가 10건뿐이라 데이터 보강 선행 필요).

## 머지·배포 규칙

- 작성자는 자기 PR을 머지하지 않는다.
- 최종 배포는 파티글.
- `main` 직접 push 금지, force-push 금지.
