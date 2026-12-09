import test from "node:test";
import assert from "node:assert/strict";
import { validateIntake } from "./cline_kilo_intake.mjs";

const now = "2026-12-08T16:10:07Z";
const event = {
  action: "created",
  repository: { full_name: "pranav-2026/BusVenture" },
  issue: { number: 42, pull_request: { url: "https://api.github.com/repos/pranav-2026/BusVenture/pulls/42" } },
  comment: {
    id: 1234,
    created_at: now,
    body: "<!-- kilo-review -->\\nNo issues found.",
    user: { login: "kilo-code-bot[bot]", id: 240665456 }
  }
};
const pullRequest = {
  state: "open", draft: false, base: { ref: "main" },
  head: { sha: "a".repeat(40), repo: { full_name: "pranav-2026/BusVenture" } },
  user: { login: "pranav-2026" }
};
const headCommit = { commit: { committer: { date: "2026-12-08T16:09:00Z" } } };

test("accepts a fresh verified Kilo summary on an eligible PR", () => {
  const result = validateIntake({ event, pullRequest, headCommit });
  assert.equal(result.accepted, true);
  assert.equal(result.manifest.head_sha, pullRequest.head.sha);
  assert.equal(result.manifest.comment_id, 1234);
});

for (const [name, mutate] of [
  ["human author", (e) => { e.comment.user = { login: "owner", id: 1 }; }],
  ["wrong bot id", (e) => { e.comment.user.id = 2; }],
  ["missing marker", (e) => { e.comment.body = "looks good"; }],
  ["edited event", (e) => { e.action = "edited"; }],
  ["ordinary issue", (e) => { delete e.issue.pull_request; }],
  ["fork PR", (_e, p) => { p.head.repo.full_name = "someone/fork"; }],
  ["draft PR", (_e, p) => { p.draft = true; }],
  ["closed PR", (_e, p) => { p.state = "closed"; }],
  ["wrong base", (_e, p) => { p.base.ref = "develop"; }],
  ["stale summary", (_e, _p, c) => { c.commit.committer.date = "2026-12-08T16:11:00Z"; }]
]) {
  test(`rejects ${name}`, () => {
    const e = structuredClone(event);
    const p = structuredClone(pullRequest);
    const c = structuredClone(headCommit);
    mutate(e, p, c);
    assert.equal(validateIntake({ event: e, pullRequest: p, headCommit: c }).accepted, false);
  });
}

test("rejects oversized review summaries", () => {
  const e = structuredClone(event);
  e.comment.body = "<!-- kilo-review -->" + "x".repeat(30_001);
  assert.equal(validateIntake({ event: e, pullRequest, headCommit }).accepted, false);
});
