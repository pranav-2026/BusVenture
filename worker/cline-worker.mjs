import path from "node:path";

function resolveSafeWorkspacePath(relPath) {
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

function hasPathTraversal(raw) {
  const patterns = [/\.\./, /^~/, /^\|/, /^&/]
  return patterns.some((re) => re.test(raw))
}

function isProtectedPath(absPath) {
  const protectedRoots = [
    "/workspace/app",
    "/workspace/.git",
    "/workspace/.env",
    "/workspace/.github",
  ]
  return protectedRoots.some((root) => absPath.startsWith(root + path.sep) || absPath === root)
}

function isAuthorizedCorrectionPath(absPath, prChangedFiles) {
  if (isProtectedPath(absPath)) return false
  const wsRoot = path.resolve(process.cwd())
  if (!absPath.startsWith(wsRoot + path.sep) && absPath !== wsRoot) return false
  return prChangedFiles.has(absPath) || absPath.startsWith(path.resolve(process.cwd(), "worker") + path.sep)
}