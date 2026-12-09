# Phase 2 데이터 정리 기록

2026-12-09 · 브랜치 `partygeul/phase2` · 대상 `data/spots.json` · `data/airports.json` · `data/meta.json`

원칙: **스팟 226건은 줄이지 않는다.** 값의 의미를 바꾸지 않고, 결함만 고친다.
`baseline/index.html` 은 Phase 1 시점 스냅샷이므로 손대지 않는다.

## 1. `id` 충돌 18종 / 21행 → 유일 id

같은 id 가 서로 다른 스팟 2~3개에 붙어 있었다(3개 블록이 같은 번호대를 재사용).
`app.js` 는 `card-${id}` · `marker-${id}` 로 DOM id 를 만들기 때문에, 충돌하면 카드 선택과
모달 연결이 조용히 어긋난다.

규칙: **파일 순서상 먼저 나온 행이 원래 id 를 유지**하고, 뒤에 나온 중복 행이 새 id 를 받는다.
새 id 는 도시 접두사(`bk-` / `kr-cc-`)의 기존 최대 번호 다음부터 순서대로 부여했다.

| 기존 id | 새 id | 이름 | 도시 |
|---|---|---|---|
| bk-105 | bk-176 | 콘 넘버구 (Cone No.9) | bangkok |
| bk-106 | bk-177 | 웨어하우스 30 (Warehouse 30) | bangkok |
| bk-107 | bk-178 | 아운 포터리 (Aoon Pottery) | bangkok |
| bk-108 | bk-179 | 이즈 스튜디오 (Ease Studio) | bangkok |
| bk-109 | bk-180 | 아타 갤러리 (Atta Gallery) | bangkok |
| bk-110 | bk-181 | 반밧 놋그릇 마을 (Baan Bat Bronze Village) | bangkok |
| bk-111 | bk-182 | 사응우안 직물 공방 (Sa-nguan Silk Weaving) | bangkok |
| bk-119 | bk-183 | 송왓 뉴웨이브 숍하우스 | bangkok |
| bk-120 | bk-184 | 아리 디자인 서클 | bangkok |
| bk-121 | bk-185 | 톤부리 운하 유리공예 스튜디오 | bangkok |
| bk-122 | bk-186 | 방람푸 은세공 장인 랩 | bangkok |
| bk-123 | bk-187 | 삼센 페이퍼 크래프트 아틀리에 | bangkok |
| bk-124 | kr-cc-26 | 춘천 약사천 수공예 아틀리에 | **bangkok → chuncheon** |
| bk-125 | kr-cc-27 | 서울 창신 텍스타일 랩 | **bangkok → chuncheon** |
| bk-126 | kr-cc-28 | 성수 세라믹 & 오브제 아틀리에 | **bangkok → chuncheon** |
| bk-127 | bk-188 | 길디드 가든 포터리 | bangkok |
| bk-128 | bk-189 | 에브리데이 보태니컬 랩 | bangkok |
| bk-129 | bk-190 | 솜땀 & 크래프트 하우스 | bangkok |
| bk-121 | bk-191 | 검프스 아리 (GUMP's Ari) | bangkok |
| bk-122 | bk-192 | 산사드 (SARNSARD) | bangkok |
| bk-123 | bk-193 | Yarnnakarn | bangkok |

결과: 226행 / 226개 고유 id. 모든 id 가 `^[a-z0-9_-]+$` (DOM id 로 안전).

## 2. `city` 라벨 오류 3건

한국 좌표(위도 37.5~37.9)인데 `bangkok` 으로 들어가 있던 3행. 지도 탭 키는 3개
(`chiangmai` · `bangkok` · `chuncheon`)이므로 한국 스팟은 `chuncheon`(한국 탭)으로 분류했다.
**실제 위치는 `district`·이름에 그대로 남아 있다.**

- `kr-cc-26` 춘천 약사천 — `chuncheon`
- `kr-cc-27` 서울 창신동 — `chuncheon` (district `Changsin-dong`, 이름 `서울 창신 텍스타일 랩`)
- `kr-cc-28` 서울 성수동 — `chuncheon` (district `Seongsu`, 이름 `성수 세라믹 & 오브제 아틀리에`)

같이 고친 값:

| id | 필드 | 이전 | 이후 |
|---|---|---|---|
| kr-cc-26 | distance_str | `BKK 공항에서 3783.4 km (차량 약 7566분)` | `춘천 약사천 인근 (춘천역 차량 5분)` |
| kr-cc-27 | distance_str | `BKK 공항에서 3713.6 km (차량 약 7427분)` | `서울 창신동 봉제거리` |
| kr-cc-28 | distance_str | `BKK 공항에서 3714.5 km (차량 약 7429분)` | `서울 성수동 주택가` |
| 3행 공통 | google_maps_query | `…+Bangkok` | `…` (방콕 접미사 제거) |

> 서울 2건은 지도 탭이 3개뿐이라 한국 탭에 묶었다. 서울을 별도 탭/도시 키로 분리할지는
> Phase 4 도시 확장 결정 사항이다(그때 `airports.json` 에 앵커를 추가한다).

## 3. URL 이 아닌 링크값 6건 → `organizer`

`instagram_url` 에 `"CEA 주관"` 처럼 URL 이 아닌 값 3건이, `website` 에도 같은 성격의 값 3건이
더 있었다. 값은 지우지 않고 **`organizer`(주최·기관) 필드로 옮기고 링크는 `null`** 로 만들었다.

| id | 원래 필드 | 값 | organizer |
|---|---|---|---|
| event-bangkok_bangkok_design_week_2026 | instagram_url · website | CEA 주관 | CEA 주관 |
| event-chiang_mai_chiang_mai_design_week | instagram_url · website | TCDC Chiang Mai | TCDC Chiang Mai |
| event-chuncheon_kim_yujung_literature_festival_sillem_village_craft_market | instagram_url · website | 김유정문학촌 | 김유정문학촌 |
| event-chuncheon_chuncheon_cultural_city_local_festival_public_art_project | website | 춘천문화재단 | 춘천문화재단 |
| event-bangkok_mmadness_is_calling_soft_world_urban_craft_special_exhibition | website | MMAD Gallery Bangkok | MMAD Gallery Bangkok |
| event-bangkok_the_secret_gems_next_gen_thai_jewellery_craft_showcase | website | DITP & Bangkok Gems | DITP & Bangkok Gems |

추가로 빈 문자열 `""` 였던 `instagram_url` 14건 · `website` 33건을 `null` 로 통일했다.
이제 규칙은 하나다 — **링크 필드는 `null` 또는 `https?://…`**.

## 4. `meta.json`

- `version` `1.0.0 → 1.1.0` (스키마·데이터 정리 반영)
- `updated_at` 은 그대로 `2026-10-06T10:50:18.955464` — 이 값은 "마지막 큐레이션(콘텐츠) 시각"이다.
  Phase 2 는 콘텐츠를 새로 넣지 않았으므로 올리지 않는다. (정의를 README 에 적었다)
- `calendar_breakdown` 재계산: `88 / 10 / 13 / 1 = 112` → `22 / 8 / 12 / 1 = 43`
  (문화행사 43건의 `verification_status` 실제 분포. 이전 값은 사라진 모집단 기준이었다)
- `total_curated_spots` 183 유지 = 226 − 문화행사 43. 이제 테스트가 데이터에서 검산한다.

## 5. 공항 앵커 (Muse P0)

`airports.bangkok` 최상위 좌표가 수완나품이 아니라 도심(13.7367, 100.5231)이었다.
`hubs[0]`(수완나품 국제공항)과 약 25km 차이. 최상위 좌표를 `hubs[0]` 값
(13.69, 100.7501)으로 맞췄다. 허브 카드 제목(`수완나품 국제공항`)과 실제 좌표가 일치한다.

## 6. 문화행사 `distance_str` 43건 재계산 (추가 발견)

문화행사 43건의 `distance_str` 이 거리가 아니라 **내부 작업 메모**였다.

```
"[🔥 LIVE] the source row marks it as a permanent or year-round exhibition (Korean: seol/permanent, yeonjung/year-round)"
"[⏳ UPCOMING] seasonal pattern stated in the source row"
"[🔥 LIVE] 10:00 - 20:00"   ← 운영시간이 거리 자리에
```

상세 모달의 거리 자리에 그대로 노출되는 사용자 노출 결함이라(스크린샷으로 확인), 도시 관문에서
**하버사인 직선거리**를 계산해 채웠다. 형식은 기존 샵 행과 같다.

- 방콕 `BKK 공항에서 N km` · 치앙마이 `CNX 공항에서 N km` · 춘천 `남춘천역에서 N km`
- 기준 좌표는 `airports[city].hubs[0]` (BKK 수완나품 · CNX 치앙마이 · CCN 남춘천역)
- 10km 미만은 소수 1자리, 그 이상은 정수. 운행 시간은 추정하지 않았다(기존 샵 행의 `(차량 약 N분)` 은 그대로)
- 운영시간은 `time_slot` 에 그대로 남아 있다(손실 없음). `schedule_note` 의 영어 메모는 Phase 4 일정 화면에서 정리 대상

## 남은 것 (Phase 3·4 후보)

- `schedule_note` 43건의 영어 내부 메모(`"seasonal pattern stated in the source row"` 등)는
  아직 데이터에 남아 있다. 현재 화면에서 쓰지 않지만, Phase 4 주말 캘린더를 붙이기 전에 한국어 일정으로
  정리해야 한다.
- `category` 유사값(`ceramic` / `ceramic_studio`, `craft` / `craft_atelier`)과
  `category_label` 언어 혼용은 Muse P1 의 화면·카테고리 정리 과제.
