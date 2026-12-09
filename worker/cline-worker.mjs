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

export function resolveSafeWorkspacePath(relPath) {
  if (path.isAbsolute(relPath)) {
    throw new Error("Absolute path rejected: " + relPath)
  }
  const wsRoot = getWorkspaceRoot()
  const resolved = path.resolve(wsRoot, relPath)
  if (!resolved.startsWith(wsRoot + path.sep) && resolved !== wsRoot) {
    throw new Error("Path escape detected: " + relPath + " resolves outside workspace")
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
  
  // Check if path is the workspace root itself or under a protected directory
  for (const relPath of protectedRelPaths) {
    const protectedAbsPath = path.resolve(wsRoot, relPath)
    if (normalizedAbsPath === protectedAbsPath || 
        normalizedAbsPath.startsWith(protectedAbsPath + path.sep)) {
      return true
    }
  }
  
  // Check if path is outside workspace (protected by definition)
  if (!normalizedAbsPath.startsWith(wsRoot + path.sep) && normalizedAbsPath !== wsRoot) {
    return true
  }
  
  return false
}

export function isAuthorizedCorrectionPath(absPath, prChangedFiles) {
  if (isProtectedPath(absPath)) return false
  const wsRoot = getWorkspaceRoot()
  const normalizedAbsPath = path.resolve(absPath)
  if (!normalizedAbsPath.startsWith(wsRoot + path.sep) && normalizedAbsPath !== wsRoot) return false
  // Only files explicitly in the PR changed files set are authorized.
  // No directory-based exceptions - this prevents bypassing the policy.
  return prChangedFiles.has(normalizedAbsPath)
}