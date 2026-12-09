"""빌드 결과 검증 (Phase 2).

Phase 1 의 "baseline 과 바이트 동일" 검사는 데이터·템플릿을 고치는 순간 깨진다.
Phase 2 부터는 **빌드가 성립하는가 · 화면이 외부 CDN 없이 자립하는가 ·
데이터가 JSON 에서만 오는가** 를 고정한다. Phase 1 스냅샷은 test_baseline.py 가 지킨다.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build  # noqa: E402

TEMPLATES = ROOT / "templates"


@pytest.fixture(scope="module")
def dist(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build.py"), "--out", str(out)],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )
    return out


@pytest.fixture(scope="module")
def html(dist) -> str:
    return (dist / "index.html").read_text(encoding="utf-8")


def _db_from_html(page: str) -> dict:
    start = page.index("/* == DB_INJECTION_START == */")
    end = page.index("/* == DB_INJECTION_END == */", start)
    body = page[start:end]
    body = body[body.index("const DB = ") + len("const DB = "):].strip()
    assert body.endswith(";")
    return json.loads(body[:-1])


def test_render_leaves_no_template_tokens():
    page = build.render(ROOT)
    assert "{{" not in page and "}}" not in page


def test_db_comes_only_from_json(html):
    built = _db_from_html(html)
    spots = json.loads((ROOT / "data" / "spots.json").read_text(encoding="utf-8"))
    airports = json.loads((ROOT / "data" / "airports.json").read_text(encoding="utf-8"))
    categories = json.loads((ROOT / "data" / "categories.json").read_text(encoding="utf-8"))
    meta = json.loads((ROOT / "data" / "meta.json").read_text(encoding="utf-8"))

    assert built["spots"] == spots
    assert built["airports"] == airports
    assert built["categories"] == categories
    assert built["version"] == meta["version"]
    assert built["updated_at"] == meta["updated_at"]
    assert built["total_curated_spots"] == meta["total_curated_spots"]
    assert built["calendar_breakdown"] == meta["calendar_breakdown"]
    assert list(built) == list(build.DB_KEY_ORDER)


def test_build_is_deterministic(dist, tmp_path):
    second = tmp_path / "second"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build.py"), "--out", str(second)],
        check=True,
        cwd=ROOT,
        capture_output=True,
    )
    assert (second / "index.html").read_bytes() == (dist / "index.html").read_bytes()


def test_cli_matches_render_module(dist):
    assert (dist / "index.html").read_bytes() == build.render(ROOT).encode("utf-8")


def test_no_external_cdn_for_leaflet(html):
    assert "unpkg.com" not in html
    assert "cdnjs" not in html
    assert "jsdelivr" not in html
    assert 'href="vendor/leaflet/leaflet.css"' in html
    assert 'src="vendor/leaflet/leaflet.js"' in html


def test_relative_manifest_and_start_url(html, dist):
    """GitHub Pages 하위 경로(/opendesign-map/)에서도 PWA 설치가 깨지지 않아야 한다."""
    assert '<link rel="manifest" href="manifest.json">' in html
    assert 'href="/manifest.json"' not in html

    manifest = json.loads((dist / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["start_url"] == "."
    assert not manifest["start_url"].startswith("/")


def test_service_worker_is_built_and_registered(html, dist):
    sw = (dist / "sw.js").read_text(encoding="utf-8")
    assert re.search(r"const CACHE_NAME = 'opendesign-map-v\\d+';", sw), sw[:200]
    # 두들 타일 수정으로 templates 를 고쳤으므로 캐시를 v3 로 올린다 (안 올리면 기존 방문자가 옛 화면을 본다).
    assert "const CACHE_NAME = 'opendesign-map-v3';" in sw
    assert "navigator.serviceWorker.register('sw.js')" in html


def test_app_shell_assets_exist_in_dist(dist):
    """sw.js 가 미리 캐시하는 파일이 dist 에 실제로 있어야 한다 (없으면 설치가 실패한다)."""
    sw = (dist / "sw.js").read_text(encoding="utf-8")
    shell = re.search(r"const APP_SHELL = \\[(.*?)\\];", sw, re.S).group(1)
    paths = re.findall(r"'([^']+)'", shell)
    assert paths, "APP_SHELL 이 비어 있다"

    for path in paths:
        target = (dist / path).resolve() if path != "./" else dist
        assert target.exists(), path


def test_relative_assets_referenced_by_html_exist(dist, html):
    """index.html 이 상대경로로 부르는 자산이 dist 안에 있어야 한다."""
    refs = re.findall(r'(?:href|src)="((?!https?:|#|mailto:)[^"]+)"', html)
    local = [ref for ref in refs if not ref.startswith(("data:", "javascript:"))]
    assert "vendor/leaflet/leaflet.css" in local
    assert "vendor/leaflet/leaflet.js" in local
    for ref in local:
        assert (dist / ref).exists(), ref


def test_no_personal_email_left(html):
    # 옛 푸터의 개인 메일 주소는 배포 산출물에서 완전히 빠졌다.
    assert "mailto:" not in html
    assert "@gmail.com" not in html


def test_footer_points_to_brand_issues(html):
    assert "github.com/jjoljjol/opendesign-map/issues" in html
    assert "AIorSI" in html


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


def test_three_city_copy(html, dist):
    """Phase 4: 제목·설명·manifest 를 치앙마이·방콕·춘천 3도시 기준으로 정리한다."""
    title = re.search(r"<title>(.*?)</title>", html).group(1)
    for city in ("치앙마이", "방콕", "춘천"):
        assert city in title, title
    desc = re.search(r'<meta name="description" content="([^"]+)"', html).group(1)
    for city in ("치앙마이", "방콕", "춘천"):
        assert city in desc, desc
    manifest = json.loads((dist / "manifest.json").read_text(encoding="utf-8"))
    for city in ("Chiang Mai", "Bangkok", "Chuncheon"):
        assert city in manifest["description"], manifest["description"]


def test_no_internal_memos_in_built_html(html):
    """Phase 4: schedule_note 내부 메모가 화면(주입 DB 포함)에 새지 않는다."""
    assert "the source row" not in html
    assert "Korean:" not in html


def test_phase4_ui_elements_present(html):
    """Phase 4: 검색 지우기·결과 수·즐겨찾기 pill·공유 버튼·토스트 요소가 있다."""
    for element_id in (
        "search-clear",
        "search-meta",
        "pill-favorites",
        "category-pills-generated",
        "modal-share-btn",
        "modal-fav-btn",
        "share-url-input",
        "modal-district-row",
        "modal-seoul",
        "modal-status",
        "modal-detail",
        "toast",
    ):
        assert f'id="{element_id}"' in html, element_id
    # 고정 pill 은 그대로 두고, 나머지 그룹 pill 은 JS 가 데이터에서 만든다.
    assert 'id="pill-all"' in html
    assert 'id="pill-calendar"' in html
    assert 'id="pill-bridge"' in html
    # 하드코딩 10개 pill 은 사라졌다 (talat_makers pill 포함).
    assert "filterCategory('talat_makers'" not in html
    assert "filterCategory('product'" not in html
