---
name: computer-cleanup
description: Free disk space on Windows PCs or Macs while preserving important files, verifying backups, and protecting active work. Use when asked to clean storage, archive old projects, retire unused worktrees, or continue a computer cleanup.
---

# Computer cleanup

Recover useful disk space and leave important material recoverable in the user's chosen projects or backup accounts. Work on the requested computer only. A cleanup request authorizes appropriate bounded cleanup, not arbitrary app removal, cloud deletion, publication, or changes to security settings.

## Establish the current scope

- Carry forward explicit keep/remove choices and prior rejected targets. "More" means find additional safe targets, not retry denied operations through another route.
- Discover the current user, OS, volumes, active applications/builds, and connected backup accounts. Do not assume an account, username, repository owner, drive letter, home layout, or password manager from examples or another machine.
- Load an optional private profile as described in [private profiles](references/private-profiles.md). Missing profiles do not block ordinary cleanup. Configuration expresses preferences, not permission; current user instructions take precedence. Verify account and destination identity live before using them.
- Measure actual free space once before mutations. Store the baseline, plan, receipts, and logs outside source repositories, normally in the private profile's ignored `reports/` directory. Never put personal paths, account selectors, reports, or archives in this skill's repository.

## Select and execute useful cleanup

1. Inventory read-only. Start with large, plausible targets rather than crawling every file. The optional [inventory helper](scripts/inventory.py) has time/file limits, skips links and detected filesystem boundaries, and reports partial scans honestly. Consult [Windows](references/windows.md) or [macOS](references/macos.md) guidance for the actual host.
2. Separate disposable generated data from unique work. Prefer supported cache managers, obsolete generated build outputs, and verified redundant copies. A folder's name, age, or "ignored" Git status alone does not make its contents disposable. Preserve source, original art, saves, local databases, release evidence, credentials, signing material, and active tooling.
3. For anything potentially useful, use [backup verification](references/backups.md) before deletion. Use existing project remotes when they fully cover the material; otherwise use the user's selected private backup destination. Never infer that a synced local folder is an independently verified cloud backup.
4. For projects/worktrees or Git object stores, read [Git retirement](references/git-retirement.md). Unpublished changes, ignored art, local configuration, LFS objects, and reflogs require specific handling. Preserve branches and normal object stores. Do not run garbage collection or prune unreachable objects as routine cleanup.
5. Make each destructive action concrete: exact absolute target, reason it is disposable or verified recovery evidence, protected-path checks, activity checks, and expected effect. Resolve paths and inspect reparse points/symlinks and volume boundaries before recursive deletion. Never recursively delete a home, filesystem root, or computed broad parent. Removing a retired project root requires the full project backup and restoration checks, never just cache checks.
6. Proceed within the user's existing authorization. Ask only for a real unresolved disposition, missing access, or an action outside scope, after preparing the concrete choice. Finish independent safe targets when one item is blocked. Do not force removal of changed, locked, or newly active data.

Keep originals until required backup checks pass. Remove verified upload staging afterward so cleanup does not leave another large local archive. Do not alter password-vault settings, move signing identities, disable protection, or empty all Trash/Recycle Bin contents indiscriminately.

## Verify and finish

- Check actual target absence or remaining locked/changed entries, not just command exit status. Reconcile errors with the final inventory; an interrupted worker's error may describe a target subsequently resolved safely.
- Verify retained source state and relevant protected files. Do not reset concurrent changes or run builds that immediately recreate the caches just removed.
- Measure free space on the same volume and baseline. Separate logical file sizes, hard-link sharing, purgeable capacity, and measured net gain. Include concurrent activity as a measurement limitation.
- For a long job, keep bounded workers and saved progress, record owned process IDs, and arrange post-completion verification. Do not claim completion from launch, or leave a background job without a final verification/report path. Stop only owned helpers when changing strategy.
- Report net space recovered, current free space, removals, deliberate exclusions, verified backup/restore locations, and actual blockers. A requested free-space target never authorizes weakening preservation checks.

The helpers use Python 3.10+ and the standard library. They do not delete computer data or connect to accounts. Without Python, use available native tools while keeping the same profile and verification contracts; do not install a runtime just to perform routine cleanup without considering the user's scope.
