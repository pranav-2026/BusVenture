"""Fail-closed policy for autonomous public-feature proposals."""
from __future__ import annotations
import ast
import re
import subprocess
from pathlib import Path, PurePosixPath

MAX_PATCH_BYTES = 2_000_000
MAX_FILES = 20
MAX_CHANGED_LINES = 2000
DENIED_PREFIXES = ("docs/intelligence/", "docs/research/")
SECRET_PATTERNS = tuple(re.compile(pattern, re.IGNORECASE) for pattern in (
    r"sk-or-v1-[A-Za-z0-9]{20,}", r"AIza[0-9A-Za-z_-]{30,}",
    r"gh[pousr]_[A-Za-z0-9_]{20,}", r"github_pat_[A-Za-z0-9_]{20,}",
    r"AKIA[0-9A-Z]{16}", r"(?<![A-Z0-9])(?:sk|rk)_live_[A-Za-z0-9]{16,}",
    r"xox[baprs]-[A-Za-z0-9-]{10,}", r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----",
    r"""(?:api[_-]?key|client[_-]?secret|access[_-]?token|password)\s*[:=]\s*['"][^'"\s]{12,}['"]""",
    r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"https?://[^/\s:@]+:[^/\s@]{8,}@",
))

def _path(raw: str, prefix: str) -> str:
    if not raw.startswith(prefix):
        raise ValueError("Malformed diff path.")
    name = raw[len(prefix):]
    p = PurePosixPath(name)
    if (not name or name.startswith("/") or "\\" in name or str(p) != name or
        any(x in ("", ".", "..") for x in name.split("/")) or
        any(ord(c) < 32 or ord(c) == 127 or c.isspace() for c in name)):
        raise ValueError("Unsafe or ambiguous patch path.")
    return name

def allowed(path: str, status: str) -> bool:
    if status == "deleted" or path.startswith(("docs/research", "docs/intelligence")):
        return False
    # Narrow, explicitly approved one-time Supabase/OTP/Brevo integration scope.
    integration = {
        "app/__init__.py": "modified", "app/models.py": "modified",
        "app/routes.py": "modified", "config.py": "modified",
        "requirements.txt": "modified",
        "app/templates/auth/login.html": "modified",
        "app/templates/auth/register.html": "modified",
        "app/templates/passenger/booking.html": "modified",
        "scripts/patch_policy.py": "modified",
        "tests/test_patch_policy.py": "modified",
        "app/services/__init__.py": "added",
        "app/services/tickets.py": "added",
        "app/services/email.py": "added",
        "app/templates/auth/verify_otp.html": "added",
        "app/templates/emails/ticket.html": "added",
        "tests/test_supabase_auth.py": "added",
        "scripts/migrate_sqlite_to_postgres.py": "added",
        "docs/SUPABASE_BREVO_SETUP.md": "added",
    }
    if path in integration:
        return status == integration[path]
    suffix = PurePosixPath(path).suffix.lower()
    if path.startswith("app/static/css/"): return suffix == ".css"
    if path.startswith("docs/") and path.count("/") == 1: return suffix in (".md", ".txt")
    if path == "app/features/landing.py": return status == "added"
    if path.startswith("app/templates/features/"): return status == "added" and suffix == ".html"
    return bool(re.fullmatch(r"tests/test_ai_features_[a-z0-9_]+\\.py", path)) and status == "added"

def extract_file_changes(text: str) -> dict[str, str]:
    lines = text.splitlines()
    changes: dict[str, str] = {}
    i = 0
    while i < len(lines):
        if not lines[i].startswith("diff --git "):
            i += 1
            continue
        header = i + 1
        while header < len(lines) and not lines[header].startswith("--- "):
            meta = lines[header]
            if not (meta.startswith("index ") or meta in ("new file mode 100644", "old mode 100644", "new mode 100644")):
                raise ValueError("Unexpected diff metadata.")
            header += 1
        if header + 1 >= len(lines) or not lines[header + 1].startswith("+++ "):
            raise ValueError("Malformed unified diff headers.")
        old, new = lines[header][4:].split("\t",1)[0], lines[header+1][4:].split("\t",1)[0]
        if old.startswith('"') or new.startswith('"'): raise ValueError("Quoted paths are not supported.")
        if old == "/dev/null":
            if not new.startswith("b/"): raise ValueError("Malformed added file.")
            path, status = _path(new,"b/"), "added"
        elif new == "/dev/null":
            if not old.startswith("a/"): raise ValueError("Malformed deleted file.")
            path, status = _path(old,"a/"), "deleted"
        else:
            if not old.startswith("a/") or not new.startswith("b/"): raise ValueError("Malformed file path.")
            a,b = _path(old,"a/"),_path(new,"b/")
            if a != b: raise ValueError("Renames are not allowed.")
            path,status = a,"modified"
        if path in changes or not allowed(path,status):
            raise ValueError(f"AI change outside approved scope: {path} ({status}).")
        changes[path] = status
        i = header + 2
    if not changes or len(changes) > MAX_FILES: raise ValueError(f"Patch must change 1-{MAX_FILES} approved files.")
    return changes

