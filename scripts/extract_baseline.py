#!/usr/bin/env python3
"""baseline/index.html → data/*.json + templates/*

Phase 1 원본 회수용 1회성 스크립트. 라이브 HTML(2026-12-09 스냅샷)에서
`const DB` 를 떼어 JSON 으로 나누고, 화면(CSS·JS·HTML)을 templates/ 로 분리한다.

값은 하나도 바꾸지 않는다. 실행 결과는 반드시 baseline 과 바이트 단위로
같은 dist 를 만들 수 있어야 하며, scripts/build.py 가 그 역방향을 맡는다.

    python3 scripts/extract_baseline.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASELINE = ROOT / "baseline" / "index.html"
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"

DB_START = "/* == DB_INJECTION_START == */"
DB_END = "/* == DB_INJECTION_END == */"
DB_PREFIX = "const DB = "
DB_JSON_TOKEN = "{{DB_JSON}}"
STYLES_TOKEN = "{{STYLES}}"
APP_JS_TOKEN = "{{APP_JS}}"


def _slice(html: str, open_tag: str, close_tag: str) -> tuple[int, int]:
    """첫 번째 open_tag~close_tag 의 내부 구간 (여러 개면 첫 것)."""
    start = html.index(open_tag) + len(open_tag)
    end = html.index(close_tag, start)
    return start, end


def extract_db(html: str) -> dict:
    start = html.index(DB_START) + len(DB_START)
    end = html.index(DB_END, start)
    block = html[start:end]
    body = block[block.index(DB_PREFIX) + len(DB_PREFIX):].strip()
    if not body.endswith(";"):
        raise SystemExit("DB 블록이 ';' 로 끝나지 않습니다 — baseline 형식이 바뀌었습니다.")
    return json.loads(body[:-1])


def dump(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    html = BASELINE.read_text(encoding="utf-8")

    db = extract_db(html)
    meta = {
        "version": db["version"],
        "updated_at": db["updated_at"],
        "total_curated_spots": db["total_curated_spots"],
        "calendar_breakdown": db["calendar_breakdown"],
    }

    DATA.mkdir(exist_ok=True)
    TEMPLATES.mkdir(exist_ok=True)

    (DATA / "spots.json").write_text(dump(db["spots"]), encoding="utf-8")
    (DATA / "airports.json").write_text(dump(db["airports"]), encoding="utf-8")
    (DATA / "meta.json").write_text(dump(meta), encoding="utf-8")

    style_start, style_end = _slice(html, "<style>", "</style>")
    script_start, script_end = _slice(html, "<script>", "</script>")
    styles = html[style_start:style_end]
    script = html[script_start:script_end]

    # JS 안의 DB 본문만 토큰으로 바꿔 둔다 (build.py 가 JSON 을 채운다).
    db_block_start = html.index(DB_START) + len(DB_START)
    db_block_end = html.index(DB_END, db_block_start)
    db_body = html[db_block_start:db_block_end]
    json_text = db_body[db_body.index(DB_PREFIX) + len(DB_PREFIX):].strip()[:-1]
    if json_text not in script:
        raise SystemExit("DB JSON 이 script 구간 안에 없습니다 — baseline 구조가 바뀌었습니다.")
    script_template = script.replace(json_text, DB_JSON_TOKEN, 1)

    (TEMPLATES / "styles.css").write_text(styles, encoding="utf-8")
    (TEMPLATES / "app.js").write_text(script_template, encoding="utf-8")

    page = html
    page = page[:style_start] + STYLES_TOKEN + page[style_end:]
    # 앞에서 자른 만큼 script 위치가 달라지므로 다시 찾는다.
    s2 = page.index("<script>") + len("<script>")
    e2 = page.index("</script>", s2)
    page = page[:s2] + APP_JS_TOKEN + page[e2:]
    (TEMPLATES / "index.html").write_text(page, encoding="utf-8")

    print(f"spots: {len(db['spots'])}  airports: {len(db['airports'])}")
    print(f"styles.css: {len(styles)} chars  app.js: {len(script_template)} chars")
    print(f"templates/index.html: {len(page)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
