import path from "node:path";
import fs from "node:fs";
import { ClineCore } from "@cline/sdk";
import { getWorkspaceRoot, isProtectedPath, isAuthorizedCorrectionPath } from "./cline-worker.mjs";

/**
 * BusVenture Cline SDK Worker - Stage B Implementation
 * 
 * This worker provides automated code correction for pull requests using the Cline SDK.
 * 
 * SECURITY REQUIREMENTS:
 * - Worker is DISABLED by default (must be explicitly enabled)
 * - Uses OpenRouter free models only (`openrouter/free`)
 * - No autonomous approval, merging, or deployment
 * - No shell, Git, or unrestricted network access
 * - Human approval required for every merge and production change
 * - All file operations go through path security validation
 */

const WORKER_ENABLED = process.env.CLINE_WORKER_ENABLED === "true";
const OPENROUTER_MODEL = "openrouter/free"; // Free model only - no paid fallback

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
 * Create a ClineCore instance configured for BusVenture.
 * Uses OpenRouter free model only.
 */
export async function createClineWorker() {
  const { wsRoot, apiKey } = validateWorkerConfiguration();

  const cline = await ClineCore.create({
    clientName: "busventure-cline-worker",
    backendMode: "local",
  });

  return {
    cline,
    wsRoot,
    apiKey,
    model: OPENROUTER_MODEL,
  };
}

/**
 * Validate a correction request against security policies.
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

    const absPath = path.resolve(getWorkspaceRoot(), file.path);

    // Check if path is protected
    if (isProtectedPath(absPath)) {
      unauthorizedFiles.push({
        path: file.path,
        reason: "Path is in protected location (.git, .env, .github, or outside workspace)",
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
 * Process a correction request using the Cline SDK.
 * 
 * This function:
 * 1. Validates the worker is enabled and configured
 * 2. Validates the correction against security policies
 * 3. Creates a Cline session with OpenRouter free model
 * 4. Sends the correction prompt to Cline
 * 5. Waits for completion and returns the result
 * 
 * IMPORTANT: This does NOT approve, merge, or deploy anything.
 * It only prepares a patch for human review.
 * 
 * @param {Object} correction - Correction request with files and description
 * @param {Set<string>} prChangedFiles - Files changed in the PR
 * @returns {Promise<Object>} Result with status and any generated patch
 */
export async function processCorrection(correction, prChangedFiles) {
  // Validate configuration first (fails if worker disabled)
  const { cline, wsRoot, apiKey } = await createClineWorker();

  try {
    // Validate correction request
    const validation = validateCorrectionRequest(correction, prChangedFiles);
    if (!validation.valid) {
      return {
        status: "rejected",
        reason: "Correction failed security validation",
        errors: validation.errors,
        unauthorizedFiles: validation.unauthorizedFiles,
      };
    }

    // Build prompt for Cline
    const prompt = buildCorrectionPrompt(correction, validation.authorizedFiles);

    // Start Cline session with OpenRouter free model
    const session = await cline.start({
      config: {
        providerId: "openrouter",
        modelId: OPENROUTER_MODEL,
        apiKey: apiKey,
      },
      initialMessage: prompt,
    });

    // Wait for session completion
    const result = await waitForSessionCompletion(cline, session.sessionId);

    return {
      status: result.status,
      sessionId: session.sessionId,
      message: result.message,
      // Note: The patch must be reviewed by a human before any action
      requiresHumanReview: true,
    };
  } finally {
    // Always dispose of the Cline instance
    await cline.dispose();
  }
}

/**
 * Build a safe prompt for Cline correction.
 * The prompt emphasizes security constraints and forbids autonomous actions.
 */
function buildCorrectionPrompt(correction, authorizedFiles) {
  const fileList = authorizedFiles.map(f => `- ${f.path}`).join("\n");
  
  return `You are a code correction assistant for BusVenture PR #${correction.prNumber}.

SECURITY CONSTRAINTS (MANDATORY):
- You may ONLY modify the files listed below
- You must NEVER approve, merge, deploy, or push changes
- You must NEVER access .git, .env, .github, or files outside the workspace
- You must NEVER run shell commands or Git operations
- A human will review your corrections before any action is taken

FILES YOU MAY MODIFY:
${fileList}

CORRECTION REQUEST:
${correction.description}

INSTRUCTIONS:
1. Review each file carefully
2. Make ONLY the corrections described above
3. Do not modify any other files
4. Do not add new files
5. Ensure your changes are minimal and focused

After making corrections, provide a summary of changes made.
Remember: A human must approve and merge any changes you propose.`;
}

/**
 * Wait for a Cline session to complete.
 * Returns when the session ends or reaches a terminal state.
 */
function waitForSessionCompletion(cline, sessionId) {
  return new Promise((resolve, reject) => {
    let timeout;
    let completed = false;

    const unsubscribe = cline.subscribe((event) => {
      if (event.sessionId !== sessionId) return;

      if (event.type === "session_ended" || event.type === "error") {
        if (!completed) {
          completed = true;
          clearTimeout(timeout);
          unsubscribe();
          
          if (event.type === "error") {
            reject(new Error(`Session error: ${event.payload?.message || "Unknown error"}`));
          } else {
            resolve({
              status: "completed",
              message: "Correction session completed. Changes require human review.",
            });
          }
        }
      }
    });

    // Timeout after 30 minutes
    timeout = setTimeout(() => {
      if (!completed) {
        completed = true;
        unsubscribe();
        cline.abort(sessionId).catch(() => {});
        reject(new Error("Session timed out after 30 minutes"));
      }
    }, 30 * 60 * 1000);
  });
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
    workspaceRoot: (() => {
      try {
        return getWorkspaceRoot();
      } catch {
        return null;
      }
    })(),
  };
}
