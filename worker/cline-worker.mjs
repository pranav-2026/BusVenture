import path from "node:path";
import fs from "node:fs";

/**
 * Get the configured workspace root with explicit validation.
 * Uses WORKSPACE_ROOT environment variable if set, otherwise falls back to process.cwd().
 * Validates that the workspace root exists and is a directory.
 */
export function getWorkspaceRoot() {
  const envRoot = process.env.WORKSPACE_ROOT;
  const root = envRoot ? path.resolve(envRoot) : path.resolve(process.cwd());

  // Validate workspace root exists and is a directory
  try {
    const stat = fs.statSync(root);
    if (!stat.isDirectory()) {
      throw new Error(`Workspace root is not a directory: ${root}`);
    }
  } catch (error) {
    if (error.code === "ENOENT") {
      throw new Error(`Workspace root does not exist: ${root}`);
    }
    throw error;
  }

  return root;
}

/**
 * Resolve a path to its realpath, handling symlinks. FAILS CLOSED:
 * only ENOENT/ENOTDIR (path or an ancestor does not exist yet) trigger
 * the ancestor walk; any other filesystem error (EACCES, EPERM, ELOOP,
 * ...) is rethrown rather than silently falling back to a lexical path.
 * For not-yet-existing paths, walk up to the nearest existing ancestor,
 * resolve it, then re-append the remaining segments. This ensures a
 * not-yet-created path under a symlinked directory is still detected
 * as escaping the workspace.
 */
export function resolveRealPath(absPath) {
  let current = path.resolve(absPath);
  const suffix = [];
  for (;;) {
    try {
      const real = fs.realpathSync(current);
      return suffix.length ? path.join(real, ...suffix.reverse()) : real;
    } catch (error) {
      if (error.code !== "ENOENT" && error.code !== "ENOTDIR") {
        throw error;
      }
      const parent = path.dirname(current);
      if (parent === current) {
        // No existing ancestor at all - fail closed, never fall back
        // to the lexical path.
        throw error;
      }
      suffix.push(path.basename(current));
      current = parent;
    }
  }
}

/**
 * Is a single path segment a protected name? Protected at ANY depth:
 * - ".env" and ".env.*" (any suffix, e.g. .env.local, .env.production)
 * - ".git" and ".github" directories
 * Comparison is case-insensitive so .ENV, .Env.Local, .GIT all match.
 * Note ".envrc" and "my.env.local" are intentionally NOT protected:
 * they do not start with ".env." and are not exactly ".env".
 */
export function isProtectedSegment(segment) {
  const lower = String(segment).toLowerCase();
  return lower === ".env" || lower.startsWith(".env.") ||
    lower === ".git" || lower === ".github";
}

function hasProtectedSegment(relPath) {
  if (!relPath || relPath.startsWith("..")) return false;
  return relPath.split(path.sep).some(isProtectedSegment);
}

/**
 * Normalize a PR changed-files collection to a Set of absolute paths.
 * Accepts a Set or array whose entries are GitHub-style workspace-relative
 * paths ("app/routes.py", "./app/routes.py") or absolute paths (legacy
 * callers/tests). Throws TypeError on any other shape so callers can
 * fail closed.
 */
export function normalizePrChangedFiles(prChangedFiles, wsRoot = getWorkspaceRoot()) {
  if (!(prChangedFiles instanceof Set) && !Array.isArray(prChangedFiles)) {
    throw new TypeError("prChangedFiles must be a Set or array of path strings");
  }
  const normalized = new Set();
  for (const entry of prChangedFiles) {
    if (typeof entry !== "string" || entry.length === 0 || entry.includes("\0")) {
      throw new TypeError("prChangedFiles entries must be non-empty path strings");
    }
    normalized.add(path.isAbsolute(entry) ? path.resolve(entry) : path.resolve(wsRoot, entry));
  }
  return normalized;
}

