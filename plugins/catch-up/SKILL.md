---
name: catch-up
description: Drops and cleans up an old thread's work if it is no longer needed, or brings it up to date and sums it up in four short lines. Use when the user says "catch up" or "catch me up" about the work in the current thread, and only then.
license: MIT
metadata:
  adapted-from: https://github.com/t3dotgg/tstack/tree/main/skills/catch-up (MIT, Theo Browne)
---

# Catch Up

Get the user back into an old thread with as little effort from them as possible, or clear the thread out if its work is no longer needed. A thread that does not need the user should go away quietly. Their attention is the scarce thing.

## What "catch up" authorizes

- It allows closing this thread's own pull requests and issues, and rebasing this thread's own branch with `--force-with-lease`.
- It allows stopping and removing what this thread started: background commands, delegated agents, scheduled jobs, PR watches, preview tabs, temporary branches, worktrees and databases.
- It allows settling or archiving the thread when the work is dropped.

It never authorizes:
- merging;
- closing or editing anything another person, thread or agent owns;
- deleting shared data;
- spending money;
- publishing;
- anything the user's own instructions file forbids.

Comments follow the user's rules on attribution and tone.

## 1. Check whether the work is still needed

Re-read the thread for its goal, then check live state, not memory. Fetch `origin` and look at the current default branch and the live PR, issue, job or service:

- Was this thread's PR already merged or closed, or its job already done?
- Does the problem still exist on the default branch or in production? It may have been fixed, removed, or made moot by newer work.
- Is someone else already further along: another thread, a delegated agent, a teammate, or an automated agent working the same item? Look for open PRs on the same topic and recent commits that touch the same files.
- Does it still deserve the user's attention?

Choose **DROP** only when the evidence is clear. Choose **CONTINUE** when the work is still needed or the call is borderline.

## 2A. DROP: close, hand off, clean up, settle

1. **Close.** Close this thread's open PRs, and issues it opened that are now obsolete, each with a one-line reason. If the work is superseded by someone else's open PR, leave the shared issue open for theirs to close.
2. **Hand off.** If closing in favor of someone else's open PR, comment on theirs. Link the closed one and ask them to tell the user directly if theirs will not land.
3. **Clean up.** Stop what this thread started strictly by its recorded handle:
   - task or job ID;
   - PID, after checking its command line;
   - branch, worktree or database name.

   Never stop or remove anything by port, process name or pattern. Disable or delete scheduled jobs this thread created. Unwatch PRs it watches. Close preview tabs it opened. Leave shared data, things with no recorded handle, and the user's uncommitted files untouched, and list them.
4. **Settle.** If every close, comment and cleanup succeeded, settle the thread as the last tool call: in T3 Code, `t3_thread_organize` with `settle`; elsewhere, say it can be archived. Then post a two-line receipt. On any failure, report the blocker and leave the thread unsettled.

## 2B. CONTINUE: bring it up to date, then sum it up

1. **Bring it up to date.**
   - Read what changed on the base branch since this work diverged. Look for changed APIs, invariants, schemas, and deleted or moved paths. A clean rebase does not prove the work still fits.
   - If the goal holds but the implementation no longer fits, stop before pushing and name the smallest credible rewrite in the summary.
   - Otherwise rebase onto the freshly fetched base and check intent with `git range-diff`. Use a disposable worktree if the checkout has the user's uncommitted edits.
   - Run focused checks for the touched area, then push with `--force-with-lease` against the pre-rebase head.
   - With no PR yet, rebase a clean local branch and leave dirty edits alone.
2. **Sum it up.** Leave the thread unsettled. Write plain words the user can scan in 15 seconds, on a phone. No commit logs and no diff play-by-play.
   - **What this is:** one sentence on the problem and why it still matters.
   - **Where it's at:** the PR or issue link, what is built, rebase or rework status, and live CI and review state.
   - **What's left:** one to three bullets of real blockers or remaining work.
   - **Next step:** one concrete action or one decision, with your recommendation first. If the step is the user's, say exactly what to do.

Sending "catch up" again later repeats the whole check. Threads go stale fast when other work lands.
