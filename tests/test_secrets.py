"""비밀값·개인키 흔적 0건 확인 (레포 전체)."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "dist", "baseline", "__pycache__", ".pytest_cache", ".venv", "node_modules"}
# 이 파일은 검사 패턴 자체를 담고 있으므로 스캔에서 뺀다.
SKIP_FILES = {Path(__file__).resolve()}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".woff", ".woff2", ".zip"}

SECRET_PATTERNS = [
    "ghp_",
    "gho_",
    "ghu_",
    "ghs_",
    "ghr_",
    "github_pat_",
    "xoxb-",
    "xoxp-",
    "xapp-",
    "AKIA",
    "ASIA",
    "AIza",
    "-----BEGIN PRIVATE KEY-----",
    "-----BEGIN RSA PRIVATE KEY-----",
    "service_role",
    "SUPABASE_SERVICE_ROLE",
    "sk-proj-",
    "sk-ant-",
    "sk_live_",
    "rk_live_",
    "Bearer eyJ",
]


def _iter_files():
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if path.resolve() in SKIP_FILES:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        yield path


def test_no_secret_patterns():
    hits = []
    for path in _iter_files():
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in SECRET_PATTERNS:
            if pattern in text:
                hits.append(f"{path.relative_to(ROOT)}: {pattern}")
    assert hits == []


def test_no_env_or_key_files_committed():
    bad = [
        path.relative_to(ROOT)
        for path in _iter_files()
        if path.suffix in {".env", ".pem", ".key", ".p12", ".pfx"}
        or path.name.startswith(".env")
    ]
    assert bad == []


def test_no_personal_contact_outside_baseline():
    """Phase 1 스냅샷(baseline/)을 뺀 모든 파일에 개인 메일·전화가 없어야 한다.

    baseline/index.html 은 라이브 원본 고정 기록이라 옛 개인 메일이 남아 있다.
    그 파일은 빌드·배포에 쓰이지 않는다(readme "알려진 한계").
    """
    needles = ("jbpark1121", "1121@gmail.com")
    hits = [
        f"{path.relative_to(ROOT)}"
        for path in _iter_files()
        if any(needle in path.read_text(encoding="utf-8", errors="ignore") for needle in needles)
    ]
    assert hits == []


def test_gitignore_covers_secrets():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for needed in (".env*", "*.key", "service-account*.json"):
        assert needed in ignore
