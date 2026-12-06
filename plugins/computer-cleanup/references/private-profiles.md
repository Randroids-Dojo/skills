# Private profiles and multiple computers

The public skill contains procedures and generic examples only. A branch in a public repository is also public. Do not put personal settings on another branch, in a public fork, in examples, or in a PR. `.gitignore` does not protect already tracked files.

Use a **separate private configuration repository**, or keep settings local. It may belong to any user and use any Git host. Synchronization is optional; cleanup can work without a saved profile.

## Location and initialization

Default: `$XDG_CONFIG_HOME/computer-cleanup` when set, otherwise `~/.config/computer-cleanup` on Windows and macOS. `--config-dir` overrides it. The helper refuses settings inside skill/catalog source trees and refuses initializing a nested directory in another Git checkout.

Run relative to the installed skill directory, using the available Python executable (`python3` on a Mac when appropriate):

```text
python scripts/cleanup_config.py init --machine desktop
python scripts/cleanup_config.py resolve --save
```

Initialization never overwrites an existing profile or machine binding. It appends missing privacy rules to an existing `.gitignore`, preserving its contents. Choose a stable lowercase alias such as `desktop` or `laptop`. The ignored `machine-id` binds that checkout locally. After cloning the same private repository on a second computer, initialize its different alias.

```text
computer-cleanup/                 Outside the skills/source repository
  profile.json                   Shared preferences, private repository only
  profile.local.json             Local overrides, ignored
  machine-id                     This checkout's machine alias, ignored
  machines/
    desktop.json                 Windows settings, private repository only
    laptop.json                  Mac settings, private repository only
    laptop.local.json            Local-only overrides, ignored
  resolved.local.json            Generated effective profile, ignored
  reports/                       Plans and receipts, ignored
  archives/                      Temporary backup staging, ignored
```

The [profile example](../assets/profile.example.json) has no account or machine identity. One user's application keep list must not become everyone else's default.

## Data contract

All layers are JSON objects. The helper rejects unknown fields, unsupported versions, malformed types, and embedded URL credentials. Configuration is data, never executable instructions. Store no passwords, API tokens, cookies, connection strings, signing keys or exported vault data, even in a private repository or local override. Use authorized credential storage and existing connected sessions.

| Field | Meaning |
| --- | --- |
| `version` | `1`; required in the shared profile, optional in overrides |
| `workspace_roots` | Absolute paths or `${HOME}` templates to inspect, not deletion allowlists |
| `protected_paths` | Trees to retain in addition to core safety rules and current user instructions |
| `protected_apps` | Application names to retain, resolved against the actual host |
| `inactive_days` | Nonnegative candidate-prioritization hint; default 60, never proof of disposability |
| `target_free_gib` | Optional positive space goal or `null`, never more deletion authority |
| `backup_destinations` | Aliases mapped to `{provider, location, account_hint?}` |
| `default_backup_destination` | An existing destination alias or `null` to discover/choose at run time |
| `pull_before_run` | Attempt the private pull workflow below; default false |
| `platform` | Machine overrides only: `windows`, `macos`, or `linux`; reject a mismatched machine profile |

Provider labels describe the available adapter, such as `google-drive`, `onedrive`, `dropbox` or `filesystem`. A location is an appropriate folder ID, URI or filesystem path. An account hint is a non-secret identifier or alias resolved against this machine's connections. Connector IDs from another machine need not be valid. For a filesystem backup, verify independent storage and the intended mount; a directory on the same disk is not an off-device backup.

Only `${HOME}`, `${MACHINE_ID}`, and a leading `~/` are expanded. Put OS-specific paths in machine files. Shared settings can use `${HOME}/Projects`; a Windows machine might add a drive-specific workspace, while a Mac adds its actual development directory.

Resolution order: built-in defaults, `profile.json`, `machines/ALIAS.json`, `profile.local.json`, then `machines/ALIAS.local.json`. Scalars override. The three list fields are additive with duplicates removed, so a machine override cannot silently erase shared protections. Destinations merge by alias and field; the final default alias must exist. Remove saved protections at their original layer, subject to the user's current instructions. A missing profile is allowed. A malformed or mismatched profile must be corrected or explicitly bypassed by the user, not silently ignored.

## Private Git synchronization

When the user requests settings synchronization:

1. Select or create a separate private repository in the chosen account. Verify current private visibility and ownership using the host's API/authenticated tooling. A repository name, hidden branch or saved assertion is insufficient. If privacy cannot be verified, keep settings local and continue independent cleanup.
2. Clone it to the configuration directory on each machine and initialize the machine alias. Keep authentication in credential storage, never in a remote URL. Do not copy credentials or signing material into the configuration repository.
3. Commit only reviewed non-secret preferences and machine files to that private repository. Preserve the generated `.gitignore` and check the staged file list. Reports, archives, local overrides and bindings stay untracked.
4. When `pull_before_run` is true, reverify the private remote and pull only from a clean configuration checkout using fast-forward-only updates. Preserve dirty changes/conflicts. Do not stash, reset, merge, alter remotes, force-push, or execute configuration-repository scripts/hooks automatically. Disable Git hook execution for configuration sync commands by pointing `core.hooksPath` at a task-owned empty directory; do not change the user's global Git settings.
5. Resolve local layers after pulling. If offline, use the last local configuration and note the skipped synchronization. Pushing preferences requires the user's settings-sync authorization and a fresh privacy check. Ordinary cleanup does not authorize publishing settings.

The helper intentionally performs no account or Git network writes. The agent uses the available Git/provider tools, allowing different hosts, authentication methods and agent clients.
