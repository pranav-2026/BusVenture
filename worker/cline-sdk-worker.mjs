import path from "node:path";
import fs from "node:fs";
import os from "node:os";
import { ClineCore } from "@cline/sdk";
import { getWorkspaceRoot, isProtectedPath, isAuthorizedCorrectionPath } from "./cline-worker.mjs";

/**
 * BusVenture Cline SDK Worker - Stage B Implementation (Security Hardened)
 *
 * SECURITY ARCHITECTURE:
 * - Worker is DISABLED by default (must be explicitly enabled via CLINE_WORKER_ENABLED)
 * - Uses OpenRouter free models only (`openrouter/free`)
 * - Technical enforcement via toolPolicies (NOT prompt-only restrictions)
 * - Dangerous tools disabled: run_commands, editor, fetch_web_content, spawn_agent, tasks, teams
 * - Only read-only tools allowed: read_files, search_codebase
 * - Changes are returned as patches for human review (NOT applied to live tree)
 * - No autonomous approval, merging, or deployment
 * - All file paths validated against PR allowlist and protected paths
 *
 * SDK LIMITATION NOTICE:
 * The Cline SDK's editor tool cannot be restricted to specific file paths via
 * policy alone (toolPolicies are per-tool, not per-path). Our architecture
 * mitigates this by:
 * 1. Disabling the editor tool entirely (toolPolicies), so the SDK cannot
 *    write files at all - enforced by the SDK, not by prompt wording
 * 2. Running in an isolated copy containing only authorized files, so even
 *    read tools can only see the allowlisted files
 * 3. Returning the model's proposed changes (response text, plus any
 *    isolated-workspace diff as defence in depth) as a reviewable patch
 * 4. Never applying changes to the live working tree automatically - a
 *    separate human-controlled step applies any approved patch
 *
 * This ensures enforceable boundaries rather than prompt-based hopes.
 *
 * Verified against @cline/sdk 0.2.2 / @cline/core 0.2.2 type definitions:
 * - toolPolicies are accepted on ClineCore.create() options and as a
 *   top-level StartSessionInput field; dangerous tools default to enabled,
 *   so they must be explicitly disabled.
 * - Session completion is a CoreSessionEvent of type "ended" whose payload
 *   carries sessionId. There is no top-level "session_ended"/"error" event.
 * - The initial prompt is StartSessionInput.prompt (there is no
 *   "initialMessage" field; passing one would be silently ignored).
 * - cline.stop(sessionId) terminates a session; cline.abort(sessionId) only
 *   aborts an in-flight tool call and leaves the session running, so the
 *   timeout path uses stop().
 */

const WORKER_ENABLED = process.env.CLINE_WORKER_ENABLED === "true";
const OPENROUTER_MODEL = "openrouter/free"; // Free model only - no paid fallback

/**
 * Tool policies that enforce security restrictions at the SDK level.
 * These are TECHNICAL controls, not prompt instructions.
 *
 * Disabled tools:
 * - run_commands: No shell access from the agent
 * - editor: No direct file writes (changes via patch review)
 * - fetch_web_content: No web access except the model provider API
 * - spawn_agent: No sub-agents
 * - tasks: No scheduled tasks
 * - teams: No team collaboration
 * - ux_verifier: No UX verification sub-agents
 * - skills: No skill execution
 *
 * Enabled tools (read-only):
 * - read_files: Read file contents for analysis
 * - search_codebase: Search for patterns (read-only)
 * - ask_question: Ask clarifying questions (no file access)
 */
export const SECURITY_TOOL_POLICIES = {
  // DANGEROUS - DISABLED
  run_commands: { enabled: false },
  editor: { enabled: false },
  fetch_web_content: { enabled: false },
  spawn_agent: { enabled: false },
  tasks: { enabled: false },
  teams: { enabled: false },
  ux_verifier: { enabled: false },
  skills: { enabled: false },

  // SAFE - READ ONLY
  read_files: { enabled: true, autoApprove: true },
  search_codebase: { enabled: true, autoApprove: true },
  ask_question: { enabled: true, autoApprove: false },
};

/**
 * Validate that the worker is properly configured and enabled.
 * Throws an error if worker is disabled or misconfigured.
 */
