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

# 선택 필드 (Phase 2 에서 organizer 추가 · Phase 4 에서 status/area/category_detail 추가)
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
    "status",
    "area",
    "category_detail",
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
    assert meta["version"] == "1.2.0"
    # updated_at 은 마지막 "큐레이션" 시각이다. Phase 4 도 결함·라벨 정리만 했으므로 그대로 둔다.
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
    """Phase 5: 치앙마이 징자이마켓의 Slowstitch Studio(bk-08)를 방콕 탭에서 치앙마이 탭으로 옮겼다."""
    counts = collections.Counter(spot["city"] for spot in spots)
    assert dict(counts) == {"bangkok": 136, "chiangmai": 52, "chuncheon": 38}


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


# ---- Phase 4: 카테고리 정리·서울 표기·schedule_note·status ----

@pytest.fixture(scope="module")
def categories() -> list[dict]:
    return json.loads((DATA / "categories.json").read_text(encoding="utf-8"))


# verification_status → status (화면 표시용) 매핑
STATUS_MAP = {
    "LIVE_ACTIVE": "live",
    "UPCOMING_PREVIEW": "upcoming",
    "UNVERIFIED": "unverified",
    "EXPIRED": "expired",
}


def test_categories_file(categories, spots):
    """data/categories.json — 21종 category 키를 10개 이하 그룹으로 묶는다."""
    assert 1 <= len(categories) <= 10
    labels = [g["label"] for g in categories]
    assert len(set(labels)) == len(labels), "그룹 라벨이 겹친다"
    groups = [g["group"] for g in categories]
    assert len(set(groups)) == len(groups), "그룹 키가 겹친다"
    for g in categories:
        assert g["label"].strip(), g
        assert g["keys"], g["group"]  # 빈 그룹 없음
        assert "📅" not in g["label"], g["group"]  # 📅 접두는 category_label 에서 제거

    # 모든 category 키가 어떤 그룹에든 속한다 (pill 미커버 0건).
    covered = {key for g in categories for key in g["keys"]}
    assert covered == {spot["category"] for spot in spots}, sorted(
        {spot["category"] for spot in spots} - covered
    )


def test_category_labels_normalized(spots, categories):
    """category_label 105종 → 10종 그룹 라벨. 한 스팟짜리 라벨이 없다."""
    labels = {spot["category_label"] for spot in spots}
    assert len(labels) <= 10
    assert labels == {g["label"] for g in categories}
    for label in labels:
        assert "📅" not in label, label
    counts = collections.Counter(spot["category_label"] for spot in spots)
    assert min(counts.values()) >= 4, dict(counts)  # 가장 작은 그룹도 4건
    assert sum(counts.values()) == 226


def test_pill_coverage(spots, categories):
    """226건 전부 어떤 그룹 pill 로든 도달한다 (미커버 0건)."""
    group_of = {key: g["group"] for g in categories for key in g["keys"]}
    counts = collections.Counter(group_of[spot["category"]] for spot in spots)
    assert sum(counts.values()) == 226
    assert set(counts) == {g["group"] for g in categories}


def test_schedule_note_has_no_internal_memos(spots):
    """schedule_note 의 내부 메모 문구(영어 작업 메모)를 제거했다."""
    for spot in spots:
        note = spot.get("schedule_note") or ""
        assert "the source row" not in note, (spot["id"], note)
        assert "Korean:" not in note, (spot["id"], note)


def test_event_status_field(spots, meta):
    """문화행사 43건에 화면 표시용 status 필드를 둔다 (verification_status 승격)."""
    events = [spot for spot in spots if spot.get("is_cultural_event")]
    assert len(events) == 43
    for spot in events:
        assert spot.get("status") == STATUS_MAP[spot["verification_status"]], spot["id"]
    # 비행사 스팟에는 status 가 없다.
    for spot in spots:
        if not spot.get("is_cultural_event"):
            assert "status" not in spot, spot["id"]
    counts = collections.Counter(spot["status"] for spot in events)
    assert dict(counts) == {"live": 12, "upcoming": 8, "unverified": 22, "expired": 1}
    assert counts["live"] == meta["calendar_breakdown"]["LIVE_ACTIVE"]
    assert counts["upcoming"] == meta["calendar_breakdown"]["UPCOMING_PREVIEW"]
    assert counts["unverified"] == meta["calendar_breakdown"]["UNVERIFIED"]
    assert counts["expired"] == meta["calendar_breakdown"]["EXPIRED"]


def test_seoul_area_badge(spots):
    """서울 탭 분리 안 함(3탭 고정) — 서울 2건은 area: "서울" + 배지로만 표기한다."""
    seoul = [spot for spot in spots if spot.get("area") == "서울"]
    assert {spot["id"] for spot in seoul} == {"kr-cc-27", "kr-cc-28"}
    for spot in seoul:
        assert spot["city"] == "chuncheon", spot["id"]  # 한국 탭에 묶인 채로 둔다
    assert not any(spot["city"] == "seoul" for spot in spots)
    assert not any(spot.get("area") for spot in spots if spot["id"] not in {"kr-cc-27", "kr-cc-28"})


def test_category_detail_is_detail(spots, categories):
    """category_detail 은 그룹 라벨에 없는 세부 설명만 둔다 (이모지 제거된 형태)."""
    group_ko = {
        g["group"]: re.sub(r"^[^\w가-힣]+", "", g["label"]).strip() for g in categories
    }
    group_of = {key: g["group"] for g in categories for key in g["keys"]}
    for spot in spots:
        detail = spot.get("category_detail")
        if detail is None:
            continue
        assert isinstance(detail, str) and detail.strip(), spot["id"]
        assert detail != group_ko[group_of[spot["category"]]], spot["id"]
        assert not detail.startswith(("🏺", "🧵", "🪵", "🏛️", "🎪", "🌿", "☕", "🎒", "🇰🇷", "🖼️", "📅")), spot["id"]
