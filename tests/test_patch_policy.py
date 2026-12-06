"""Regression tests for the trusted controlled-feature patch boundary."""
import pytest
from scripts.patch_policy import changed_paths_from_status, extract_file_changes, extract_paths, validate_patch_text


def patch(old, new, body="@@ -1 +1 @@\n-old\n+new\n"):
    old_header = "--- /dev/null" if old is None else f"--- a/{old}"
    new_header = "+++ /dev/null" if new is None else f"+++ b/{new}"
    a, b = old or new, new or old
    return f"diff --git a/{a} b/{b}\n{old_header}\n{new_header}\n{body}"


def test_allows_css_docs_and_new_feature_files():
    allowed = (
        "app/static/css/style.css", "docs/feature.md",
        "app/features/landing.py", "app/templates/features/help.html",
        "tests/test_ai_features_help.py",
    )
    for path in allowed:
        old = path if path.startswith(("app/static/css/", "docs/")) else None
        assert validate_patch_text(patch(old, path)) == [path]


def test_allows_only_explicit_integration_paths():
    approved = {
        "app/models.py": "modified", "app/routes.py": "modified",
        "config.py": "modified", "requirements.txt": "modified",
        "app/templates/auth/login.html": "modified",
        "app/templates/auth/register.html": "modified",
        "app/templates/passenger/booking.html": "modified",
        "app/services/tickets.py": "added", "app/services/email.py": "added",
        "app/templates/auth/verify_otp.html": "added",
        "app/templates/emails/ticket.html": "added",
        "tests/test_supabase_auth.py": "added",
        "scripts/migrate_sqlite_to_postgres.py": "added",
        "docs/SUPABASE_BREVO_SETUP.md": "added",
    }
    for path, status in approved.items():
        old = path if status == "modified" else None
        assert validate_patch_text(patch(old, path)) == [path]


def test_allows_only_app_init_as_modified_python_file():
    assert validate_patch_text(patch("app/__init__.py", "app/__init__.py")) == ["app/__init__.py"]


@pytest.mark.parametrize("path", [
    "app/stage8_routes.py", "app/admin_pro_routes.py",
    "app/extensions.py", "app/templates/passenger/pay.html",
    "app/static/js/app.js", "tests/test_core.py", "tests/conftest.py",
    "docs/research/report.md", "docs/intelligence/OPERATING_MODEL.md",
    ".github/workflows/ci.yml", "../outside.css",
    "app/static/css/../x.css", "app/templates/index.html", "tests/test_ai_features.py",
])
def test_rejects_sensitive_or_unapproved_paths(path):
    with pytest.raises(ValueError):
        validate_patch_text(patch(path, path))


def test_rejects_deletions_and_feature_file_modifications():
    with pytest.raises(ValueError):
        validate_patch_text(patch("docs/old.md", None, "@@ -1 +0,0 @@\n-goodbye\n"))
    with pytest.raises(ValueError):
        validate_patch_text(patch("app/features/landing.py", "app/features/landing.py"))


def test_new_file_header_and_change_status():
    assert extract_file_changes(patch(None, "app/features/landing.py")) == {"app/features/landing.py": "added"}
    assert extract_file_changes(patch("docs/feature.md", "docs/feature.md")) == {"docs/feature.md": "modified"}


@pytest.mark.parametrize("secret", [
    "sk-or-v1-" + "a"*24, "AIza" + "a"*36, "ghp_" + "a"*30,
    "github_pat_" + "a"*30, "AKIA1234567890ABCDEF", "sk_live_" + "a"*24,
    "xoxb-" + "a"*20, "-----BEGIN PRIVATE KEY-----",
    'api_key="supersecretvalue12345"', "eyJabcdefghijk.eyJabcdefghijk.abcdefghijk",
    "https://user:password123@example.com/path",
])
def test_rejects_secret_like_content(secret):
    with pytest.raises(ValueError):
        validate_patch_text(patch("docs/feature.md", "docs/feature.md", f"@@ -1 +1 @@\n-old\n+{secret}\n"))


def test_rejects_quoted_paths():
    value = 'diff --git "a/docs/a b.md" "b/docs/a b.md"\n--- "a/docs/a b.md"\n+++ "b/docs/a b.md"\n'
    with pytest.raises(ValueError):
        extract_paths(value)


def test_rejects_too_many_files():
    value = "".join(f"diff --git a/docs/{i}.md b/docs/{i}.md\n--- a/docs/{i}.md\n+++ b/docs/{i}.md\n" for i in range(13))
    with pytest.raises(ValueError):
        extract_paths(value)


def test_feature_ast_accepts_only_public_read_only_template_view():
    from scripts.patch_policy import validate_feature_source

    validate_feature_source(
        "from flask import Blueprint, render_template\n"
        "features = Blueprint('features', __name__)\n"
        "@features.route('/features/help', methods=['GET'])\n"
        "def help_page():\n"
        "    return render_template('features/help.html')\n"
    )


@pytest.mark.parametrize("source", [
    "import os\nfeatures = Blueprint('features', __name__)\n",
    "from flask import Blueprint, render_template\nfeatures = Blueprint('features', __name__)\n"
    "@features.route('/x', methods=['POST'])\ndef page():\n    return render_template('features/x.html')\n",
    "from flask import Blueprint, render_template\nfeatures = Blueprint('features', __name__)\n"
    "@features.route('/x')\ndef page():\n    return render_template('index.html')\n",
    "from flask import Blueprint, render_template\nfeatures = Blueprint('features', __name__)\n"
    "@features.route('/x')\ndef page():\n    return render_template('features/x.html', user=__import__('os'))\n",
])
def test_feature_ast_rejects_imports_methods_and_dynamic_template_context(source):
    from scripts.patch_policy import validate_feature_source
    with pytest.raises(ValueError):
        validate_feature_source(source)


def test_changed_paths_from_git_status_includes_untracked_and_intent_to_add():
    status = (
        " M app/__init__.py\n"
        " A app/features/landing.py\n"
        "?? app/templates/features/travel_info.html\n"
    )
    assert changed_paths_from_status(status) == [
        "app/__init__.py",
        "app/features/landing.py",
        "app/templates/features/travel_info.html",
    ]


@pytest.mark.parametrize("status", [
    "M  app/__init__.py\\n",
    "R  old.py -> new.py\\n",
    "UU app/__init__.py\\n",
    "?? \"path with spaces.py\"\\n",
])
def test_changed_paths_from_git_status_rejects_staged_renamed_or_ambiguous_entries(status):
    with pytest.raises(ValueError):
        changed_paths_from_status(status)
