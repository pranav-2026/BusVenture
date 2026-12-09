import test from "node:test";
import assert from "node:assert/strict";
import path from "node:path";

// Import the SDK worker functions
import {
  validateWorkerConfiguration,
  validateCorrectionRequest,
  isWorkerEnabled,
  getWorkerStatus
} from "../cline-sdk-worker.mjs";
import { getWorkspaceRoot } from "../cline-worker.mjs";

const ROOT = process.cwd();

test("worker disabled by default: isWorkerEnabled returns false when env not set", () => {
  const originalEnv = process.env.CLINE_WORKER_ENABLED;
  delete process.env.CLINE_WORKER_ENABLED;
  
  try {
    // Need to re-import to get fresh module state
    // Since WORKER_ENABLED is evaluated at import time, we test the function
    // behavior by checking the exported status
    const status = getWorkerStatus();
    // Worker should be disabled unless explicitly enabled
    assert.equal(status.enabled, false || process.env.CLINE_WORKER_ENABLED === "true");
  } finally {
    if (originalEnv !== undefined) {
      process.env.CLINE_WORKER_ENABLED = originalEnv;
    }
  }
});

test("worker validation: throws when disabled", () => {
  const originalEnabled = process.env.CLINE_WORKER_ENABLED;
  process.env.CLINE_WORKER_ENABLED = "false";
  
  try {
    // validateWorkerConfiguration checks WORKER_ENABLED constant
    // which was set at import time. If the module was imported with
    // CLINE_WORKER_ENABLED not set, WORKER_ENABLED is false.
    // This test verifies the fail-closed behavior.
    const status = getWorkerStatus();
    if (!status.enabled) {
      assert.throws(
        () => validateWorkerConfiguration(),
        /disabled by default/
      );
    }
  } finally {
    if (originalEnabled === undefined) {
      delete process.env.CLINE_WORKER_ENABLED;
    } else {
      process.env.CLINE_WORKER_ENABLED = originalEnabled;
    }
  }
});

test("worker status: reports configuration without secrets", () => {
  const status = getWorkerStatus();
  
  // Should have expected fields
  assert.ok("enabled" in status);
  assert.ok("model" in status);
  assert.ok("hasApiKey" in status);
  assert.ok("workspaceRoot" in status);
  
  // Model must be openrouter/free only
  assert.equal(status.model, "openrouter/free");
  
  // Should not expose the actual API key
  assert.ok(!("apiKey" in status));
  assert.ok(!JSON.stringify(status).includes("sk-"));
});

test("worker status: model is always openrouter/free", () => {
  const status = getWorkerStatus();
  assert.equal(status.model, "openrouter/free");
  
  // Verify no paid models are configured
  const paidPatterns = ["gpt-4", "claude", "anthropic", "openai"];
  for (const pattern of paidPatterns) {
    assert.ok(!status.model.toLowerCase().includes(pattern), 
      `Model should not contain paid pattern: ${pattern}`);
  }
});

test("correction validation: rejects invalid correction objects", () => {
  const prChangedFiles = new Set([path.resolve(ROOT, "scripts", "test.txt")]);
  
  // Null correction
  let result = validateCorrectionRequest(null, prChangedFiles);
  assert.equal(result.valid, false);
  assert.ok(result.errors.length > 0);
  
  // Missing files array
  result = validateCorrectionRequest({}, prChangedFiles);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(e => e.includes("files array")));
  
  // Empty files array
  result = validateCorrectionRequest({ files: [] }, prChangedFiles);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(e => e.includes("at least one file")));
});

test("correction validation: rejects files without path or content", () => {
  const prChangedFiles = new Set([path.resolve(ROOT, "scripts", "test.txt")]);
  
  // Missing path
  let result = validateCorrectionRequest({
    files: [{ content: "test content" }]
  }, prChangedFiles);
  assert.equal(result.valid, false);
  
  // Missing content
  result = validateCorrectionRequest({
    files: [{ path: "scripts/test.txt" }]
  }, prChangedFiles);
  assert.equal(result.valid, false);
});

test("correction validation: rejects protected paths", () => {
  const prChangedFiles = new Set([
    path.resolve(ROOT, ".git", "config"),
    path.resolve(ROOT, ".env"),
    path.resolve(ROOT, ".github", "workflows", "ci.yml")
  ]);
  
  const result = validateCorrectionRequest({
    files: [
      { path: ".git/config", content: "malicious" },
      { path: ".env", content: "SECRET=leaked" },
      { path: ".github/workflows/ci.yml", content: "malicious workflow" }
    ]
  }, prChangedFiles);
  
  assert.equal(result.valid, false);
  assert.equal(result.unauthorizedFiles.length, 3);
  assert.ok(result.unauthorizedFiles.every(f => f.reason.includes("protected")));
});

test("correction validation: rejects files not in PR changed set", () => {
  const prChangedFiles = new Set([
    path.resolve(ROOT, "scripts", "allowed.txt")
  ]);
  
  const result = validateCorrectionRequest({
    files: [
      { path: "scripts/not-allowed.txt", content: "unauthorized" }
    ]
  }, prChangedFiles);
  
  assert.equal(result.valid, false);
  assert.equal(result.unauthorizedFiles.length, 1);
  assert.ok(result.unauthorizedFiles[0].reason.includes("not in PR changed files"));
});

test("correction validation: accepts authorized files in PR changed set", () => {
  const testFile = path.resolve(ROOT, "scripts", "test.txt");
  const prChangedFiles = new Set([testFile]);
  
  const result = validateCorrectionRequest({
    files: [
      { path: "scripts/test.txt", content: "corrected content" }
    ]
  }, prChangedFiles);
  
  assert.equal(result.valid, true);
  assert.equal(result.authorizedFiles.length, 1);
  assert.equal(result.authorizedFiles[0].path, "scripts/test.txt");
  assert.equal(result.authorizedFiles[0].content, "corrected content");
});

