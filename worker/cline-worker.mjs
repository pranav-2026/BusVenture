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
 * Resolve a path to its realpath, handling symlinks.
 * For paths that do not exist yet (e.g. a new file to be created), walk
 * up to the nearest existing ancestor, resolve it, then re-append the
 * remaining segments. This ensures a not-yet-created path under a
 * symlinked directory is still detected as escaping the workspace.
 */
function resolveRealPath(absPath) {
  let current = path.resolve(absPath);
  const suffix = [];
  for (;;) {
    try {
      const real = fs.realpathSync(current);
      return suffix.length ? path.join(real, ...suffix.reverse()) : real;
    } catch {
      const parent = path.dirname(current);
      if (parent === current) {
        return path.resolve(absPath);
      }
      suffix.push(path.basename(current));
      current = parent;
    }
  }
}

export function resolveSafeWorkspacePath(relPath) {
  if (path.isAbsolute(relPath)) {
    throw new Error("Absolute path rejected: " + relPath)
  }
  const wsRoot = getWorkspaceRoot()
  const resolved = path.resolve(wsRoot, relPath)

  // Check for symlink escapes by resolving real paths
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
  const wsRoot = getWorkspaceRoot()
  const protectedRelPaths = [".git", ".env", ".github"]
  const normalizedAbsPath = path.resolve(absPath)

  // Resolve real paths to detect symlink escapes
  const realWsRoot = resolveRealPath(wsRoot);
  const realAbsPath = resolveRealPath(normalizedAbsPath);

  // Check if path is outside workspace (protected by definition, including symlink escapes)
  if (!realAbsPath.startsWith(realWsRoot + path.sep) && realAbsPath !== realWsRoot) {
    return true
  }

  // Check if path is under a protected directory (using real paths)
  for (const relPath of protectedRelPaths) {
    const protectedAbsPath = path.resolve(realWsRoot, relPath)
    if (realAbsPath === protectedAbsPath ||
        realAbsPath.startsWith(protectedAbsPath + path.sep)) {
      return true
    }
  }

  return false
}

export function isAuthorizedCorrectionPath(absPath, prChangedFiles) {
  if (isProtectedPath(absPath)) return false
  const wsRoot = getWorkspaceRoot()
  const normalizedAbsPath = path.resolve(absPath)
  const realWsRoot = resolveRealPath(wsRoot);
  const realAbsPath = resolveRealPath(normalizedAbsPath);
  if (!realAbsPath.startsWith(realWsRoot + path.sep) && realAbsPath !== realWsRoot) return false
  // Only files explicitly in the PR changed files set are authorized.
  // No directory-based exceptions - this prevents bypassing the policy.
  // Check both normalized and real paths in the set for robustness
  return prChangedFiles.has(normalizedAbsPath) || prChangedFiles.has(realAbsPath)
}