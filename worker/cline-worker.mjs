import path from "node:path";

export function resolveSafeWorkspacePath(relPath) {
  if (path.isAbsolute(relPath)) {
    throw new Error("Absolute path rejected: " + relPath)
  }
  const resolved = path.resolve(process.cwd(), relPath)
  const wsRoot = path.resolve(process.cwd())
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
  const wsRoot = path.resolve(process.cwd())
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
  const wsRoot = path.resolve(process.cwd())
  const normalizedAbsPath = path.resolve(absPath)
  if (!normalizedAbsPath.startsWith(wsRoot + path.sep) && normalizedAbsPath !== wsRoot) return false
  return prChangedFiles.has(normalizedAbsPath) || normalizedAbsPath.startsWith(path.resolve(wsRoot, "worker") + path.sep)
}