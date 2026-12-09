"""baseline ↔ build 결과 동일성 (Phase 1 완료 기준)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402

BASELINE = ROOT / "baseline" / "index.html"

# 라이브 스냅샷 고정값 — 2026-12-09 https://opendesign-map.pages.dev (360,820 bytes)
BASELINE_SHA256 = "ea3d171b21524fc3f0099c0dd3e72d97a29955be6fd9c10f7159cf07da4e3f2d"
BASELINE_SIZE = 360_820


def _db_from_html(html: str) -> dict:
    start = html.index("/* == DB_INJECTION_START == */")
    end = html.index("/* == DB_INJECTION_END == */", start)
    body = html[start:end]
    body = body[body.index("const DB = ") + len("const DB = "):].strip()
    assert body.endswith(";")
    return json.loads(body[:-1])


def test_baseline_is_untouched_snapshot():
    raw = BASELINE.read_bytes()
    assert len(raw) == BASELINE_SIZE
    assert hashlib.sha256(raw).hexdigest() == BASELINE_SHA256


def test_render_is_byte_identical_to_baseline():
    html = build.render(ROOT)
    assert html.encode("utf-8") == BASELINE.read_bytes()


def test_cli_build_is_byte_identical(tmp_path):
    out = tmp_path / "dist"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build.py"), "--out", str(out)],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )
    assert (out / "index.html").read_bytes() == BASELINE.read_bytes()
    assert (out / "manifest.json").read_bytes() == (ROOT / "templates" / "manifest.json").read_bytes()


def test_db_comes_only_from_json():
    html = build.render(ROOT)
    built = _db_from_html(html)
    spots = json.loads((ROOT / "data" / "spots.json").read_text(encoding="utf-8"))
    airports = json.loads((ROOT / "data" / "airports.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "data" / "meta.json").read_text(encoding="utf-8"))

    assert built["spots"] == spots
    assert built["airports"] == airports
    assert built["version"] == meta["version"]
    assert built["updated_at"] == meta["updated_at"]
    assert built["total_curated_spots"] == meta["total_curated_spots"]
    assert built["calendar_breakdown"] == meta["calendar_breakdown"]
    assert list(built) == list(build.DB_KEY_ORDER)


def test_built_db_key_order_matches_baseline():
    baseline_db = _db_from_html(BASELINE.read_text(encoding="utf-8"))
    built_db = _db_from_html(build.render(ROOT))
    assert list(built_db) == list(baseline_db)


def test_missing_template_token_fails(tmp_path):
    """템플릿이 망가지면 조용히 다른 화면을 내보내지 않고 실패해야 한다."""
    for name in ("data", "templates"):
        target = tmp_path / name
        target.mkdir()
        for src in (ROOT / name).iterdir():
            target.joinpath(src.name).write_bytes(src.read_bytes())

    app_js = tmp_path / "templates" / "app.js"
    app_js.write_text(app_js.read_text(encoding="utf-8").replace(build.DB_JSON_TOKEN, ""), encoding="utf-8")

    with pytest.raises(SystemExit):
        build.render(tmp_path)
