import test from "node:test";
import assert from "node:assert/strict";
import path from "node:path";

// Import the worker functions under test
import {
  getWorkspaceRoot,
  resolveSafeWorkspacePath,
  hasPathTraversal,
  isProtectedPath,
  isAuthorizedCorrectionPath
} from "../cline-worker.mjs";

const ROOT = process.cwd();
const WORKER_DIR = path.resolve(ROOT, "worker");

test("getWorkspaceRoot: returns process.cwd() by default", () => {
  const root = getWorkspaceRoot();
  assert.equal(root, path.resolve(process.cwd()));
});

test("getWorkspaceRoot: uses WORKSPACE_ROOT env var when set", () => {
  const originalEnv = process.env.WORKSPACE_ROOT;
  process.env.WORKSPACE_ROOT = ROOT;
  try {
    const root = getWorkspaceRoot();
    assert.equal(root, path.resolve(ROOT));
  } finally {
    if (originalEnv === undefined) {
      delete process.env.WORKSPACE_ROOT;
    } else {
      process.env.WORKSPACE_ROOT = originalEnv;
    }
  }
});

test("getWorkspaceRoot: throws for non-existent directory", () => {
  const originalEnv = process.env.WORKSPACE_ROOT;
  process.env.WORKSPACE_ROOT = "/nonexistent/path/that/does/not/exist";
  try {
    assert.throws(() => getWorkspaceRoot(), /does not exist/);
  } finally {
    if (originalEnv === undefined) {
      delete process.env.WORKSPACE_ROOT;
    } else {
      process.env.WORKSPACE_ROOT = originalEnv;
    }
  }
});

test("getWorkspaceRoot: throws for file (not directory)", () => {
  const originalEnv = process.env.WORKSPACE_ROOT;
  // Use a known file path
  const filePath = path.resolve(ROOT, "package.json");
  process.env.WORKSPACE_ROOT = filePath;
  try {
    assert.throws(() => getWorkspaceRoot(), /is not a directory/);
  } finally {
    if (originalEnv === undefined) {
      delete process.env.WORKSPACE_ROOT;
    } else {
      process.env.WORKSPACE_ROOT = originalEnv;
    }
  }
});

test("resolveSafeWorkspacePath: accepts relative paths within workspace", () => {
  const result = resolveSafeWorkspacePath("scripts/test.txt");
  assert.equal(result, path.resolve(ROOT, "scripts/test.txt"));
});

test("resolveSafeWorkspacePath: rejects absolute paths", () => {
  assert.throws(
    () => resolveSafeWorkspacePath("/absolute/path"),
    /Absolute path rejected/
  );
});

test("resolveSafeWorkspacePath: rejects path traversal attempts", () => {
  assert.throws(
    () => resolveSafeWorkspacePath("../escape"),
    /Path escape detected/
  );
  assert.throws(
    () => resolveSafeWorkspacePath("scripts/../../etc/passwd"),
    /Path escape detected/
  );
});

test("resolveSafeWorkspacePath: rejects paths outside workspace root", () => {
  assert.throws(
    () => resolveSafeWorkspacePath("/etc/passwd"),
    /Absolute path rejected/
  );
});

test("hasPathTraversal: detects directory traversal patterns", () => {
  assert.equal(hasPathTraversal("../escape"), true);
  assert.equal(hasPathTraversal("path/../../etc"), true);
  assert.equal(hasPathTraversal(".."), true);
});

test("hasPathTraversal: detects home directory references", () => {
  assert.equal(hasPathTraversal("~/home"), true);
  assert.equal(hasPathTraversal("~"), true);
  // Note: "path/~/user" does NOT start with ~, so not detected by /^~/ regex
});

test("hasPathTraversal: detects pipe and ampersand prefixes", () => {
  assert.equal(hasPathTraversal("|command"), true);
  assert.equal(hasPathTraversal("&command"), true);
});

