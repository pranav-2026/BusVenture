"""Fail-closed validation for untrusted AI-generated patches."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path, PurePosixPath

MAX_PATCH_BYTES = 2_000_000
MAX_FILES = 12
MAX_CHANGED_LINES = 800
ALLOWED_PREFIXES = ("app/static/css/", "docs/")
DENIED_PREFIXES = ("docs/intelligence/", "docs/research/")
ALLOWED_SUFFIXES = (".css", ".md", ".txt")

SECRET_PATTERNS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"sk-or-v1-[A-Za-z0-9]{20,}",
    r"AIza[0-9A-Za-z_-]{30,}",
    r"gh[pousr]_[A-Za-z0-9_]{20,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[0-9A-Z]{16}",
    r"(?<![A-Z0-9])(?:sk|rk)_live_[A-Za-z0-9]{16,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----",
    r"""(?:api[_-]?key|client[_-]?secret|access[_-]?token|password)\s*[:=]\s*['"][^'"\s]{12,}['"]""",
    r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"https?://[^/\s:@]+:[^/\s@]{8,}@",
))


def _clean_path(raw: str, prefix: str) -> str:
    if not raw.startswith(prefix):
        raise ValueError("Patch path is missing its expected git prefix.")
    name = raw[len(prefix):]
    path = PurePosixPath(name)
    if (not name or name.startswith("/") or "\\" in name or
            any(ord(ch) < 32 or ord(ch) == 127 for ch in name) or
            any(part in ("", ".", "..") for part in name.split("/")) or
            str(path) != name or any(ch.isspace() for ch in name) or
            not name.startswith(ALLOWED_PREFIXES) or
            name.startswith(DENIED_PREFIXES) or
            path.suffix.lower() not in ALLOWED_SUFFIXES):
        raise ValueError("Protected or unsupported patch path: " + name)
    return name


def extract_paths(patch_text: str) -> list[str]:
    """Parse only file-header pairs immediately after each diff --git marker."""
    lines = patch_text.splitlines()
    paths: set[str] = set()
    index = 0
    while index < len(lines):
        if not lines[index].startswith("diff --git "):
            index += 1
            continue
        if index + 2 >= len(lines):
            raise ValueError("Incomplete unified-diff file headers.")
        old_header, new_header = lines[index + 1], lines[index + 2]
        if not old_header.startswith("--- ") or not new_header.startswith("+++ "):
            raise ValueError("Malformed unified-diff file headers.")
        old_value = old_header[4:].split("\t", 1)[0]
        new_value = new_header[4:].split("\t", 1)[0]
        if old_value.startswith('"') or new_value.startswith('"'):
            raise ValueError("Quoted patch paths are not supported.")
        if old_value == "/dev/null":
            if not new_value.startswith("b/"):
                raise ValueError("Malformed new-file patch.")
            paths.add(_clean_path(new_value, "b/"))
        elif new_value == "/dev/null":
            if not old_value.startswith("a/"):
                raise ValueError("Malformed deletion patch.")
            paths.add(_clean_path(old_value, "a/"))
        else:
            if not old_value.startswith("a/") or not new_value.startswith("b/"):
                raise ValueError("Unexpected unified-diff file path.")
            paths.add(_clean_path(old_value, "a/"))
            paths.add(_clean_path(new_value, "b/"))
        index += 3
    if not paths or len(paths) > MAX_FILES:
        raise ValueError(f"Patch must change 1-{MAX_FILES} supported files.")
    return sorted(paths)


def validate_patch_text(patch_text: str, raw_size: int | None = None) -> list[str]:
    encoded = patch_text.encode("utf-8")
    if not encoded or len(encoded) > MAX_PATCH_BYTES or (raw_size is not None and raw_size > MAX_PATCH_BYTES):
        raise ValueError("Patch is empty or exceeds 2 MB.")
    if any(marker in patch_text for marker in (
        "GIT binary patch", "Binary files ", "new file mode 120000", "old mode 120000"
    )):
        raise ValueError("Binary or symlink patches are not allowed.")
    for pattern in SECRET_PATTERNS:
        if pattern.search(patch_text):
            raise ValueError("Secret-like content detected in patch.")
    return extract_paths(patch_text)


def validate_and_apply(patch_file: str) -> list[str]:
    patch_path = Path(patch_file)
    raw = patch_path.read_bytes()
    try:
        patch_text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("Patch must be UTF-8 text.") from exc
    paths = validate_patch_text(patch_text, len(raw))
    subprocess.run(["git", "apply", "--check", str(patch_path)], check=True)
    subprocess.run(["git", "apply", str(patch_path)], check=True)
    # Make new files visible to git diff; skip tracked deletions.
    new_files = []
    for name in paths:
        tracked = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", name],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )
        if tracked.returncode and Path(name).is_file():
            new_files.append(name)
    if new_files:
        subprocess.run(["git", "add", "--intent-to-add", "--", *new_files], check=True)
    subprocess.run(["git", "diff", "--check"], check=True)
    stat = subprocess.check_output(["git", "diff", "--numstat"], text=True)
    changed = 0
    for row in stat.splitlines():
        added, removed, *_ = row.split("\t")
        if not added.isdigit() or not removed.isdigit():
            raise ValueError("Binary or non-text changes are not allowed.")
        changed += int(added) + int(removed)
    if changed > MAX_CHANGED_LINES:
        raise ValueError("Patch exceeds 800 changed lines.")
    actual = subprocess.check_output(["git", "diff", "--name-only"], text=True).splitlines()
    untracked = subprocess.check_output(
        ["git", "ls-files", "--others", "--exclude-standard"], text=True
    ).splitlines()
    if sorted(set(actual) | set(untracked)) != paths:
        raise ValueError("Patch headers do not match the applied file changes.")
    return paths


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        raise SystemExit("Usage: python -m scripts.patch_policy PATCH_FILE")
    validated = validate_and_apply(sys.argv[1])
    print("Validated patch paths:")
    for item in validated:
        print("- " + item)
