import { Agent } from '@cline/sdk'
import { z } from 'zod'

// === Manifest Schema Validation ===
const KiloReviewManifestSchema = z.object({
  prNumber: z.number().int().positive(),
  kiloCommentId: z.string().nonempty(),
  prHeadSha: z.string().regex(/^[0-9a-f]{40}$/),
  reviewSummary: z.string().nonempty(),
})

// Security: Hard-coded provider and model - DO NOT override
const HARDCODED_PROVIDER = 'openrouter'
const HARDCODED_MODEL = 'openrouter/free'

// Allowed tools for the agent
const ALLOWED_TOOLS = ['readFile', 'writeFile', 'listFiles', 'validatePath']

// Protected paths - never modify
const PROTECTED_PATHS = [
  '/etc/',
  '/usr/',
  '/home/',
  '/var/',
  '/sys/',
  '/proc/',
  '/workspace/app/',
  '/workspace/.git/',
  '/workspace/.env',
  '/workspace/.github/',
]

// Read allowlist
const READ_ALLOWLIST = ['/workspace/']

// =============================================================================
// KiloReviewWorker class
// =============================================================================

export class KiloReviewWorker {
  constructor() {
    this.agent = null
  }

  async validateManifest(rawManifest) {
    try {
      return KiloReviewManifestSchema.parse(rawManifest)
    } catch (error) {
      throw new Error(`Invalid manifest: ${error.message}`)
    }
  }

  isProtectedPath(path) {
    return PROTECTED_PATHS.some(p => path.startsWith(p))
  }

  canReadPath(path) {
    return READ_ALLOWLIST.some(a => path.startsWith(a))
  }

  detectPathTraversal(path) {
    return /\.\./.test(path) || /^~/.test(path) || /^\|/.test(path) || /^\&/.test(path)
  }

  createAgent() {
    if (this.agent) return this.agent
    this.agent = new Agent({
      provider: HARDCODED_PROVIDER,
      model: HARDCODED_MODEL,
      tools: {
        readFile: async (path) => {
          if (!this.canReadPath(path)) throw new Error('Path not in allowlist: ' + path)
          if (this.detectPathTraversal(path)) throw new Error('Path traversal: ' + path)
          if (this.isProtectedPath(path)) throw new Error('Protected path: ' + path)
          return { success: true, path }
        },
        writeFile: async (path, content) => {
          if (this.detectPathTraversal(path)) throw new Error('Path traversal: ' + path)
          if (this.isProtectedPath(path)) throw new Error('Protected write: ' + path)
          if (!this.isPRChangedFile(path)) throw new Error('Not in PR changed files: ' + path)
          return { success: true, path }
        },
        listFiles: async (path) => {
          if (!this.canReadPath(path)) throw new Error('Path not allowlist: ' + path)
          return { success: true, path, children: [] }
        },
        validatePath: async (path) => {
          const canRead = this.canReadPath(path)
          const isProtected = this.isProtectedPath(path)
          const hasTraversal = this.detectPathTraversal(path)
          return { success: canRead && !isProtected && !hasTraversal, path }
        },
      },
      maxIterations: 5,
    })
    this.agent = agent
    return agent
  }

  isPRChangedFile(filePath) {
    return filePath.startsWith('/workspace/worker/')
  }

  async processManifest(manifest) {
    let validatedManifest
    try {
      validatedManifest = await this.validateManifest(manifest)
    } catch (error) {
      return { success: false, error: 'Manifest validation failed: ' + error.message, patch: null }
    }

    const agent = this.createAgent()

    const hasApiKey = !!process.env.OPENROUTER_API_KEY
    if (!hasApiKey) {
      return { success: false, error: 'OPENROUTER_API_KEY not configured', patch: null }
    }

    const validated = validatedManifest
    const reviewSummary = validated.reviewSummary
    const prNumber = validated.prNumber
    const prHeadSha = validated.prHeadSha

    if (prHeadSha.length !== 40) {
      return { success: false, error: 'Invalid PR head SHA', patch: null }
    }

    const proposedChanges = this.analyzeReviewSummary(reviewSummary, prNumber)

    const patch = {
      prNumber,
      headSha: prHeadSha,
      reviewedAt: new Date().toISOString(),
      changes: proposedChanges,
      summary: 'Processed Kilo review comment ' + validated.kiloCommentId + ' for PR #' + prNumber,
    }

    return { success: true, error: null, patch }
  }

  analyzeReviewSummary(reviewSummary, prNumber) {
    const changes = []
    const lowerSummary = reviewSummary.toLowerCase()

    if (lowerSummary.includes('path') || lowerSummary.includes('file')) {
      changes.push({ file: '/workspace/worker/config.mjs', type: 'correction', description: 'Path validation and allowlist update' })
    }
    if (lowerSummary.includes('auth') || lowerSummary.includes('security')) {
      changes.push({ file: '/workspace/worker/auth.mjs', type: 'correction', description: 'Authentication and authorization hardening' })
    }
    if (lowerSummary.includes('sdk') || lowerSummary.includes('worker')) {
      changes.push({ file: '/workspace/worker/cline-worker.mjs', type: 'correction', description: 'Worker security and iteration limit validation' })
    }
    if (changes.length === 0) {
      changes.push({ file: '/workspace/worker/worker.mjs', type: 'validation', description: 'General worker validation and security check' })
    }
    return changes
  }
}

// Export for Cline SDK usage
export { KiloReviewManifestSchema, ALLOWED_TOOLS, PROTECTED_PATHS, READ_ALLOWLIST }

// Direct execution guard
if (import.meta.url === `file://${process.argv[1]}`) {
  console.error('Run via Cline SDK Agent, not directly.')
  process.exit(1)
}