test("hasPathTraversal: allows safe relative paths", () => {
  assert.equal(hasPathTraversal("scripts/test.txt"), false);
  assert.equal(hasPathTraversal("app/features/landing.py"), false);
  assert.equal(hasPathTraversal("docs/README.md"), false);
  assert.equal(hasPathTraversal("tests/test_ai_features_foo.py"), false);
});

test("isProtectedPath: protects .git, .env, .github directories in workspace", () => {
  assert.equal(isProtectedPath(path.resolve(ROOT, ".git")), true);
  assert.equal(isProtectedPath(path.resolve(ROOT, ".env")), true);
  assert.equal(isProtectedPath(path.resolve(ROOT, ".github")), true);
});

test("isProtectedPath: protects subdirectories of protected paths", () => {
  assert.equal(isProtectedPath(path.resolve(ROOT, ".git", "config")), true);
  assert.equal(isProtectedPath(path.resolve(ROOT, ".github", "workflows", "ci.yml")), true);
  assert.equal(isProtectedPath(path.resolve(ROOT, ".env.production")), true); // .env.* variants are protected files
});

test("isProtectedPath: protects paths outside workspace", () => {
  assert.equal(isProtectedPath("/tmp/file.txt"), true);
  assert.equal(isProtectedPath("/etc/passwd"), true);
  assert.equal(isProtectedPath("/home/user/.ssh/id_rsa"), true);
});

test("isProtectedPath: allows regular workspace files", () => {
  assert.equal(isProtectedPath(path.resolve(ROOT, "scripts", "test.txt")), false);
  assert.equal(isProtectedPath(path.resolve(ROOT, "app", "models.py")), false);
  assert.equal(isProtectedPath(path.resolve(ROOT, "worker", "cline-worker.mjs")), false);
});

test("isAuthorizedCorrectionPath: denies protected paths", () => {
  const changedFiles = new Set([path.resolve(ROOT, "scripts", "test.txt")]);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, ".git", "config"), changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, ".env"), changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, ".github", "workflows", "ci.yml"), changedFiles), false);
});

test("isAuthorizedCorrectionPath: denies paths outside workspace", () => {
  const changedFiles = new Set([path.resolve(ROOT, "scripts", "test.txt")]);
  assert.equal(isAuthorizedCorrectionPath("/etc/passwd", changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath("/tmp/evil", changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath("/home/user/.ssh/id_rsa", changedFiles), false);
});

test("isAuthorizedCorrectionPath: allows files in PR changed files set", () => {
  const testFile1 = path.resolve(ROOT, "scripts", "test.txt");
  const testFile2 = path.resolve(ROOT, "app", "templates", "features", "foo.html");
  const changedFiles = new Set([testFile1, testFile2]);
  assert.equal(isAuthorizedCorrectionPath(testFile1, changedFiles), true);
  assert.equal(isAuthorizedCorrectionPath(testFile2, changedFiles), true);
});

test("isAuthorizedCorrectionPath: allows regular workspace files in changed set", () => {
  const changedFiles = new Set([
    path.resolve(ROOT, "scripts", "test.txt"),
    path.resolve(ROOT, "templates", "features", "foo.html")
  ]);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, "scripts", "test.txt"), changedFiles), true);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, "templates", "features", "foo.html"), changedFiles), true);
});

test("isAuthorizedCorrectionPath: worker directory files require explicit authorization", () => {
  const changedFiles = new Set([]);
  // Worker directory files are NOT automatically authorized - they must be in prChangedFiles
  // This prevents bypassing the changed-file policy via directory exceptions
  assert.equal(isAuthorizedCorrectionPath(path.resolve(WORKER_DIR, "cline-worker.mjs"), changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(WORKER_DIR, "tests", "cline-worker.test.mjs"), changedFiles), false);

  // But they ARE authorized if explicitly in the changed files set
  const changedFilesWithWorker = new Set([
    path.resolve(WORKER_DIR, "cline-worker.mjs"),
    path.resolve(WORKER_DIR, "tests", "cline-worker.test.mjs")
  ]);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(WORKER_DIR, "cline-worker.mjs"), changedFilesWithWorker), true);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(WORKER_DIR, "tests", "cline-worker.test.mjs"), changedFilesWithWorker), true);
});

