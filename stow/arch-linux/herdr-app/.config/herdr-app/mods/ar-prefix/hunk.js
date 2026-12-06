// The TUI's hunk plugin keys (jhochenbaum.hunkdiff), without its bookkeeping: review opens
// `hunk diff` beside the focused pane; sendReview sends hunk's inline comments to this
// tab's agent, then clears them from hunk so they go out once. upload and reveal are
// dotfiles' `hunk-review`, which also keeps the history of sent comments.

import { run, exec, hc, focused, panes, agents, spaces, notify } from "herdr";

const isHunk = (pane) => pane.program?.key === "hunk" || /^hunk\b/i.test(pane.title ?? "");

// Where the focused pane is: its machine and its repo's root, null outside a repo.
async function place() {
  const here = focused();
  const on = spaces().find((s) => s.id === here?.space)?.machine ?? null;
  const top = here?.cwd ? await exec("git", ["rev-parse", "--show-toplevel"], { cwd: here.cwd, on }) : null;
  return { here, on, worktree: top?.code === 0 ? top.stdout.trim() : null };
}
// Many comments take GitHub a while.
const tool = ({ on, worktree }, ...args) => exec("hunk-review", args, { cwd: worktree, on, timeout: 300000 });
const outside = (here) => notify({ title: "hunk: not in a Git repository", body: here?.cwd ?? "", level: "warning" });

export async function review() {
  const open = panes().find((p) => p.tab === focused()?.tab && isHunk(p));
  if (open) return run("pane.focus", { pane: open.pane });
  const at = await place();
  if (!at.worktree) return outside(at.here);
  // On a clean tree, the base the agent notes saved for HEAD were made against.
  const base = (await tool(at, "base").catch(() => null))?.stdout.trim();
  run("pane.split", { direction: "right", argv: base ? ["hunk", "diff", `${base}...HEAD`] : ["hunk", "diff"] });
}

const report = (done) => notify(done.code === 0 ? { title: done.stdout.trim() }
  : { title: "hunk-review", body: (done.stderr + done.stdout).trim(), level: "warning" });

// Resolves with the question to ask before anything is posted.
export async function upload() {
  const at = await place();
  if (!at.worktree) return outside(at.here);
  const asked = await tool(at, "upload", "--dry-run");
  if (asked.code !== 0) return report(asked);
  return { label: `${asked.stdout.trim()} (y/n)`, yes: async () => report(await tool(at, "upload", "--yes")) };
}

export async function reveal() {
  const at = await place();
  if (!at.worktree) return outside(at.here);
  report(await tool(at, "reveal"));
}

const at = (comment) => comment.newRange?.[0] ?? comment.oldRange?.[0];
// The plugin's default prompt.
const prompt = (worktree, comments) => `Human-authored inline review comments on your changes in ${worktree}:

${comments.map((c) => `- ${c.filePath}${at(c) === undefined ? "" : `:${at(c)}`} — ${c.body}`).join("\n")}

Address each comment and verify the resulting changes. If a comment is unclear or requires a decision, ask a focused clarification question and continue with any unaffected comments. Then summarize what you changed and explain anything you did not implement.`;

export async function sendReview() {
  const { here, on, worktree } = await place();
  if (!worktree) return outside(here);
  const hunk = (...args) => exec("hunk", ["session", "comment", ...args, "--repo", worktree, "--json"], { cwd: worktree, on });

  const listed = await hunk("list", "--type", "user");
  if (listed.code !== 0) return notify({ title: "No hunk review is open here", body: listed.stderr.trim(), level: "warning" });
  const comments = JSON.parse(listed.stdout).comments ?? [];
  if (!comments.length) return notify({ title: "No review comments to send" });

  const inTab = agents().filter((a) => a.tab === here.tab);
  const agent = inTab[0] ?? agents().find((a) => a.space === here.space);
  if (!agent) return notify({ title: "No agent here; comments kept", level: "warning" });
  const sent = await hc(["send", agent.address, prompt(worktree, comments)]);
  if (sent.code !== 0) return notify({ title: "Could not prompt the agent; comments kept", body: sent.stderr.trim(), level: "warning" });

  const logged = await tool({ on, worktree }, "log", "agent", listed.stdout).catch(() => null);
  for (const comment of comments) await hunk("rm", comment.noteId);
  notify({ title: `Sent ${comments.length} comment${comments.length === 1 ? "" : "s"} to ${agent.program?.name ?? "the agent"}${logged?.code === 0 ? "" : "; history not saved"}` });
}
