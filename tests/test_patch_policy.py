"""Regression tests for the trusted patch boundary."""
import pytest

from scripts.patch_policy import extract_paths, validate_patch_text


def patch(old, new, body="@@ -1 +1 @@\n-old\n+new\n"):
    old_header = "--- /dev/null" if old is None else f"--- a/{old}"
    new_header = "+++ /dev/null" if new is None else f"+++ b/{new}"
    diff_old = old or new
    diff_new = new or old
    return f"diff --git a/{diff_old} b/{diff_new}\n{old_header}\n{new_header}\n{body}"


def test_allows_only_static_css_and_non_policy_docs():
    assert validate_patch_text(patch("app/static/css/style.css", "app/static/css/style.css")) == [
        "app/static/css/style.css"
    ]
    assert validate_patch_text(patch("docs/feature.md", "docs/feature.md")) == ["docs/feature.md"]


@pytest.mark.parametrize("path", [
    "app/routes.py", "app/models.py", "app/templates/passenger/pay.html",
    "app/static/js/app.js", "tests/test_core.py", "docs/research/report.md",
    "docs/intelligence/OPERATING_MODEL.md", "../outside.css", "app/static/css/../x.css",
])
def test_rejects_sensitive_or_unsupported_paths(path):
    with pytest.raises(ValueError):
        validate_patch_text(patch(path, path))


def test_new_file_header_is_parsed_correctly():
    assert extract_paths(patch(None, "docs/new.md", "@@ -0,0 +1 @@\n+hello\n")) == ["docs/new.md"]


def test_deleted_file_header_is_parsed_correctly():
    assert extract_paths(patch("docs/old.md", None, "@@ -1 +0,0 @@\n-goodbye\n")) == ["docs/old.md"]


@pytest.mark.parametrize("secret", [
    "sk-or-v1-" + "a" * 24,
    "AIza" + "a" * 36,
    "ghp_" + "a" * 30,
    "github_pat_" + "a" * 30,
    "AKIA1234567890ABCDEF",
    "sk_live_" + "a" * 24,
    "xoxb-" + "a" * 20,
    "-----BEGIN PRIVATE KEY-----",
    'api_key="supersecretvalue12345"',
    "eyJabcdefghijk.eyJabcdefghijk.abcdefghijk",
    "https://user:password123@example.com/path",
])
def test_rejects_secret_like_content(secret):
    with pytest.raises(ValueError):
        validate_patch_text(patch("docs/feature.md", "docs/feature.md", f"@@ -1 +1 @@\n-old\n+{secret}\n"))


def test_rejects_quoted_ambiguous_paths():
    value = 'diff --git "a/docs/a b.md" "b/docs/a b.md"\n--- "a/docs/a b.md"\n+++ "b/docs/a b.md"\n'
    with pytest.raises(ValueError):
        extract_paths(value)


def test_rejects_too_many_files():
    value = "".join(
        f"diff --git a/docs/{i}.md b/docs/{i}.md\n--- a/docs/{i}.md\n+++ b/docs/{i}.md\n"
        for i in range(13)
    )
    with pytest.raises(ValueError):
        extract_paths(value)