export function validateWorkerConfiguration() {
  if (!WORKER_ENABLED) {
    throw new Error(
      "Cline worker is disabled by default. Set CLINE_WORKER_ENABLED=true to enable. " +
      "This is a security requirement - the worker must be explicitly enabled by a human."
    );
  }

  const apiKey = process.env.OPENROUTER_API_KEY;
  if (!apiKey) {
    throw new Error(
      "OPENROUTER_API_KEY is required but not set. " +
      "The worker fails closed when the API key is missing."
    );
  }

  // Validate workspace root
  const wsRoot = getWorkspaceRoot();
  if (!fs.existsSync(wsRoot) || !fs.statSync(wsRoot).isDirectory()) {
    throw new Error(`Invalid workspace root: ${wsRoot}`);
  }

  return { wsRoot, apiKey };
}

/**
 * Validate a correction request against security policies.
 * This MUST be called before creating any Cline session.
 *
 * @param {Object} correction - The correction request
 * @param {Set<string>} prChangedFiles - Files changed in the PR
 * @returns {Object} Validation result with authorized files
 */
export function validateCorrectionRequest(correction, prChangedFiles) {
  const errors = [];
  const authorizedFiles = [];
  const unauthorizedFiles = [];

  if (!correction || typeof correction !== "object") {
    errors.push("Correction request must be an object");
    return { valid: false, errors, authorizedFiles, unauthorizedFiles };
  }

  if (!correction.files || !Array.isArray(correction.files)) {
    errors.push("Correction must include a files array");
    return { valid: false, errors, authorizedFiles, unauthorizedFiles };
  }

  if (correction.files.length === 0) {
    errors.push("Correction must include at least one file");
    return { valid: false, errors, authorizedFiles, unauthorizedFiles };
  }

  // Validate each file
  for (const file of correction.files) {
    if (!file.path || typeof file.path !== "string") {
      errors.push(`File entry missing path: ${JSON.stringify(file)}`);
      continue;
    }

    if (!file.content || typeof file.content !== "string") {
      errors.push(`File ${file.path} missing content`);
      continue;
    }

    if (path.isAbsolute(file.path)) {
      unauthorizedFiles.push({
        path: file.path,
        reason: "Absolute paths are rejected; use a workspace-relative path",
      });
      continue;
    }

    const absPath = path.resolve(getWorkspaceRoot(), file.path);

    // Check if path is protected (including symlink escapes).
    // Protected paths are rejected EVEN IF in prChangedFiles.
    if (isProtectedPath(absPath)) {
      unauthorizedFiles.push({
        path: file.path,
        reason: "Path is in protected location (.git, .env, .github, outside workspace, or symlink escape)",
      });
      continue;
    }

    // Check if path is authorized (must be in PR changed files)
    if (!isAuthorizedCorrectionPath(absPath, prChangedFiles)) {
      unauthorizedFiles.push({
        path: file.path,
        reason: "Path is not in PR changed files set",
      });
      continue;
    }

    authorizedFiles.push({
      path: file.path,
      absPath,
      content: file.content,
    });
  }

  if (unauthorizedFiles.length > 0) {
    errors.push(
      `Correction includes unauthorized files: ${unauthorizedFiles.map(f => f.path).join(", ")}`
    );
  }

  return {
    valid: errors.length === 0 && unauthorizedFiles.length === 0,
    errors,
    authorizedFiles,
    unauthorizedFiles,
  };
}

/**
 * Create an isolated workspace copy for safe corrections.
 * The worker operates on this isolated copy, never the live tree.
 * Changes are extracted as a patch for human review.
 *
 * @param {string} sourceRoot - Original workspace root
 * @param {string[]} authorizedFiles - Relative paths of authorized files
 * @returns {Promise<{isolatedRoot: string, cleanup: Function, tmpDir: string}>}
 */