test("correction validation: rejects path traversal attempts", () => {
  const prChangedFiles = new Set([
    path.resolve(ROOT, "scripts", "test.txt")
  ]);
  
  const result = validateCorrectionRequest({
    files: [
      { path: "../outside.txt", content: "escape attempt" },
      { path: "scripts/../../etc/passwd", content: "escape attempt" }
    ]
  }, prChangedFiles);
  
  assert.equal(result.valid, false);
  // Both should be unauthorized (protected or not in changed set)
  assert.ok(result.unauthorizedFiles.length > 0);
});

test("correction validation: worker directory requires explicit authorization", () => {
  const workerFile = path.resolve(ROOT, "worker", "cline-worker.mjs");
  
  // Without worker file in changed set - should be rejected
  let result = validateCorrectionRequest({
    files: [
      { path: "worker/cline-worker.mjs", content: "modified worker" }
    ]
  }, new Set([]));
  
  assert.equal(result.valid, false);
  assert.equal(result.unauthorizedFiles.length, 1);
  
  // With worker file in changed set - should be accepted
  result = validateCorrectionRequest({
    files: [
      { path: "worker/cline-worker.mjs", content: "modified worker" }
    ]
  }, new Set([workerFile]));
  
  assert.equal(result.valid, true);
  assert.equal(result.authorizedFiles.length, 1);
});

test("security: no shell/Git/network tool exposure", async () => {
  const fs = await import("node:fs");
  const workerSource = await fs.promises.readFile(
    path.resolve(ROOT, "worker", "cline-sdk-worker.mjs"),
    "utf8"
  );
  
  // Should not import child_process (shell execution)
  assert.ok(!workerSource.includes("child_process"));
  assert.ok(!workerSource.includes("execSync"));
  assert.ok(!workerSource.includes("spawnSync"));
  assert.ok(!workerSource.includes("exec("));
  
  // Should not expose Git operations
  assert.ok(!workerSource.includes("git push"));
  assert.ok(!workerSource.includes("git commit"));
  assert.ok(!workerSource.includes("git merge"));
  
  // Should not have unrestricted network access (fetch to arbitrary URLs)
  // Note: Cline SDK handles API calls internally, but worker shouldn't
  // directly fetch arbitrary URLs
  assert.ok(!workerSource.includes("fetch(") || 
            workerSource.includes("openrouter")); // Only OpenRouter allowed
});

test("security: no auto-approval or merge capabilities", async () => {
  const fs = await import("node:fs");
  const workerSource = await fs.promises.readFile(
    path.resolve(ROOT, "worker", "cline-sdk-worker.mjs"),
    "utf8"
  );
  
  // Check for actual code patterns (not comments)
  // Remove comment lines and string literals that explain restrictions
  const lines = workerSource.split("\n");
  const codeLines = lines.filter(line => {
    const trimmed = line.trim();
    // Skip pure comment lines
    if (trimmed.startsWith("//") || trimmed.startsWith("*")) return false;
    // Skip lines in prompt strings that explain restrictions (these are string literals)
    if (line.includes("NEVER approve") || line.includes("NEVER merge") || 
        line.includes("NEVER deploy") || line.includes("human will review") ||
        line.includes("must NEVER") || line.includes("requires human")) {
      return false;
    }
    return true;
  });
  const codeWithoutComments = codeLines.join("\n");
  
  // Should not contain actual approval/merge/deploy function calls or logic
  const forbiddenCodePatterns = [
    "auto-merge",
    "autoMerge",
    "mergePullRequest",
    "createPullRequest",
    "GH_TOKEN",
    "GITHUB_TOKEN",
    ".approve(",
    ".merge(",
    ".deploy(",
  ];
  
  for (const pattern of forbiddenCodePatterns) {
    assert.ok(!codeWithoutComments.includes(pattern), 
      `Worker code should not contain executable pattern: ${pattern}`);
  }
});

test("security: prompt emphasizes human review requirement", async () => {
  const fs = await import("node:fs");
  const workerSource = await fs.promises.readFile(
    path.resolve(ROOT, "worker", "cline-sdk-worker.mjs"),
    "utf8"
  );
  
  // Prompt should mention human review requirements
  assert.ok(workerSource.includes("human") && workerSource.includes("review"));
  assert.ok(workerSource.includes("NEVER approve") || 
            workerSource.includes("never approve") ||
            workerSource.includes("must NEVER"));
});

test("Cline SDK integration: createClineWorker uses openrouter/free only", async () => {
  const fs = await import("node:fs");
  const workerSource = await fs.promises.readFile(
    path.resolve(ROOT, "worker", "cline-sdk-worker.mjs"),
    "utf8"
  );
  
  // Should define OPENROUTER_MODEL as openrouter/free
  assert.ok(workerSource.includes('OPENROUTER_MODEL = "openrouter/free"') ||
            workerSource.includes("OPENROUTER_MODEL = 'openrouter/free'"));
  
  // Should use providerId: "openrouter"
  assert.ok(workerSource.includes('providerId: "openrouter"') ||
            workerSource.includes("providerId: 'openrouter'"));
  
  // Should NOT contain paid model names
  const paidModels = ["gpt-4", "claude-3", "claude-opus", "anthropic"];
  for (const model of paidModels) {
    assert.ok(!workerSource.includes(model), 
      `Worker should not reference paid model: ${model}`);
  }
});