test("isAuthorizedCorrectionPath: denies other workspace files not in changed set", () => {
  const changedFiles = new Set([path.resolve(ROOT, "scripts", "test.txt")]);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, "app", "models.py"), changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, "app", "routes.py"), changedFiles), false);
  assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, "app", "__init__.py"), changedFiles), false);
});

// ============================================================================
// Symlink Security Tests
// ============================================================================

test("symlink: resolveSafeWorkspacePath rejects symlink escapes", async () => {
  const fs = await import("node:fs");
  const os = await import("node:os");

  const tmpDir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "symlink-test-"));
  const outsideFile = path.join(tmpDir, "outside.txt");
  await fs.promises.writeFile(outsideFile, "secret", "utf8");

  const symlinkPath = path.join(ROOT, "test-escape-link.txt");

  try {
    await fs.promises.symlink(outsideFile, symlinkPath);

    assert.throws(
      () => resolveSafeWorkspacePath("test-escape-link.txt"),
      /symlink escape|outside workspace/
    );
  } catch (error) {
    if (error.code !== "EPERM" && error.code !== "EACCES" && !error.message.includes("symlink escape")) {
      throw error;
    }
  } finally {
    try { await fs.promises.unlink(symlinkPath); } catch {}
    await fs.promises.rm(tmpDir, { recursive: true, force: true });
  }
});

test("symlink: isProtectedPath detects symlink to outside workspace", async () => {
  const fs = await import("node:fs");
  const os = await import("node:os");

  const tmpDir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "symlink-test2-"));
  const outsideFile = path.join(tmpDir, "secret.txt");
  await fs.promises.writeFile(outsideFile, "secret", "utf8");

  const symlinkPath = path.join(ROOT, "test-outside-link.txt");

  try {
    await fs.promises.symlink(outsideFile, symlinkPath);

    assert.equal(isProtectedPath(symlinkPath), true);
  } catch (error) {
    if (error.code !== "EPERM" && error.code !== "EACCES") {
      throw error;
    }
  } finally {
    try { await fs.promises.unlink(symlinkPath); } catch {}
    await fs.promises.rm(tmpDir, { recursive: true, force: true });
  }
});

test("symlink: isAuthorizedCorrectionPath rejects symlink escapes", async () => {
  const fs = await import("node:fs");

  const symlinkPath = path.join(ROOT, "test-auth-link.txt");

  try {
    await fs.promises.symlink("/etc/passwd", symlinkPath);

    const changedFiles = new Set([symlinkPath]);
    assert.equal(isAuthorizedCorrectionPath(symlinkPath, changedFiles), false);
  } catch (error) {
    if (error.code !== "EPERM" && error.code !== "EACCES") {
      throw error;
    }
  } finally {
    try { await fs.promises.unlink(symlinkPath); } catch {}
  }
});

// ============================================================================
// Manifest Validation Tests
// ============================================================================

test("manifest validation: rejects invalid PR numbers", async () => {
  // This would be tested via the intake validation in cline_kilo_intake.mjs
  // We verify the logic here by importing and testing the validation function
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const baseEvent = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };

  const basePR = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };

  const baseCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  // Test with missing issue number
  const eventNoNumber = { ...baseEvent, issue: { ...baseEvent.issue, number: null } };
  const resultNoNumber = validateIntake({ event: eventNoNumber, pullRequest: basePR, headCommit: baseCommit });
  assert.equal(resultNoNumber.accepted, false);
  assert.ok(resultNoNumber.reason.includes("pull request"));

  // Test with non-integer issue number
  const eventNonInt = { ...baseEvent, issue: { ...baseEvent.issue, number: "not-a-number" } };
  const resultNonInt = validateIntake({ event: eventNonInt, pullRequest: basePR, headCommit: baseCommit });
  assert.equal(resultNonInt.accepted, false);
});

