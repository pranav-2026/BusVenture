"""Policy regression tests for the controlled feature agent."""
from scripts import coding_agent


def test_agent_allows_css_docs_and_isolated_new_feature_files():
    for path in (
        "app/static/css/style.css", "docs/feature-notes.md",
        "app/features/landing.py", "app/templates/features/help.html",
        "app/static/js/features/search.js", "tests/test_ai_features_help.py",
        "app/__init__.py",
    ):
        assert coding_agent.is_writable(path), path


def test_agent_rejects_sensitive_existing_application_files():
    for path in (
        "app/routes.py", "app/models.py", "app/stage8_routes.py",
        "app/admin_pro_routes.py", "app/extensions.py", "config.py",
        "app/templates/auth/login.html", "app/templates/passenger/pay.html",
        "app/static/js/app.js", "tests/test_core.py", "tests/conftest.py",
        ".github/workflows/ci.yml", "scripts/research_agent.py",
        "requirements.txt", "requirements-dev.txt", "run.py",
    ):
        assert not coding_agent.is_writable(path), path


def test_agent_rejects_research_policy_and_sensitive_data():
    for path in (
        "instance/local.db", "migrations/versions/0001.py",
        "app/settings.py", "app/uploads/private.png", "tests/fixtures/passengers.json",
        "docs/research/weekly.md", "docs/intelligence/OPERATING_MODEL.md",
        "app/templates/passenger/book.html", "app/templates/passenger/booking.html",
    ):
        assert not coding_agent.is_writable(path)


def test_agent_rejects_existing_test_files_and_nested_docs():
    for path in ("tests/test_core.py", "tests/test_ai_features.py",
                 "docs/research.md", "docs/intelligence/notes.md",
                 "app/static/js/app.js", "app/templates/index.html"):
        assert not coding_agent.is_writable(path)


def test_agent_uses_shared_secret_patterns():
    from scripts.patch_policy import SECRET_PATTERNS
    assert coding_agent.SECRET_PATTERNS == list(SECRET_PATTERNS)