async function createIsolatedWorkspace(sourceRoot, authorizedFiles) {
  const fsPromises = fs.promises;
  const tmpDir = await fsPromises.mkdtemp(path.join(os.tmpdir(), "cline-worker-"));
  const isolatedRoot = path.join(tmpDir, "workspace");

  await fsPromises.mkdir(isolatedRoot, { recursive: true });

  // Copy only authorized files to isolated workspace
  for (const relPath of authorizedFiles) {
    const sourcePath = path.resolve(sourceRoot, relPath);
    const destPath = path.resolve(isolatedRoot, relPath);

    // Defence in depth: the destination must stay inside the isolated
    // root even if a caller bypasses validateCorrectionRequest.
    if (destPath !== isolatedRoot && !destPath.startsWith(isolatedRoot + path.sep)) {
      throw new Error(`Isolated workspace escape rejected: ${relPath}`);
    }

    // Ensure parent directory exists
    await fsPromises.mkdir(path.dirname(destPath), { recursive: true });

    // Copy file (symlink escapes in the source were rejected during
    // validation, before this copy happens)
    try {
      await fsPromises.copyFile(sourcePath, destPath);
    } catch (error) {
      if (error.code === "ENOENT") {
        // File doesn't exist yet (new file) - create empty placeholder
        await fsPromises.writeFile(destPath, "", "utf8");
      } else {
        throw error;
      }
    }
  }

  const cleanup = async () => {
    await fsPromises.rm(tmpDir, { recursive: true, force: true });
  };

  return { isolatedRoot, cleanup, tmpDir };
}

/**
 * Build a single-hunk unified diff between two texts in pure JavaScript.
 * Uses a line-based LCS table. For very large inputs the diff body is
 * omitted (header only) rather than spending unbounded memory/time;
 * a human reviewer can inspect the isolated file directly in that case.
 */
function unifiedDiff(relPath, originalText, isolatedText) {
  const aLines = originalText === "" ? [] : originalText.split("\n");
  const bLines = isolatedText === "" ? [] : isolatedText.split("\n");
  const header = `--- a/${relPath}\n+++ b/${relPath}\n`;

  // LCS table cost grows with aLines * bLines; cap it.
  if (aLines.length * bLines.length > 4000000) {
    return `${header}@@ changed: ${aLines.length} -> ${bLines.length} lines (diff omitted for large file) @@\n`;
  }

  const rows = aLines.length + 1;
  const cols = bLines.length + 1;
  const dp = Array.from({ length: rows }, () => new Uint32Array(cols));
  for (let i = aLines.length - 1; i >= 0; i--) {
    for (let j = bLines.length - 1; j >= 0; j--) {
      dp[i][j] = aLines[i] === bLines[j]
        ? dp[i + 1][j + 1] + 1
        : Math.max(dp[i + 1][j], dp[i][j + 1]);
    }
  }

  const body = [];
  let i = 0;
  let j = 0;
  while (i < aLines.length && j < bLines.length) {
    if (aLines[i] === bLines[j]) {
      body.push(` ${aLines[i]}`);
      i++; j++;
    } else if (dp[i + 1][j] >= dp[i][j + 1]) {
      body.push(`-${aLines[i]}`);
      i++;
    } else {
      body.push(`+${bLines[j]}`);
      j++;
    }
  }
  while (i < aLines.length) { body.push(`-${aLines[i]}`); i++; }
  while (j < bLines.length) { body.push(`+${bLines[j]}`); j++; }

  return `${header}@@ -1,${aLines.length} +1,${bLines.length} @@\n${body.join("\n")}\n`;
}

/**
 * Generate a patch from the isolated workspace changes.
 * Compares isolated files against originals to produce a unified diff.
 * Pure JavaScript - no shell commands are used.
 * With the editor tool disabled this normally returns "" (the SDK made
 * no file writes); the model's proposed changes are returned separately
 * as response text for human review.
 */
