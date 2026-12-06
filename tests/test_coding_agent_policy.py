"""Policy regression tests for the cloud coding agent's write boundary."""
from scripts import coding_agent


def test_agent_allows_only_intended_application_and_documentation_files():
    assert coding_agent.is_writable("app/routes.py")
    assert coding_agent.is_writable("tests/test_booking_flow.py")
    assert coding_agent.is_writable("docs/feature-notes.md")


def test_agent_rejects_workflows_scripts_configuration_and_dependencies():
    for path in (
        ".github/workflows/ci.yml",
        "scripts/research_agent.py",
        "app/config.py",
        "app/settings.py",
        "app/extensions.py",
        "requirements.txt",
        "requirements-dev.txt",
        "run.py",
    ):
        assert not coding_agent.is_writable(path), path


def test_agent_rejects_sensitive_data_migrations_and_policy_docs():
    for path in (
        "app/instance/local.db",
        "app/migrations/versions/0001.py",
        "app/uploads/private.png",
        "tests/conftest.py",
        "tests/fixtures/passengers.json",
        "docs/research/weekly.md",
        "docs/intelligence/OPERATING_MODEL.md",
    ):
        assert not coding_agent.is_writable(path), path


def test_agent_rejects_traversal_absolute_and_unsupported_files():
    for path in (
        "../outside.py",
        "app/../../outside.py",
        "/tmp/outside.py",
        "app\\\\routes.py",
        "app/static/image.png",
        "app/archive.zip",
        "app/.env",
    ):
        assert not coding_agent.is_writable(path), path


def test_secret_patterns_reject_common_credential_shapes():
    samples = (
        "sk-or-v1-" + "a" * 24,
        "AIza" + "a" * 36,
        "ghp_" + "a" * 30,
        "AKIA1234567890ABCDEF",
        "-----BEGIN PRIVATE KEY-----",
    )
    for sample in samples:
        assert any(pattern.search(sample) for pattern in coding_agent.SECRET_PATTERNS)
