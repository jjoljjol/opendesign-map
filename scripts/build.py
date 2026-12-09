#!/usr/bin/env python3
"""data/*.json + templates/* → dist/index.html

    python3 scripts/build.py                 # → dist/
    python3 scripts/build.py --out /tmp/x    # 다른 출력 폴더

출력은 Phase 1 기준(baseline 과 바이트 동일)을 만족한 뒤 Phase 2·4 에서
스키마가 확장됐다. DB 키 순서는 아래 DB_KEY_ORDER 가 고정한다.
데이터는 오직 data/*.json 에서만 온다.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_JSON_TOKEN = "{{DB_JSON}}"
STYLES_TOKEN = "{{STYLES}}"
APP_JS_TOKEN = "{{APP_JS}}"

# DB 객체의 키 순서 — tests/test_build.py 가 이 순서대로 고정한다.
DB_KEY_ORDER = (
    "version",
    "updated_at",
    "airports",
    "spots",
    "categories",
    "total_curated_spots",
    "calendar_breakdown",
)

DB_INDENT = 6  # baseline 의 DB 직렬화 들여쓰기


def load_json(path: Path):
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def build_db(data_dir: Path) -> dict:
    meta = load_json(data_dir / "meta.json")
    db = {
        "version": meta["version"],
        "updated_at": meta["updated_at"],
        "airports": load_json(data_dir / "airports.json"),
        "spots": load_json(data_dir / "spots.json"),
        "categories": load_json(data_dir / "categories.json"),
        "total_curated_spots": meta["total_curated_spots"],
        "calendar_breakdown": meta["calendar_breakdown"],
    }
    unknown = set(meta) - set(DB_KEY_ORDER)
    if unknown:
        raise SystemExit(f"meta.json 에 알 수 없는 키가 있습니다: {sorted(unknown)}")
    return db


def render(root: Path = ROOT) -> str:
    data_dir = root / "data"
    templates = root / "templates"

    db = build_db(data_dir)
    db_text = json.dumps(db, ensure_ascii=False, indent=DB_INDENT)

    app_js = (templates / "app.js").read_text(encoding="utf-8")
    if DB_JSON_TOKEN not in app_js:
        raise SystemExit("templates/app.js 에 DB 주입 토큰이 없습니다.")
    app_js = app_js.replace(DB_JSON_TOKEN, db_text, 1)

    styles = (templates / "styles.css").read_text(encoding="utf-8")

    page = (templates / "index.html").read_text(encoding="utf-8")
    for token, value in ((STYLES_TOKEN, styles), (APP_JS_TOKEN, app_js)):
        if token not in page:
            raise SystemExit(f"templates/index.html 에 {token} 토큰이 없습니다.")
        page = page.replace(token, value, 1)

    if "{{" in page:
        raise SystemExit("치환되지 않은 템플릿 토큰이 남아 있습니다.")
    return page


def copy_static(root: Path, out_dir: Path) -> list[str]:
    """index.html 이 상대경로로 참조하는 정적 파일을 dist/ 로 복사한다.

    - templates/manifest.json → dist/manifest.json
    - templates/sw.js        → dist/sw.js
    - vendor/                → dist/vendor/ (Leaflet 1.9.4 로컬 자산)
    """
    copied: list[str] = []

    for name in ("manifest.json", "sw.js"):
        src = root / "templates" / name
        if src.exists():
            shutil.copyfile(src, out_dir / name)
            copied.append(name)

    vendor = root / "vendor"
    if vendor.is_dir():
        shutil.copytree(vendor, out_dir / "vendor", dirs_exist_ok=True)
        copied.extend(
            str(path.relative_to(root)) for path in sorted(vendor.rglob("*")) if path.is_file()
        )

    return copied


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="OpenDesign Map 빌더")
    parser.add_argument("--root", type=Path, default=ROOT, help="레포 루트")
    parser.add_argument("--out", type=Path, default=None, help="출력 폴더 (기본 dist/)")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    out_dir = (args.out or root / "dist").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    html = render(root)
    (out_dir / "index.html").write_text(html, encoding="utf-8", newline="")

    static_files = copy_static(root, out_dir)

    db = build_db(root / "data")
    print(
        f"built {out_dir / 'index.html'} — {len(html.encode('utf-8'))} bytes, "
        f"spots {len(db['spots'])}, categories {len(db['categories'])}, "
        f"airports {len(db['airports'])}, "
        f"static {len(static_files)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