test("manifest validation: rejects missing required fields", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const baseEvent = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };

  const basePR = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };

  const baseCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  // Missing action
  const eventNoAction = { ...baseEvent };
  delete eventNoAction.action;
  assert.equal(validateIntake({ event: eventNoAction, pullRequest: basePR, headCommit: baseCommit }).accepted, false);

  // Missing repository
  const eventNoRepo = { ...baseEvent };
  delete eventNoRepo.repository;
  assert.equal(validateIntake({ event: eventNoRepo, pullRequest: basePR, headCommit: baseCommit }).accepted, false);

  // Missing issue
  const eventNoIssue = { ...baseEvent };
  delete eventNoIssue.issue;
  assert.equal(validateIntake({ event: eventNoIssue, pullRequest: basePR, headCommit: baseCommit }).accepted, false);

  // Missing comment
  const eventNoComment = { ...baseEvent };
  delete eventNoComment.comment;
  assert.equal(validateIntake({ event: eventNoComment, pullRequest: basePR, headCommit: baseCommit }).accepted, false);

  // Missing pull request
  const prMissing = { ...basePR };
  delete prMissing.state;
  assert.equal(validateIntake({ event: baseEvent, pullRequest: prMissing, headCommit: baseCommit }).accepted, false);

  // Missing head commit
  const commitMissing = { ...baseCommit };
  delete commitMissing.commit;
  assert.equal(validateIntake({ event: baseEvent, pullRequest: basePR, headCommit: commitMissing }).accepted, false);
});

test("manifest validation: rejects invalid commit SHAs", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const baseEvent = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };

  const basePR = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };

  const baseCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  // Invalid SHA - too short
  const prShortSha = { ...basePR, head: { ...basePR.head, sha: "abc" } };
  assert.equal(validateIntake({ event: baseEvent, pullRequest: prShortSha, headCommit: baseCommit }).accepted, false);

  // Invalid SHA - non-hex characters
  const prBadSha = { ...basePR, head: { ...basePR.head, sha: "g".repeat(40) } };
  assert.equal(validateIntake({ event: baseEvent, pullRequest: prBadSha, headCommit: baseCommit }).accepted, false);

  // Missing SHA
  const prNoSha = { ...basePR, head: { ...basePR.head, sha: undefined } };
  assert.equal(validateIntake({ event: baseEvent, pullRequest: prNoSha, headCommit: baseCommit }).accepted, false);
});

// ============================================================================
// Worker Disabled by Default Tests
// ============================================================================

test("worker: remains disabled by default (no auto-enable)", async () => {
  // The worker should not have any auto-start mechanism
  // This is verified by checking the worker file has no self-executing code
  const workerSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(WORKER_DIR, "cline-worker.mjs"), "utf8")
  );

  // Should not contain any auto-execution patterns
  assert.ok(!workerSource.includes("if (import.meta.url"));
  assert.ok(!workerSource.includes("if (process.argv"));
  assert.ok(!workerSource.includes("main()"));
  assert.ok(!workerSource.includes("runAgent()"));
  assert.ok(!workerSource.includes("setInterval"));
  assert.ok(!workerSource.includes("setTimeout"));
});

// ============================================================================
// AI Cannot Grant Itself Human Approval Tests
// ============================================================================

test("AI cannot grant itself human approval: no approval APIs exposed", async () => {
  const workerSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(WORKER_DIR, "cline-worker.mjs"), "utf8")
  );

  // No approval-related functions should exist
  assert.ok(!workerSource.includes("approve"));
  assert.ok(!workerSource.includes("merge"));
  assert.ok(!workerSource.includes("deploy"));
  assert.ok(!workerSource.includes("auto-merge"));
  assert.ok(!workerSource.includes("GH_TOKEN"));
  assert.ok(!workerSource.includes("GITHUB_TOKEN"));
});

// ============================================================================
// Missing OPENROUTER_API_KEY Tests
// ============================================================================