export async function generatePatch(sourceRoot, isolatedRoot, authorizedFiles) {
  const fsPromises = fs.promises;
  const patches = [];

  for (const relPath of authorizedFiles) {
    const originalPath = path.resolve(sourceRoot, relPath);
    const isolatedPath = path.resolve(isolatedRoot, relPath);

    let originalText = "";
    let isolatedText = "";
    try {
      originalText = await fsPromises.readFile(originalPath, "utf8");
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    try {
      isolatedText = await fsPromises.readFile(isolatedPath, "utf8");
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
      continue;
    }

    if (originalText !== isolatedText) {
      patches.push(unifiedDiff(relPath, originalText, isolatedText));
    }
  }

  return patches.join("\n");
}

/**
 * Build a safe prompt for Cline correction WITH file contents.
 * File contents are included so the AI has context without needing
 * unrestricted filesystem access.
 */
export function buildCorrectionPrompt(correction, authorizedFiles) {
  const fileSections = authorizedFiles.map(f => {
    return `=== ${f.path} ===\n${f.content}\n=== END ${f.path} ===`;
  }).join("\n\n");

  return `You are a code correction assistant for BusVenture PR #${correction.prNumber}.

SECURITY CONSTRAINTS (ENFORCED BY SDK):
- Dangerous tools are DISABLED at the SDK level (run_commands, editor, fetch_web_content)
- You may ONLY read files and propose changes in your response text
- You must NEVER approve, merge, deploy, or push changes
- You must NEVER access .git, .env, .github, or files outside the workspace
- A human will review your proposed changes before any action

TASK:
${correction.description}

FILES TO CORRECT (with current contents):
${fileSections}

INSTRUCTIONS:
1. Review each file carefully
2. Propose corrections by describing the exact changes needed
3. Format proposals as unified diffs or clear before/after examples
4. Do NOT attempt to write files directly (editor is disabled)
5. Focus ONLY on the files listed above

Return your proposed unified diff as response text. A human will review
it and apply it in a separate step; nothing will be applied automatically.`;
}

/**
 * Process a correction request using the Cline SDK with security enforcement.
 *
 * SECURITY FLOW:
 * 1. Validate worker configuration (fails if disabled)
 * 2. Validate correction request BEFORE creating session
 * 3. Create isolated workspace copy (never modify live tree)
 * 4. Subscribe to events BEFORE starting session (fixes race condition)
 * 5. Start session with toolPolicies disabling dangerous tools
 * 6. Wait for completion with timeout/cancellation handling
 * 7. Generate patch from isolated workspace
 * 8. Cleanup isolated workspace
 * 9. Return patch for human review (NEVER auto-apply)
 *
 * @param {Object} correction - Correction request with files and description
 * @param {Set<string>} prChangedFiles - Files changed in the PR
 * @param {Object} [options] - Optional test/embedding hooks
 * @param {Function} [options.clineFactory] - Creates the SDK client
 *   (defaults to ClineCore.create); injected by tests with a mocked SDK
 * @param {number} [options.timeoutMs] - Session timeout (default 30 min)
 * @returns {Promise<Object>} Result with patch and status
 */
export async function processCorrection(correction, prChangedFiles, options = {}) {
  // STEP 1: Validate configuration (fails fast if disabled)
  const { wsRoot, apiKey } = validateWorkerConfiguration();

  // STEP 2: Validate correction BEFORE creating any session.
  // This prevents wasted resources and ensures security checks happen first.
  const validation = validateCorrectionRequest(correction, prChangedFiles);
  if (!validation.valid) {
    return {
      status: "rejected",
      reason: "Correction failed security validation",
      errors: validation.errors,
      unauthorizedFiles: validation.unauthorizedFiles,
    };
  }

  // STEP 3: Create isolated workspace
  const authorizedRelPaths = validation.authorizedFiles.map(f => f.path);
  const { isolatedRoot, cleanup } = await createIsolatedWorkspace(wsRoot, authorizedRelPaths);
  const timeoutMs = options.timeoutMs ?? 30 * 60 * 1000;

  let cline;
  let unsubscribe = null;
  let timeoutHandle = null;

  const settleFailure = (status, sessionId, error, modelResponse) => ({
    status,
    sessionId,
    error,
    modelResponse,
    patch: "",
    requiresHumanReview: true,
    message: status === "timeout"
      ? "Session timed out and was stopped. No changes were applied; any partial model output is returned for human review only."
      : "Session failed. No changes were applied to the live tree.",
  });

  try {
    // STEP 4: Create Cline instance with toolPolicies enforced at the
    // instance level as well as per-session (STEP 7).
    const createCline = options.clineFactory ??
      (async (factoryOptions) => ClineCore.create(factoryOptions));
    cline = await createCline({
      clientName: "busventure-cline-worker",
      backendMode: "local",
      toolPolicies: SECURITY_TOOL_POLICIES,
    });

    // STEP 5: Build prompt WITH file contents (fixes missing context issue)
    const prompt = buildCorrectionPrompt(correction, validation.authorizedFiles);

    // STEP 6: Subscribe to events BEFORE starting session (fixes race
    // condition). The sessionId is not known until start() returns, so
    // events arriving before then are accepted (this instance runs exactly
    // one session) and acted on immediately - an "ended" event fired
    // during start() is therefore never lost. Once the id is known,
    // events for any other session are ignored.
    let sessionId = null;
    let settled = false;
    let modelResponse = "";
    let resolveCompletion;
    let rejectCompletion;

    const completionPromise = new Promise((resolve, reject) => {
      resolveCompletion = resolve;
      rejectCompletion = reject;
    });

    unsubscribe = cline.subscribe((event) => {
      const eventSessionId = event.payload?.sessionId;
      if (sessionId && eventSessionId && eventSessionId !== sessionId) return;

      if (event.type === "chunk" && event.payload?.stream === "agent") {
        modelResponse += event.payload.chunk ?? "";
      } else if (event.type === "ended" && !settled) {
        settled = true;
        resolveCompletion({ status: "completed" });
      } else if (event.type === "hook" && event.payload?.hookEventName === "agent_error" && !settled) {
        settled = true;
        rejectCompletion(new Error("Session error: agent_error"));
      }
    });

    // STEP 7: Start session with ENFORCED tool policies. The prompt is
    // StartSessionInput.prompt; toolPolicies is a top-level field.
    const session = await cline.start({
      config: {
        providerId: "openrouter",
        modelId: OPENROUTER_MODEL,
        apiKey: apiKey,
        workspaceRoot: isolatedRoot,
        cwd: isolatedRoot,
        enableSpawnAgent: false,
        enableAgentTeams: false,
        systemPrompt: `You are a code correction assistant for BusVenture. SECURITY: You must NEVER use shell commands, Git, network access, or modify files outside the workspace. Tool restrictions are enforced at the SDK level.`,
      },
      prompt,
      toolPolicies: SECURITY_TOOL_POLICIES,
    });

    sessionId = session.sessionId;

    // STEP 8: Wait for completion with timeout. On timeout the session
    // is stopped (stop terminates; abort would only cancel one tool call).
    const timeoutPromise = new Promise((_, reject) => {
      timeoutHandle = setTimeout(async () => {
        if (settled) return;
        settled = true;
        try {
          if (sessionId) await cline.stop(sessionId);
        } catch {
          // Session may already have ended; the timeout result stands.
        }
        const error = new Error(`Session timed out after ${timeoutMs} ms`);
        error.code = "SESSION_TIMEOUT";
        reject(error);
      }, timeoutMs);
      timeoutHandle.unref?.();
    });

    try {
      await Promise.race([completionPromise, timeoutPromise]);
    } catch (error) {
      if (error.code === "SESSION_TIMEOUT") {
        return settleFailure("timeout", sessionId, error.message, modelResponse);
      }
      return settleFailure("failed", sessionId, error.message, modelResponse);
    }

    // STEP 9: Generate patch from isolated workspace. With the editor
    // tool disabled this is normally empty; the model's proposed diff
    // is returned as modelResponse for human review.
    const patch = await generatePatch(wsRoot, isolatedRoot, authorizedRelPaths);

    return {
      status: "completed",
      sessionId,
      patch,
      modelResponse,
      requiresHumanReview: true,
      message: "Correction completed in isolated workspace. Review the proposed patch before applying. Changes were NOT applied to the live tree.",
    };
  } catch (error) {
    // Session creation/start failures land here.
    return settleFailure("failed", null, error?.message ?? String(error), "");
  } finally {
    // STEP 10: Cleanup - always clear the timer, unsubscribe, dispose the
    // SDK client, and remove the isolated workspace.
    if (timeoutHandle) clearTimeout(timeoutHandle);
    if (unsubscribe) {
      try { unsubscribe(); } catch { /* already unsubscribed */ }
    }
    if (cline) {
      try { await cline.dispose(); } catch { /* best-effort disposal */ }
    }
    await cleanup().catch(() => {});
  }
}

/**
 * Check if the worker is enabled.
 * Exported for testing and status checks.
 */
export function isWorkerEnabled() {
  return WORKER_ENABLED;
}

/**
 * Get worker configuration status (without secrets).
 */
export function getWorkerStatus() {
  return {
    enabled: WORKER_ENABLED,
    model: OPENROUTER_MODEL,
    hasApiKey: !!process.env.OPENROUTER_API_KEY,
    toolPolicies: SECURITY_TOOL_POLICIES,
    workspaceRoot: (() => {
      try {
        return getWorkspaceRoot();
      } catch {
        return null;
      }
    })(),
  };
}
