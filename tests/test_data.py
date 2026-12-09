"""data/*.json 무결성 — 값 변경 없이 226건·3건이 그대로인지."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# 모든 스팟이 반드시 가져야 하는 필드 (원본 DB 기준)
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

# 원본에 선택적으로 붙는 필드 (문화행사·큐레이션 확장분)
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
}

# 도시별 좌표 유효 범위 (태국·대한민국)
BOUNDS = {
    "chiangmai": (5.0, 21.0, 97.0, 106.0),
    "bangkok": (5.0, 21.0, 97.0, 106.0),
    "chuncheon": (33.0, 39.5, 124.0, 132.0),
}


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
    assert meta["total_curated_spots"] == 183
    assert meta["updated_at"] == "2026-10-06T10:50:18.955464"
    assert meta["version"] == "1.0.0"


def test_spot_schema(spots):
    base = set(SPOT_FIELDS)
    allowed = base | OPTIONAL_SPOT_FIELDS
    for spot in spots:
        missing = base - set(spot)
        assert not missing, (spot["id"], sorted(missing))
        assert set(spot) <= allowed, (spot["id"], sorted(set(spot) - allowed))


def test_ids_present(spots):
    ids = [s["id"] for s in spots]
    assert all(isinstance(i, str) and i.strip() for i in ids)


def test_known_id_collisions_are_unchanged(spots):
    """원본에 id 충돌이 있다 — 값 변경 금지 원칙 때문에 Phase 1 에서는 그대로 둔다.

    Phase 2 데이터 검증에서 새 id 를 부여하면 이 숫자를 함께 고친다.
    """
    seen: dict[str, int] = {}
    for spot in spots:
        seen[spot["id"]] = seen.get(spot["id"], 0) + 1
    dupes = {key: count for key, count in seen.items() if count > 1}
    assert len(dupes) == 18
    assert sum(count - 1 for count in dupes.values()) == 21


def test_names_present(spots):
    for spot in spots:
        assert spot["name_kr"].strip(), spot["id"]
        assert spot["name_en"].strip(), spot["id"]
        assert spot["category_label"].strip(), spot["id"]


def test_coordinates_within_bounds(spots):
    """좌표는 도시 권역 안에 있다. 원본에 도시 라벨이 틀린 3건이 있다 — Phase 2 정리 대상."""
    mismatched = []
    for spot in spots:
        assert spot["city"] in BOUNDS, spot["id"]
        lat_min, lat_max, lng_min, lng_max = BOUNDS[spot["city"]]
        if not (lat_min <= spot["lat"] <= lat_max and lng_min <= spot["lng"] <= lng_max):
            mismatched.append((spot["id"], spot["city"], spot["lat"], spot["lng"]))
    assert [m[0] for m in mismatched] == ["bk-124", "bk-125", "bk-126"]
    # 실제 좌표는 서울·춘천 (대한민국) — 원본에서 city 만 bangkok 으로 잘못 들어갔다.
    for _, _, lat, lng in mismatched:
        assert 33.0 <= lat <= 39.5 and 124.0 <= lng <= 132.0


def test_city_distribution(spots):
    counts: dict[str, int] = {}
    for spot in spots:
        counts[spot["city"]] = counts.get(spot["city"], 0) + 1
    assert counts == {"bangkok": 140, "chiangmai": 51, "chuncheon": 35}


def test_instagram_links(spots):
    """링크는 https 이거나 비어 있다. 원본에 남은 비URL 값 3건은 Phase 2 에서 정리."""
    odd = []
    for spot in spots:
        url = spot["instagram_url"]
        if url and not url.startswith("https://"):
            odd.append(spot["id"])
    assert len(odd) == 3


def test_tags_are_string_lists(spots):
    for spot in spots:
        assert isinstance(spot["tags"], list), spot["id"]
        assert all(isinstance(t, str) and t.strip() for t in spot["tags"]), spot["id"]


def test_airports(airports):
    assert set(airports) == {"chiangmai", "bangkok", "chuncheon"}
    codes = {key: value["code"] for key, value in airports.items()}
    assert codes == {"chiangmai": "CNX", "bangkok": "BKK", "chuncheon": "CCN"}
    for key, airport in airports.items():
        assert airport["type"] in {"airport", "transit_hub"}, key
        assert airport["name_en"].strip() and airport["name_kr"].strip(), key
        assert isinstance(airport["lat"], float) and isinstance(airport["lng"], float), key
        assert airport["hubs"], key