def extract_paths(text: str) -> list[str]:
    return sorted(extract_file_changes(text))

def validate_patch_text(text: str, raw_size: int | None = None) -> list[str]:
    size = len(text.encode("utf-8"))
    if not size or size > MAX_PATCH_BYTES or (raw_size is not None and raw_size > MAX_PATCH_BYTES):
        raise ValueError("Patch is empty or exceeds 2 MB.")
    if any(x in text for x in ("GIT binary patch","Binary files ","new file mode 120000","old mode 120000")):
        raise ValueError("Binary and symlink patches are prohibited.")
    if any(p.search(text) for p in SECRET_PATTERNS): raise ValueError("Secret-like content detected.")
    return extract_paths(text)

def validate_feature_source(source: str):
    tree = ast.parse(source)
    for index, node in enumerate(tree.body):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) and index == 0:
            continue
        if isinstance(node, ast.ImportFrom):
            if node.level or node.module != "flask" or any(a.name not in {"Blueprint", "render_template"} or a.asname for a in node.names):
                raise ValueError("Feature module may import only Flask Blueprint and render_template.")
            continue
        if isinstance(node, ast.Assign):
            if (len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name) or node.targets[0].id != "features"
                or not isinstance(node.value, ast.Call) or not isinstance(node.value.func, ast.Name) or node.value.func.id != "Blueprint"
                or len(node.value.args) != 2 or not isinstance(node.value.args[0], ast.Constant) or node.value.args[0].value != "features"
                or not isinstance(node.value.args[1], ast.Name) or node.value.args[1].id != "__name__" or node.value.keywords):
                raise ValueError("Only features = Blueprint('features', __name__) may be defined.")
            continue
        if isinstance(node, ast.FunctionDef):
            if node.args.args or node.args.posonlyargs or node.args.kwonlyargs or node.args.defaults or node.args.kw_defaults or node.args.vararg or node.args.kwarg:
                raise ValueError("Public feature views cannot accept request-controlled function arguments.")
            if len(node.decorator_list) != 1 or len(node.body) != 1 or not isinstance(node.body[0], ast.Return):
                raise ValueError("Feature views must be one-decorator, one-return read-only handlers.")
            decorator = node.decorator_list[0]
            if (not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute)
                or not isinstance(decorator.func.value, ast.Name) or decorator.func.value.id != "features"
                or decorator.func.attr != "route" or len(decorator.args) != 1
                or not isinstance(decorator.args[0], ast.Constant) or not isinstance(decorator.args[0].value, str)):
                raise ValueError("Feature views must use a literal public Blueprint route.")
            route_path = decorator.args[0].value
            if not route_path.startswith("/features/") or "<" in route_path or ">" in route_path:
                raise ValueError("Autonomous feature routes must use fixed /features/... paths.")
            for keyword in decorator.keywords:
                if keyword.arg != "methods" or not isinstance(keyword.value, (ast.List, ast.Tuple)) or len(keyword.value.elts) != 1 or not isinstance(keyword.value.elts[0], ast.Constant) or keyword.value.elts[0].value != "GET":
                    raise ValueError("Autonomous feature routes must be GET-only.")
            call = node.body[0].value
            if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != "render_template"
                or len(call.args) != 1 or call.keywords or not isinstance(call.args[0], ast.Constant)
                or not isinstance(call.args[0].value, str) or not call.args[0].value.startswith("features/")):
                raise ValueError("Feature views may only render one literal path under features/.")
            continue
        raise ValueError("Unsupported statement in autonomous feature module.")
    if not any(isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "features" for t in n.targets) for n in tree.body):
        raise ValueError("Feature blueprint is missing.")
    if not any(isinstance(n, ast.FunctionDef) for n in tree.body):
        raise ValueError("At least one public read-only feature route is required.")


def validate_feature_module():
    validate_feature_source(Path("app/features/landing.py").read_text(encoding="utf-8"))

