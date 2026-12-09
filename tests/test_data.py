"""data/*.json 무결성 — Phase 2 정리 이후의 규칙을 고정한다.

Phase 1 은 "원본 결함을 그대로 둔 채 226건"을 고정했다.
Phase 2 는 데이터를 고쳤으므로, 같은 결함이 다시 들어오지 않도록 **규칙**을 고정한다.
"""

from __future__ import annotations

import collections
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# 모든 스팟이 반드시 가져야 하는 필드
SPOT_FIELDS = [
    "id",
    "city",
    "name_kr",
    "name_en",
    "category",
    "category_label",
    "lat",
    "lng",
    "district",
    "instagram",
    "instagram_url",
    "distance_str",
    "tags",
    "highlight_kr",
    "google_maps_query",
]

# 선택 필드 (Phase 2 에서 organizer 추가)
OPTIONAL_SPOT_FIELDS = {
    "highlight_en",
    "published_at",
    "website",
    "google_maps_url",
    "is_talat_maker",
    "signature_item",
    "verification_status",
    "time_slot",
    "days",
    "schedule_note",
    "is_cultural_event",
    "organizer",
}

# 지도 탭 3개가 곧 city 허용값이다.
CITY_BOUNDS = {
    "bangkok": (13.5, 14.0, 100.3, 100.9),
    "chiangmai": (18.5, 19.2, 98.7, 99.2),
    "chuncheon": (33.0, 39.5, 124.0, 132.0),  # 한국 권역 (춘천 탭)
}

EVENT_STATUS_KEYS = ["UNVERIFIED", "UPCOMING_PREVIEW", "LIVE_ACTIVE", "EXPIRED"]

ID_PATTERN = re.compile(r"^[a-z0-9_-]+$")
URL_PATTERN = re.compile(r"^https?://\S+$")