test("safe behavior when OPENROUTER_API_KEY is missing", async () => {
  // The coding agent should fail closed when API key is missing
  const codingAgentSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(ROOT, "scripts/coding_agent.py"), "utf8")
  );

  // Should check for API key and fail if missing
  assert.ok(codingAgentSource.includes("OPENROUTER_API_KEY"));
  assert.ok(codingAgentSource.includes("Missing OPENROUTER_API_KEY") ||
            codingAgentSource.includes("not key") ||
            codingAgentSource.includes("raise RuntimeError"));

  // The research agent should gracefully handle missing API key
  const researchAgentSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(ROOT, "scripts/research_agent.py"), "utf8")
  );

  assert.ok(researchAgentSource.includes("OPENROUTER_API_KEY"));
  // Should have fallback behavior
  assert.ok(researchAgentSource.includes("fallback") ||
            researchAgentSource.includes("No AI") ||
            researchAgentSource.includes("optional"));
});

// ============================================================================
// AI Response Handling Without Paid API Tests
// ============================================================================

test("AI response handling uses only free OpenRouter models", async () => {
  const codingAgentSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(ROOT, "scripts/coding_agent.py"), "utf8")
  );

  // Should only use free models
  assert.ok(codingAgentSource.includes("openrouter/free"));
  assert.ok(!codingAgentSource.includes("paid") ||
            codingAgentSource.includes("free") ||
            codingAgentSource.includes("no paid"));

  // MODEL_ORDER should only contain free models
  assert.ok(codingAgentSource.includes('MODEL_ORDER = ["openrouter/free"]') ||
            codingAgentSource.includes("MODEL_ORDER = ['openrouter/free']"));
});

test("research agent uses only free OpenRouter models", async () => {
  const researchAgentSource = await import("node:fs").then(fs =>
    fs.promises.readFile(path.resolve(ROOT, "scripts/research_agent.py"), "utf8")
  );

  assert.ok(researchAgentSource.includes("openrouter/free"));
  assert.ok(researchAgentSource.includes("OPENROUTER_MODEL"));
});

// ============================================================================
// Cline SDK v0.2.2 API Usage Tests
// ============================================================================

test("Cline SDK API: ClineCore.create() exists and is callable", async () => {
  const { ClineCore } = await import("@cline/sdk");
  assert.ok(typeof ClineCore.create === "function");
});

test("Cline SDK API: ClineCore.start() exists", async () => {
  const { ClineCore } = await import("@cline/sdk");
  assert.ok(typeof ClineCore.prototype.start === "function");
});

test("Cline SDK API: ClineCore.send() exists on instance", async () => {
  const { ClineCore } = await import("@cline/sdk");
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.send === "function");
  await cline.dispose();
});

test("Cline SDK API: ClineCore.stop() exists on instance", async () => {
  const { ClineCore } = await import("@cline/sdk");
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.stop === "function");
  await cline.dispose();
});

test("Cline SDK API: ClineCore.dispose() exists on instance", async () => {
  const { ClineCore } = await import("@cline/sdk");
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.dispose === "function");
  await cline.dispose();
});

test("Cline SDK API: ClineCore.subscribe() exists", async () => {
  const { ClineCore } = await import("@cline/sdk");
  assert.ok(typeof ClineCore.prototype.subscribe === "function");
});

test("Cline SDK API: ClineCore.getAccumulatedUsage() exists on instance", async () => {
  const { ClineCore } = await import("@cline/sdk");
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.getAccumulatedUsage === "function");
  await cline.dispose();
});

test("Cline SDK API: ClineCore.abort() exists on instance", async () => {
  const { ClineCore } = await import("@cline/sdk");
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.abort === "function");
  await cline.dispose();
});

test("Cline SDK API: no Agent.run() method exists (incorrect assumption)", async () => {
  const { ClineCore } = await import("@cline/sdk");
  // The SDK does not expose Agent.run() - it uses ClineCore.create() -> start() -> send()
  assert.ok(!ClineCore.prototype.run);
  // Verify the actual pattern is ClineCore.create() -> start() -> send()
  assert.ok(typeof ClineCore.create === "function");
  assert.ok(typeof ClineCore.prototype.start === "function");
  // send is on instance, not prototype
  const cline = await ClineCore.create({ clientName: "test" });
  assert.ok(typeof cline.send === "function");
  await cline.dispose();
});

