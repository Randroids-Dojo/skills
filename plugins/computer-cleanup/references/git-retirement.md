# Projects, worktrees and Git objects

## Working copies

Inventory registered worktrees with native Git. Protect primary/explicitly retained checkouts, active agent workspaces, running commands, locked worktrees and current builds. Folder age is only a candidate signal; check commit, index, source and generated-file activity as appropriate.

Before retirement inspect:

- Exact HEAD/branch, staged/unstaged changes, untracked files, **ignored files**, and Git locks/operations. Ignored art, databases, configuration and release outputs may be unique.
- LFS payloads/submodules and whether the chosen backup actually covers them.
- Assume-unchanged/skip-worktree flags, worktree-specific refs/configuration, and reflog history outside retained refs. Default clean status is not a complete preservation check.
- The actual backing remote and retrieval/restore evidence. An advertised branch/PR head establishes a reference, not every local file's coverage. A squash merge does not prove all local commits are backed up.

For a clean redundant copy, fetch the relevant head into an isolated repository without borrowing the local object store. Verify native Git integrity, materialize a checkout, and verify clean status/expected contents. Handle LFS/submodules explicitly. Preserve local branches/common objects. Recheck source and active use immediately before native `git worktree remove` **without force**. Keep private configuration/uncovered material in its proper place. Do not use removal to end an active session.

For unpublished work, first preserve it in its existing project or a private archive with bundles, patches, untracked/ignored originals and evidence as needed. Verification must cover that material, not only committed HEAD. No force-push, branch deletion, reset, clean or stash as a storage shortcut.

If retirement is unsafe, consider old generated caches instead. Verify producer, tracked-file exclusion, links, age and active use. Keep original art, configuration, final release evidence, source and dependency lockfiles. Record existing unpublished source state/hashes and confirm they remain unchanged.

## Temporary object stores

Temporary/quarantine stores, including bulk-fsync directories, may contain recoverable work. Never apply a generic temp purge to `.git` or delete normal loose objects, packs, refs or LFS objects by age/reachability. Agent checkpoint refs may live outside ordinary branches.

Only remove confirmed stale temporary stores with a specific plan:

1. Establish producer/activity where possible; protect recent stores and writers. Validate exact roots, structure/names, descendants and links, and fix a cutoff.
2. Retain every distinct complete object and incomplete/corrupt content variant. Validate complete objects by decompression, type, declared size and Git object ID; preserve incomplete/non-object content by checksum. Equal filenames do not prove equal bytes. Treat retained data as potentially private.
3. Verify retained bytes and native Git reads through an isolated repository. Hard links can avoid extra copies on one volume, but unlinks must leave a verified surviving representation and writers must not mutate it. This is not an off-device backup.
4. Revalidate before removing only explicitly covered stale duplicates. Keep anything new, changed or unaccounted for. Verify recovery afterward. Do not broaden to a parent or newer stores.

Do not publish raw recovery objects without privacy/destination review. Do not run `git gc`, `prune`, prune-now options or delete "unreachable" objects as routine cleanup. Packing/repair and fixing the producer are separate evidence-backed operations. Do not claim that deleting symptoms fixes recurrence.
