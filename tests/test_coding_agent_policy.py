"""Policy regression tests for the cloud coding agent's write boundary."""
from scripts import coding_agent


def test_agent_allows_only_static_css_and_ordinary_documentation():
    assert coding_agent.is_writable("app/static/css/style.css")
    assert coding_agent.is_writable("docs/feature-notes.md")
    assert coding_agent.is_writable("docs/notes.txt")


def test_agent_rejects_application_logic_templates_scripts_and_tests():
    for path in (
        "app/routes.py", "app/models.py", "app/templates/passenger/pay.html",
        "app/static/js/app.js", "tests/test_booking_flow.py",
        ".github/workflows/ci.yml", "scripts/research_agent.py",
        "requirements.txt", "requirements-dev.txt", "run.py",
    ):
        assert not coding_agent.is_writable(path), path


def test_agent_rejects_policy_research_configuration_and_sensitive_data():
    for path in (
        "app/instance/local.db", "app/migrations/versions/0001.py",
        "app/config.py", "app/settings.py", "app/extensions.py",
        "app/uploads/private.png", "tests/conftest.py",
        "tests/fixtures/passengers.json", "docs/research/weekly.md",
        "docs/intelligence/OPERATING_MODEL.md",
    ):
        assert not coding_agent.is_writable(path), path


def test_agent_rejects_traversal_absolute_and_unsupported_files():
    for path in (
        "../outside.py", "app/../../outside.py", "/tmp/outside.py",
        "app\\routes.py", "app/static/css/image.png", "docs/archive.zip",
        "docs/.env",
    ):
        assert not coding_agent.is_writable(path)


def test_agent_uses_shared_secret_patterns():
    from scripts.patch_policy import SECRET_PATTERNS

    assert coding_agent.SECRET_PATTERNS == list(SECRET_PATTERNS)