test("Cline SDK API: types are exported correctly", async () => {
  const sdk = await import("@cline/sdk");
  // Should export ClineCore class
  assert.ok(sdk.ClineCore);
  // TypeScript types are compile-time only, not runtime values
  // Verify the class exists and has expected structure
  assert.ok(typeof sdk.ClineCore === "function");
  assert.ok(typeof sdk.ClineCore.create === "function");
});

// ============================================================================
// Integration: Full Intake Flow Tests
// ============================================================================

test("intake: accepts valid Kilo review on eligible PR", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const now = "2026-12-08T16:10:07Z";
  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: now,
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, true);
  assert.equal(result.manifest.head_sha, pullRequest.head.sha);
  assert.equal(result.manifest.comment_id, 1234);
  assert.equal(result.manifest.repository, "pranav-2026/BusVenture");
});

test("intake: rejects human author", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "owner", id: 1 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects wrong bot ID", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 999999 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects missing Kilo marker", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "looks good",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects edited events", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "edited",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects ordinary issues (not PRs)", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42 },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects fork PRs", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "someone/fork" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects draft PRs", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: true, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects closed PRs", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "closed", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects wrong base branch", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "develop" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects stale Kilo summaries", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:09:00Z", // Comment BEFORE head commit = stale
      body: "<!-- kilo-review -->\nNo issues found.",
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:11:00Z" } } }; // Head commit AFTER comment = stale

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

test("intake: rejects oversized review summaries", async () => {
  const { validateIntake } = await import("../../scripts/cline_kilo_intake.mjs");

  const event = {
    action: "created",
    repository: { full_name: "pranav-2026/BusVenture" },
    issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
    comment: {
      id: 1234,
      created_at: "2026-12-08T16:10:07Z",
      body: "<!-- kilo-review -->" + "x".repeat(30001),
      user: { login: "kilo-code-bot[bot]", id: 240665456 }
    }
  };
  const pullRequest = {
    state: "open", draft: false, base: { ref: "main" },
    head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
    user: { login: "pranav-2026" }
  };
  const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, false);
});

// ============================================================================
// Patch Policy Tests - INCOMPLETE
// ============================================================================
// NOTE: These tests are placeholders. The actual patch validation is implemented
// in Python (scripts/patch_policy.py) and should be tested via the Python test
// suite (tests/test_patch_policy.py), not via these JavaScript tests.
// These JS tests are marked as skipped until a proper Python-to-JS bridge is implemented.

test.skip("patch policy: rejects deletions [INCOMPLETE - requires Python CLI]", async () => {
  // This test is incomplete. Real validation happens in scripts/patch_policy.py
  // and is tested by tests/test_patch_policy.py
});

test.skip("patch policy: rejects renames [INCOMPLETE - requires Python CLI]", async () => {
  // This test is incomplete. Real validation happens in scripts/patch_policy.py
});

test.skip("patch policy: enforces file count limits [INCOMPLETE - requires Python CLI]", async () => {
  // This test is incomplete. Real validation happens in scripts/patch_policy.py
});

test.skip("patch policy: enforces changed lines limits [INCOMPLETE - requires Python CLI]", async () => {
  // This test is incomplete. Real validation happens in scripts/patch_policy.py
});

test.skip("patch policy: rejects secret patterns [INCOMPLETE - requires Python CLI]", async () => {
  // This would be tested via the Python CLI
});

// ============================================================================
// Final Security Pass: Protected Paths at Every Depth + Fail-Closed Symlinks
// ============================================================================

test("isProtectedPath: .env variants protected at every depth, case-insensitive", () => {
  const protectedPaths = [
    ".env", ".env.local", ".env.production", ".ENV", ".Env.Dev", ".env.dev.local",
    "sub/.env", "sub/deep/.env.local", "a/b/c/.ENV.production", "app/.env.test",
  ];
  for (const rel of protectedPaths) {
    assert.equal(isProtectedPath(path.resolve(ROOT, rel)), true, `${rel} must be protected`);
    // Even if listed in the PR changed set, protected paths are never authorized
    const changed = new Set([path.resolve(ROOT, rel)]);
    assert.equal(isAuthorizedCorrectionPath(path.resolve(ROOT, rel), changed), false,
      `${rel} must never be an authorized correction path`);
  }
});

