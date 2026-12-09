"""baseline/index.html — Phase 1 시점 스냅샷 보존 확인.

이 파일은 더 이상 빌드 결과와 같지 않다(Phase 2 에서 데이터·템플릿을 고쳤다).
"라이브 원본이 무엇이었는지"를 증명하는 고정 기록이므로 수정하지 않는다.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

BASELINE = Path(__file__).resolve().parent.parent / "baseline" / "index.html"

# 2026-12-09 https://opendesign-map.pages.dev 라이브 스냅샷 (360,820 bytes)
BASELINE_SHA256 = "ea3d171b21524fc3f0099c0dd3e72d97a29955be6fd9c10f7159cf07da4e3f2d"
BASELINE_SIZE = 360_820


def test_baseline_is_untouched_phase1_snapshot():
    raw = BASELINE.read_bytes()
    assert len(raw) == BASELINE_SIZE
    assert hashlib.sha256(raw).hexdigest() == BASELINE_SHA256


def test_baseline_still_holds_the_original_defects():
    """Phase 1 스냅샷은 원본 결함을 그대로 품고 있어야 한다(고친 것은 data/ 쪽이다)."""
    html = BASELINE.read_text(encoding="utf-8")
    assert "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" in html
    assert '<link rel="manifest" href="/manifest.json">' in html
    assert "mailto:" in html  # 옛 개인 메일 푸터 (스냅샷에만 남아 있다)