export function resolveSafeWorkspacePath(relPath) {
  if (typeof relPath !== "string" || relPath.length === 0 || relPath.includes("\0")) {
    throw new Error("Path must be a non-empty relative string")
  }
  if (path.isAbsolute(relPath)) {
    throw new Error("Absolute path rejected: " + relPath)
  }
  const wsRoot = getWorkspaceRoot()
  const resolved = path.resolve(wsRoot, relPath)

  // Check for symlink escapes by resolving real paths. resolveRealPath
  // fails closed (throws) on any non-ENOENT filesystem error.
  const realWsRoot = resolveRealPath(wsRoot);
  const realResolved = resolveRealPath(resolved);

  if (!realResolved.startsWith(realWsRoot + path.sep) && realResolved !== realWsRoot) {
    throw new Error("Path escape detected: " + relPath + " resolves outside workspace (symlink escape)")
  }
  return resolved
}

export function hasPathTraversal(raw) {
  const patterns = [/\.\./, /^~/, /^\|/, /^&/]
  return patterns.some((re) => re.test(raw))
}

export function isProtectedPath(absPath) {
  // Fail closed on malformed input and on any realpath resolution error
  // (EACCES/ELOOP/...): a path we cannot resolve is treated as protected.
  if (typeof absPath !== "string" || absPath.length === 0 || absPath.includes("\0")) {
    return true
  }
  try {
    const wsRoot = getWorkspaceRoot()
    const normalizedAbsPath = path.resolve(absPath)

    // Lexical segments (relative to the workspace) are checked as well
    // as real segments: a symlink *named* ".env.local" is protected by
    // its own name even if its target is an ordinary file.
    const lexicalRel = path.relative(path.resolve(wsRoot), normalizedAbsPath)
    if (hasProtectedSegment(lexicalRel)) {
      return true
    }

    // Resolve real paths to detect symlink escapes
    const realWsRoot = resolveRealPath(wsRoot);
    const realAbsPath = resolveRealPath(normalizedAbsPath);

    // Check if path is outside workspace (protected by definition, including symlink escapes)
    if (!realAbsPath.startsWith(realWsRoot + path.sep) && realAbsPath !== realWsRoot) {
      return true
    }

    // Any protected segment (.env, .env.*, .git, .github - case
    // insensitive) at ANY depth of the real relative path.
    const realRel = path.relative(realWsRoot, realAbsPath)
    if (hasProtectedSegment(realRel)) {
      return true
    }

    return false
  } catch {
    return true
  }
}

export function isAuthorizedCorrectionPath(absPath, prChangedFiles) {
  // Fail closed on malformed input, invalid changed-files collections,
  // protected paths, and any realpath resolution error.
  try {
    if (typeof absPath !== "string" || absPath.length === 0) return false
    if (isProtectedPath(absPath)) return false
    const wsRoot = getWorkspaceRoot()
    // Accept GitHub-style relative entries and legacy absolute entries;
    // normalizePrChangedFiles throws on invalid shapes -> caught -> false.
    const normalizedSet = normalizePrChangedFiles(prChangedFiles, wsRoot)
    const normalizedAbsPath = path.resolve(absPath)
    const realWsRoot = resolveRealPath(wsRoot);
    const realAbsPath = resolveRealPath(normalizedAbsPath);
    if (!realAbsPath.startsWith(realWsRoot + path.sep) && realAbsPath !== realWsRoot) return false
    // Only files explicitly in the PR changed files set are authorized.
    // No directory-based exceptions - this prevents bypassing the policy.
    // Check normalized, real, and real-normalized forms for robustness
    // (e.g. workspace root reached through a symlinked temp dir).
    const realSetCandidates = new Set([...normalizedSet].map(p => {
      try { return resolveRealPath(p) } catch { return p }
    }))
    return normalizedSet.has(normalizedAbsPath) || normalizedSet.has(realAbsPath) ||
      realSetCandidates.has(realAbsPath)
  } catch {
    return false
  }
}