test("isProtectedPath: nested .git/.github protected at every depth, case-insensitive", () => {
  const protectedPaths = [
    "sub/.git/config", "sub/.github/workflows/ci.yml",
    "sub/deep/.GIT/config", "deep/.GitHub/dependabot.yml", ".git/hooks/pre-commit",
  ];
  for (const rel of protectedPaths) {
    assert.equal(isProtectedPath(path.resolve(ROOT, rel)), true, `${rel} must be protected`);
  }
});

test("isProtectedPath: similar-but-safe names are not protected", () => {
  const safePaths = [
    ".envrc", "my.env.local", "env.local/file.txt", "app/environment.py", "git/notes.txt",
  ];
  for (const rel of safePaths) {
    assert.equal(isProtectedPath(path.resolve(ROOT, rel)), false, `${rel} must not be protected`);
  }
});

test("symlink: file symlink into protected .git directory is protected", async () => {
  const fs = await import("node:fs");
  const gitConfig = path.join(ROOT, ".git", "config");
  if (!fs.existsSync(gitConfig)) return; // .git unavailable in this checkout
  const linkPath = path.join(ROOT, "test-protected-link.txt");
  try {
    await fs.promises.symlink(gitConfig, linkPath);
    assert.equal(isProtectedPath(linkPath), true);
    const changed = new Set([linkPath]);
    assert.equal(isAuthorizedCorrectionPath(linkPath, changed), false);
  } finally {
    try { await fs.promises.unlink(linkPath); } catch {}
  }
});

test("symlink: not-yet-created path under symlinked dir escaping workspace is rejected", async () => {
  const fs = await import("node:fs");
  const os = await import("node:os");
  const outsideDir = await fs.promises.mkdtemp(path.join(os.tmpdir(), "ancestor-link-"));
  const linkPath = path.join(ROOT, "test-ancestor-link");
  try {
    await fs.promises.symlink(outsideDir, linkPath, "dir");
    // new/nested.txt does not exist anywhere - ancestor resolution must
    // still resolve the symlinked directory and reject the escape.
    assert.throws(
      () => resolveSafeWorkspacePath("test-ancestor-link/new/nested.txt"),
      /symlink escape|outside workspace/
    );
    assert.equal(isProtectedPath(path.join(linkPath, "new.txt")), true);
  } catch (error) {
    if (error.code !== "EPERM" && error.code !== "EACCES" && !/symlink escape|outside workspace/.test(error.message)) {
      throw error;
    }
  } finally {
    try { await fs.promises.unlink(linkPath); } catch {}
    await fs.promises.rm(outsideDir, { recursive: true, force: true });
  }
});

test("symlink: loop (ELOOP) fails closed instead of falling back to lexical path", async () => {
  const fs = await import("node:fs");
  const aPath = path.join(ROOT, "test-loop-a");
  const bPath = path.join(ROOT, "test-loop-b");
  try {
    await fs.promises.symlink(bPath, aPath);
    await fs.promises.symlink(aPath, bPath);
    // Unresolvable path must be treated as protected, and the safe-path
    // resolver must throw rather than return the lexical path.
    assert.equal(isProtectedPath(aPath), true);
    assert.throws(() => resolveSafeWorkspacePath("test-loop-a"));
    assert.equal(isAuthorizedCorrectionPath(aPath, new Set([aPath])), false);
  } catch (error) {
    if (error.code !== "EPERM" && error.code !== "EACCES" && error.code !== "ELOOP" && !/ELOOP|too many levels/i.test(error.message || "")) {
      // AssertionErrors from the checks above must surface
      if (error instanceof assert.AssertionError) throw error;
      throw error;
    }
    if (error instanceof assert.AssertionError) throw error;
  } finally {
    try { await fs.promises.unlink(aPath); } catch {}
    try { await fs.promises.unlink(bPath); } catch {}
  }
});