def validate_worktree(paths: list[str]):
    if ("app/__init__.py" in paths) != ("app/features/landing.py" in paths):
        raise ValueError("The isolated feature module and its exact app registration must be proposed together.")
    if "app/features/landing.py" in paths: validate_feature_module()
    for name in paths:
        if name.startswith("app/templates/features/"):
            content = Path(name).read_text(encoding="utf-8").lower()
            if any(token in content for token in ("<form", "<iframe", "<object", "<embed", "<script", "javascript:", "current_user", "session", "config.", "request.", "g.")):
                raise ValueError("Feature templates cannot contain forms, embedded active content or sensitive request/session context.")
    if "app/features/landing.py" in paths:
        if "app/__init__.py" not in paths:
            raise ValueError("The isolated feature module and its app registration must be proposed together.")
        diff=subprocess.check_output(["git","diff","--unified=0","--","app/__init__.py"],text=True)
        added=[x[1:] for x in diff.splitlines() if x.startswith("+") and not x.startswith("+++")]
        removed=[x for x in diff.splitlines() if x.startswith("-") and not x.startswith("---")]
        if removed or sorted(added)!=sorted(["from .features.landing import features","    app.register_blueprint(features)"]):
            raise ValueError("app/__init__.py may only add the approved public-feature import and registration.")
    elif "app/__init__.py" in paths:
        diff=subprocess.check_output(["git","diff","--unified=0","--","app/__init__.py"],text=True)
        added=[x[1:] for x in diff.splitlines() if x.startswith("+") and not x.startswith("+++")]
        removed=[x for x in diff.splitlines() if x.startswith("-") and not x.startswith("---")]
        approved={
            "            'user': {'supabase_uid': 'VARCHAR(36)'},",
            "                    table_name = '\\"user\\"' if table == 'user' else table",
            "                    db.session.execute(text(f'ALTER TABLE {table_name} ADD COLUMN {name} {definition}'))",
            "            'booking': {",
            "                'ticket_email_status': \"VARCHAR(20) NOT NULL DEFAULT 'pending'\",",
            "                'ticket_email_sent_at': 'DATETIME',",
            "                'ticket_email_error': \"VARCHAR(300) DEFAULT ''\",",
            "            },",
            "        if 'user' in inspector.get_table_names():",
            "            db.session.execute(text('CREATE UNIQUE INDEX IF NOT EXISTS ix_user_supabase_uid ON \\"user\\" (supabase_uid)'))",
        }
        if removed or any(line not in approved for line in added):
            raise ValueError("app/__init__.py contains changes outside the approved additive schema upgrade.")

def changed_paths_from_status(output: str) -> list[str]:
    """Return all changed paths, including untracked and intent-to-add files."""
    paths=[]
    for line in output.splitlines():
        if len(line)<4 or line[2] != " ":
            raise ValueError("Unexpected Git status while checking applied patch.")
        state=line[:2]
        if state not in (" M"," A","??"):
            raise ValueError("Unexpected staged, renamed or conflicted file while checking applied patch.")
        name=line[3:]
        if not name or name.startswith('"') or " -> " in name:
            raise ValueError("Ambiguous path in Git status while checking applied patch.")
        paths.append(name)
    return sorted(paths)


def validate_and_apply(patch_file: str) -> list[str]:
    path=Path(patch_file)
    raw=path.read_bytes()
    try: text=raw.decode("utf-8")
    except UnicodeDecodeError as exc: raise ValueError("Patch must be UTF-8.") from exc
    changes=extract_file_changes(text)
    validate_patch_text(text,len(raw))
    subprocess.run(["git","apply","--check",str(path)],check=True)
    subprocess.run(["git","apply",str(path)],check=True)
    added=[p for p,s in changes.items() if s=="added"]
    if added: subprocess.run(["git","add","--intent-to-add","--",*added],check=True)
    subprocess.run(["git","diff","--check"],check=True)
    count=0
    for row in subprocess.check_output(["git","diff","--numstat"],text=True).splitlines():
        a,d,*_=row.split("\t")
        if not a.isdigit() or not d.isdigit(): raise ValueError("Binary changes are prohibited.")
        count+=int(a)+int(d)
    if count>MAX_CHANGED_LINES: raise ValueError(f"Patch exceeds {MAX_CHANGED_LINES} changed lines.")
    status=subprocess.check_output(["git","status","--porcelain=v1","--untracked-files=all"],text=True)
    if changed_paths_from_status(status)!=sorted(changes):
        raise ValueError("Patch headers do not match applied changes.")
    validate_worktree(sorted(changes))
    return sorted(changes)

if __name__=="__main__":
    import sys
    if len(sys.argv)!=2: raise SystemExit("Usage: python -m scripts.patch_policy PATCH_FILE")
    for item in validate_and_apply(sys.argv[1]): print("- "+item)
