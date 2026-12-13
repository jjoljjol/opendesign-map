# Phase 5 데이터 QA — 방콕 탭 오분류 2건 정리

2026-12-13 · 브랜치 `partygeul/qa-bkk-data` · 대상 `data/spots.json`(4행) · `tests/test_data.py`

계기: 2026-12-12 James 님 비서가 `@jjol_jjoli_craft` 12/19 편(방콕 동네 루트) 제작 중
**방콕 탭의 `Slow Stitch Studio` 가 실제로는 치앙마이 징자이마켓 #604** 이고,
**`Qualy Design Experience Shop (Ekkamai)` 핀의 실체를 확인할 수 없다**고 알려 왔다.

원칙은 Phase 2 와 같다 — **스팟 226건은 줄이지 않는다.** 행을 지우는 대신, 확인된 실제 위치로 고친다.
그래서 실체가 없던 Qualy 3행은 지우지 않고 **공식 홈페이지에 적힌 실제 3곳**(본사 쇼룸 + 공식 판매처 2곳)으로 바꿨다.

## 1. `bk-08` Slow Stitch Studio — 방콕 → 치앙마이

| 필드 | 이전 | 이후 |
|---|---|---|
| `city` | `bangkok` | `chiangmai` |
| `name_kr` | 슬로우 스티치 스튜디오 | 슬로우스티치 스튜디오 (징자이마켓 #604) |
| `name_en` | Slow Stitch Studio | Slowstitch Studio (Jing Jai Market #604) |
| `district` | Ekkamai | Jing Jai Market (#604) |
| `lat` / `lng` | 13.738 / 100.588 (방콕 에까마이) | 18.8081 / 98.9949 (징자이마켓) |
| `distance_str` | BKK 공항에서 18.3 km (차량 약 36분) | CNX 공항에서 5.5 km (차량 약 11분) |
| `google_maps_query` | Slow Stitch Studio+Bangkok | Slowstitch Studio+Jing Jai Market+Chiang Mai |
| `tags` | Indigo · Textile · Ekkamai | Indigo · Textile · Shibori · Jing Jai Market |
| `highlight_kr` | "…Ekkamai, specializing in…" | 징자이마켓 #604 · 영업시간(주중 10–17시, 주말 8–17시) |

근거

- 공식 사이트 **Contact** 페이지: *"Slowstitch Studio - Jing Jai Market / Open everyday / 10am – 5pm (Weekdays) & 8am – 5pm (Weekends) / #604, 46 Atsadathon Rd, Jing Jai Market, Chiang Mai"* — <https://slowstitchstudio.com/contact/>
- 공식 **About**: *"culminating in the establishment of Slowstitch Studio in Chiang Mai"*, 창업자 Kanchalee (Ann) Ngamdamronk · Sergey Tishkin — <https://slowstitchstudio.com/about/>
- The Cloud(2021) 인터뷰: 치앙마이 상깜팽 / 뢰힘카우 지역 스튜디오, 서울 핸드메이드페어·메종에 참가 — <https://readthecloud.com/art-and-culture/creative-local/slow-stitch-studio/>
- Central Group(2023-12): 치앙마이 **징자이 센트럴**의 징자이마켓 입점 브랜드로 소개 — <https://www.centralgroup.com/en/newsroom/corporate-news/565/...>
- 좌표는 OSM Nominatim `Jing Jai Market, Chiang Mai` = 18.8080998, 98.9949021 (2026-12-13 조회).
- 방콕 지점·방콕 상설 매장은 어느 자료에서도 확인되지 않았다(방콕에서는 백화점 편집숍에 상품만 납품).
- `id` 는 `bk-08` 그대로 뒀다 — `?spot=bk-08` 딥링크와 이미 공유된 링크를 깨지 않기 위해서다(도시 접두사와 id 가 어긋나는 것은 의도된 예외).

## 2. Qualy — 실체 없는 '에까마이 체험샵' 3행 정리

기존 3행(`bk-05` · `bk-21` · `bk-27`)은 모두 `district: Ekkamai`, 좌표도 서로 300m 안쪽인데
이름만 `Qualy Design Experience Shop` / `Qualy Design` / `Qualy Design Lab & Experience Shop` 로 달랐다.
**퀄리 공식 사이트 어디에도 에까마이 매장은 없다.** 공식 판매처는 본사(방콜램)와 백화점 입점 코너다.

| id | 이전 | 이후 |
|---|---|---|
| `bk-05` | Qualy Design Experience Shop · Ekkamai · 13.729/100.586 | **Qualy Design Space (본사 쇼룸)** · Bang Khlo · 13.6954/100.5145 |
| `bk-21` | Qualy Design (서큘러 에코 리빙) · Ekkamai Soi 10 · 13.7258/100.5861 | **Qualy @ ECOTOPIA, ICONSIAM 5F** · 13.7268/100.5103 |
| `bk-27` | Qualy Design Lab & Experience Shop · Ekkamai · 13.7258/100.5891 | **Qualy @ ECOTOPIA, Siam Discovery 1F** · 13.7467/100.5315 |

- 세 행 모두 `category` 를 `living`(🌿 리빙·업사이클)으로 통일하고, `instagram` 은 실제 계정 `@qualydesign` 으로 맞췄다
  (`bk-27` 의 `@qualybrand` 는 확인되지 않는 계정이었다). `website` 는 `https://qualydesign.com`.
- `distance_str` 는 새 좌표로 다시 계산했다(BKK 공항 기준 하버사인, 차량 30km/h 가정 — 기존 행과 같은 규칙).

근거

- 공식 Contact(태국어): HEAD OFFICE **131 เจริญราษฎร์ 7 แยก 7 บางโคล่ บางคอแหลม** 10120 · 월–금 8:00–17:00
  / 판매처 목록 **"สารพัดไทย 3F Parade at One Bangkok · ECOTOPIA 5F Icon Siam · ECOTOPIA 1F Siam Discovery ·
  The Urban 3F Gaysorn Amarin · Zeenzone 4F Central World · Medium and More 3F Samyan Mitrtown"** — <https://qualydesign.com/thailand/contact/>
- 공식 Store Locator(영문): New Arriva Co., Ltd, 131 Soi Chareonrat 7 Yeak 7, Bangklo, Bangkolaem, Bangkok 10120 · Plus code MGW7+5R — <https://qualydesign.com/international/store-locator/>
- 매장명 **Qualy Design Space**, 좌표 13.695391, 100.514534, 일요일 휴무 — Google/Exa 장소 데이터(2026-11-24), JobThai 회사 소개(*"Qualy Design Space 131 ซอยเจริญราษฎร์ 7 แยก 7"*, BRT สะพานพระราม 9에서 3분).
- 백화점 좌표는 OSM Nominatim 조회값(2026-12-13): ICONSIAM 13.7268227/100.5102940, Siam Discovery 13.7466866/100.5315293.

> 남은 확인 거리: 본사 **영업시간**은 공식(월–금 8–17)과 구글 지도(월–토 8–18, 일 휴무)가 조금 다르다.
> 데이터에는 공식 표기를 넣고 "방문 전 전화 권장"을 문구에 남겼다.

## 3. 테스트

- `tests/test_data.py::test_city_distribution` 기대값 `bangkok 137 / chiangmai 51` → **`136 / 52`** 로 수정.
  (스팟 총 226건, id 226개, 나머지 규칙은 그대로)
- `python3 -m pytest -q` → **44 passed**. `python3 scripts/build.py` → dist 226 스팟 정상 빌드.
