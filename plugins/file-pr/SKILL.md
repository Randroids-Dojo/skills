---
name: file-pr
description: Write and open a short pull request that leads with the problem, not an inventory of changes. Use when the user asks to file, open, or create a PR, or to rewrite a PR title or description.
license: MIT
metadata:
  adapted-from: https://github.com/t3dotgg/tstack/tree/main/skills/file-pr (MIT, Theo Browne)
---

# File PR

A reviewer should understand from the first two lines why this PR exists. Everything else is supporting evidence.

## Before filing

- Check whether a PR for this branch already exists. If one does, update it instead of opening another.
- Review the diff against the base branch, usually `origin/main`, and confirm it matches the goal. Leave out unrelated changes.

## Title

Titles usually become commit messages, so follow the repository's title style; recent merged PRs and `git log` show it. Say why the change matters, not which mechanism it touches:

- Weak: `perf(server): negotiate permessage-deflate on the websocket`
- Better: `perf(server): cut websocket frame size by 70%+ with compression`

## Description

1. **The problem,** in a sentence or two of plain words, drawn from what the user originally asked for. Write it as the person who hit it would say it.
2. **The fix,** in a sentence or two. No list of renamed functions, deleted helpers or touched files; the diff already has those.
3. **Verification:** how the change was proven. Examples are a reproduction before and after, a test run, a scenario run or a capture. If no lasting test was added, write `Tests kept: none` and show the proof instead.

Weak opening: "Removed implicit workspace carry-over from every new-thread entry point. Deleted buildContextualThreadOptions and the v1 sidebar's seed-context machinery."

Better opening: "My new-worktree default was ignored when starting a thread from an existing worktree. Now the configured default always applies."

## Rules

- Follow the user's instructions file on attribution. If it forbids naming an AI tool or adding a footer, add none.
- Check the title, description, quotes and attachments for secrets and private details before submitting.
- Open a ready PR, not a draft, so review bots run, unless the user asked for a draft.
- If `gh pr create` fails on a rate limit, open it through the REST API: `gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`.
- Post no follow-up comment unless it serves the user's request.