@pytest.fixture(scope="module")
def spots() -> list[dict]:
    return json.loads((DATA / "spots.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def airports() -> dict:
    return json.loads((DATA / "airports.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def meta() -> dict:
    return json.loads((DATA / "meta.json").read_text(encoding="utf-8"))


def test_counts(spots, airports, meta):
    assert len(spots) == 226
    assert len(airports) == 3
    assert meta["version"] == "1.1.0"
    # updated_at 은 마지막 "큐레이션" 시각이다. Phase 2 는 결함만 고쳤으므로 그대로 둔다.
    assert meta["updated_at"] == "2026-10-06T10:50:18.955464"


def test_spot_schema(spots):
    base = set(SPOT_FIELDS)
    allowed = base | OPTIONAL_SPOT_FIELDS
    for spot in spots:
        missing = base - set(spot)
        assert not missing, (spot["id"], sorted(missing))
        assert set(spot) <= allowed, (spot["id"], sorted(set(spot) - allowed))


def test_ids_are_unique_and_dom_safe(spots):
    """Phase 1 의 id 충돌 18종/21행을 정리했다 — 이제 226건 모두 다른 id 다.

    app.js 는 `card-${id}` · `marker-${id}` 로 DOM id 를 만든다. 충돌하면 카드 선택·
    모달 연결이 조용히 깨진다.
    """
    ids = [spot["id"] for spot in spots]
    assert all(isinstance(i, str) and i.strip() for i in ids)
    assert len(set(ids)) == len(ids) == 226
    for spot_id in ids:
        assert ID_PATTERN.match(spot_id), spot_id


def test_renumbered_ids_do_not_collide(spots):
    """중복이던 21행에 부여한 새 id 가 기존 id 와 겹치지 않는다."""
    ids = {spot["id"] for spot in spots}
    for new_id in [f"bk-{n}" for n in range(176, 194)] + [f"kr-cc-{n}" for n in range(26, 29)]:
        assert new_id in ids, new_id


def test_names_present(spots):
    for spot in spots:
        assert spot["name_kr"].strip(), spot["id"]
        assert spot["name_en"].strip(), spot["id"]
        assert spot["category"].strip(), spot["id"]
        assert spot["category_label"].strip(), spot["id"]


def test_coordinates_within_city_bounds(spots):
    for spot in spots:
        assert spot["city"] in CITY_BOUNDS, spot["id"]
        assert isinstance(spot["lat"], float) and isinstance(spot["lng"], float), spot["id"]
        lat_min, lat_max, lng_min, lng_max = CITY_BOUNDS[spot["city"]]
        assert lat_min <= spot["lat"] <= lat_max, (spot["id"], spot["city"], spot["lat"])
        assert lng_min <= spot["lng"] <= lng_max, (spot["id"], spot["city"], spot["lng"])


def test_korean_spots_are_not_labelled_thai(spots):
    """Phase 1 에서 bangkok 으로 잘못 들어간 한국 3건(춘천 약사천·서울 창신·성수)을 고쳤다."""
    for spot in spots:
        if spot["lat"] > 30:
            assert spot["city"] == "chuncheon", (spot["id"], spot["city"])
        else:
            assert spot["city"] in {"bangkok", "chiangmai"}, (spot["id"], spot["city"])


def test_city_distribution(spots):
    counts = collections.Counter(spot["city"] for spot in spots)
    assert dict(counts) == {"bangkok": 137, "chiangmai": 51, "chuncheon": 38}


def test_instagram_links_are_urls_or_empty(spots):
    """Phase 1 에 남아 있던 `"CEA 주관"` 같은 비URL 값 3건을 organizer 로 옮겼다."""
    for spot in spots:
        url = spot["instagram_url"]
        if url is not None:
            assert URL_PATTERN.match(url), (spot["id"], url)
            assert url.startswith("https://"), spot["id"]


def test_website_is_url_or_empty(spots):
    for spot in spots:
        website = spot.get("website")
        if website is not None:
            assert URL_PATTERN.match(website), (spot["id"], website)


def test_moved_link_text_kept_as_organizer(spots):
    by_id = {spot["id"]: spot for spot in spots}
    expected = {
        "event-bangkok_bangkok_design_week_2026": "CEA 주관",
        "event-chiang_mai_chiang_mai_design_week": "TCDC Chiang Mai",
        "event-chuncheon_kim_yujung_literature_festival_sillem_village_craft_market": "김유정문학촌",
    }
    for spot_id, organizer in expected.items():
        assert by_id[spot_id]["organizer"] == organizer
        assert by_id[spot_id]["instagram_url"] is None

    with_organizer = [spot["id"] for spot in spots if spot.get("organizer")]
    assert len(with_organizer) == 7


def test_distance_hints_are_readable(spots):
    """거리 문구는 화면에 그대로 나간다. 내부 메모(영어)나 일정 태그가 섞이면 안 된다."""
    forbidden = ("source row", "stated in", "일정확인]", "LIVE]", "UPCOMING]")
    for spot in spots:
        hint = spot["distance_str"]
        assert hint.strip(), spot["id"]
        for token in forbidden:
            assert token not in hint, (spot["id"], hint)

    # 문화행사 43건은 도시 관문에서 계산한 거리로 통일했다 (Phase 2 추가 정리).
    events = [spot for spot in spots if spot.get("is_cultural_event")]
    for spot in events:
        assert re.search(r"(BKK|CNX) 공항에서 \d+(\.\d)? km|남춘천역에서 \d+(\.\d)? km", spot["distance_str"]), (
            spot["id"],
            spot["distance_str"],
        )


def test_tags_are_string_lists(spots):
    for spot in spots:
        assert isinstance(spot["tags"], list), spot["id"]
        assert all(isinstance(t, str) and t.strip() for t in spot["tags"]), spot["id"]


def test_meta_totals_match_data(spots, meta):
    """meta 는 손으로 적지 않고 데이터에서 설명된다.

    - total_curated_spots = 226 - 문화행사 43건 = 183 (큐레이션 샵/공방 수)
    - calendar_breakdown  = 문화행사 43건의 verification_status 분포
    """
    events = [spot for spot in spots if spot.get("is_cultural_event")]
    assert len(events) == 43
    assert meta["total_curated_spots"] == len(spots) - len(events) == 183

    counts = collections.Counter(spot["verification_status"] for spot in events)
    assert meta["calendar_breakdown"] == {key: counts.get(key, 0) for key in EVENT_STATUS_KEYS}
    assert sum(meta["calendar_breakdown"].values()) == len(events)


def test_airports(airports):
    assert set(airports) == {"chiangmai", "bangkok", "chuncheon"}
    codes = {key: value["code"] for key, value in airports.items()}
    assert codes == {"chiangmai": "CNX", "bangkok": "BKK", "chuncheon": "CCN"}

    for key, airport in airports.items():
        assert airport["type"] in {"airport", "transit_hub"}, key
        assert airport["name_en"].strip() and airport["name_kr"].strip(), key
        assert isinstance(airport["lat"], float) and isinstance(airport["lng"], float), key
        assert airport["hubs"], key

    # 춘천은 공항이 아니라 철도·버스 교통 허브다.
    assert airports["chuncheon"]["type"] == "transit_hub"


def test_bangkok_anchor_is_the_airport_not_downtown(airports):
    """Muse P0 — BKK 최상위 좌표가 도심(13.7367, 100.5231)이라 공항 허브와 25km 어긋났다."""
    bangkok = airports["bangkok"]
    suvarnabhumi = bangkok["hubs"][0]
    assert suvarnabhumi["name_en"] == "Suvarnabhumi International Airport"
    assert (bangkok["lat"], bangkok["lng"]) == (suvarnabhumi["lat"], suvarnabhumi["lng"])
