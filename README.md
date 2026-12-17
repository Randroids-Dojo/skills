# Randroids Dojo skills

Portable Agent Skills for Codex, Claude Code, and other compatible clients. Each workflow has one standards-compliant `SKILL.md` core, optional resources and scripts, Codex UI metadata, and Claude plugin packaging.

## Skills

| Skill | Purpose |
| --- | --- |
| `blender-production` | Editable Blender assets with visual, assembly, export, and render verification |
| `catch-up` | Get back into an old thread: drop and clean up obsolete work, or bring it up to date and sum it up (adapted from Theo's tstack) |
| `computer-cleanup` | Windows and Mac storage cleanup with verified backups and optional private multi-machine profiles |
| `decision` | Guided decisions with concise tradeoffs and recommendations |
| `file-pr` | Short pull requests that lead with the problem and show how the change was proven (adapted from Theo's tstack) |
| `funclimb` | Bounded game-quality experiments with comparable gameplay evidence and independent council review |
| `godot` | Godot 4.x development, testing, automation, export, and deployment |
| `present` | Build clear decks, documents, and interactive HTML pitches using research, useful visuals, and inspectable evidence |
| `randroid` | Catalog and router for the focused Randroid workflows |
| `randroid-loop` | Bounded research or implementation loops with durable task state |
| `randroid-address-pr-comments` | Resolve current PR feedback, verify fixes, and reply with evidence |
| `randroid-vibereview` | Browser-game playtests with VibeReview evidence and ledgers |
| `randroid-clean-slop` | Remove generic visual patterns in interfaces, games, and 3D assets using actual captures |
| `randroid-game-feel` | Improve the chosen gameplay interaction, responsiveness, feedback, and play evidence |
| `slipbox` | SlipBox capture, search, graph browsing, and semantic passes |
| `spiral` | Initialize or audit a Markdown structural-discipline scaffold |
| `spiral-html` | Initialize or audit an HTML-first Spiral scaffold |
| `task-tracking-dots` | Durable Markdown-backed work tracking with Dots |
| `task-tracking-dots-html` | Durable HTML-backed work tracking with the Dots fork |
| `unbury` | Rewrite AI-style technical writing into clear, accurate engineering communication |
| `unreal` | Unreal Engine 5.x automation and end-to-end verification |
| `vibekit` | Install and integrate tag-pinned VibeKit modules |
| `youtube-title-thumbnail-packaging` | Truthful double-barrel YouTube title-and-thumbnail pairs |

## Install for Codex and other Agent Skills clients

Install one skill globally through the universal Skills CLI:

```bash
npx skills add Randroids-Dojo/skills --skill godot -y -g
npx skills add Randroids-Dojo/skills --skill present -y -g
```

Install FunClimb with `npx skills add Randroids-Dojo/skills --skill funclimb -y -g`, then invoke `$funclimb` from a game project. The evidence coordinator ships inside the skill and needs only Node 22 or newer. For example: "Use FunClimb on this game for 45 minutes, zero paid spend, preserving its core controls." The workflow preserves a baseline, captures paired evidence, uses independent Claude, Codex and Gemini reviewers and keeps one progress owner.

The marketplace explicitly registers each plugin's root skill. Default discovery also includes the focused workflows nested in the Randroid plugin:

```bash
npx skills add Randroids-Dojo/skills --skill randroid-loop -y -g
npx skills add Randroids-Dojo/skills --skill randroid-address-pr-comments -y -g
npx skills add Randroids-Dojo/skills --skill randroid-game-feel -y -g
```

Always use `npx skills add ... -g` again to reinstall an updated skill. Do not edit installed copies under `~/.agents/skills/` or symlinks under `~/.claude/skills/`.

If an older checkout reports only the five nested Randroid workflows, add `--full-depth` to search all source directories. Listing skills does not install them, and `--skill present --list` does not validate the name filter; check that the list actually contains the requested skill.

Codex discovers global skills from `~/.agents/skills/`. Explicit invocation uses the portable skill name, for example:

```text
$randroid-loop run five implementation iterations and commit locally
$godot add and verify this GdUnit4 test
```

For computer cleanup, install `computer-cleanup` and invoke `$computer-cleanup` with the desired scope. Its [private profile guide](plugins/computer-cleanup/references/private-profiles.md) covers shared preferences and per-machine settings in a separate private repository. Personal settings never belong on a branch of this public repository; credentials remain in existing secure storage.

## Install for Claude Code

Add the marketplace and install the desired plugin:

```text
/plugin marketplace add Randroids-Dojo/skills
/plugin install godot
/plugin install randroid
```

Claude Code namespaces plugin skills. The Randroid plugin exposes the focused skills directly:

```text
/randroid:randroid-loop
/randroid:randroid-address-pr-comments
/randroid:randroid-vibereview
/randroid:randroid-clean-slop
/randroid:randroid-game-feel
```

The previous `/randroid:loop`, `/randroid:address-pr-comments`, `/randroid:vibereview`, and `/randroid:clean-slop` commands remain as user-invoked compatibility aliases.

## Authoring architecture

```text
plugins/<plugin>/
├── SKILL.md                 # Portable core: specification frontmatter + workflow
├── agents/openai.yaml       # Codex display metadata and default prompt
├── references/              # Detailed guidance loaded only when needed
├── scripts/                 # Deterministic helpers
├── .claude-plugin/
│   └── plugin.json          # Claude plugin package metadata
└── commands/                # Optional Claude-only compatibility adapters
```

The Randroid plugin contains five focused skills under `plugins/randroid/skills/`. This keeps each activation narrow while allowing one Claude marketplace install. The repository-local `.agents/skills/` directory exposes every portable skill as a direct symlink for Codex development; `.codex/skills` points to that universal catalog.

Portable `SKILL.md` files follow these rules:

- Use only Agent Skills specification frontmatter fields. `name` and `description` are required; optional fields are used only when they add portable information.
- Put both capability and trigger conditions in the description.
- Resolve scripts and references relative to the skill directory.
- Keep platform variables, slash-command arguments, and plugin-root paths in client adapters, not in the portable core.
- Keep the entrypoint concise and route detailed or conditional material to one-level-deep references.
- Require explicit authorization for push, PR, merge, deployment, publication, and other external mutations.

## Validation

Run the same checks used by CI:

```bash
./scripts/validate-skills.sh
```

The suite checks portable frontmatter, name-directory alignment, trigger descriptions, entrypoint budgets, relative links, Codex metadata, Claude manifests, positive and negative trigger fixtures, shell/Python/JavaScript syntax, game-probe report behavior, the official `skills-ref` validator, and Claude plugin validation when the `claude` CLI is installed. It verifies that both default and full-depth Skills CLI discovery return every expected skill, rather than accepting a successful listing exit code. CI also tests the native probe's report logic, C# compilation, and bitmap comparisons with Windows PowerShell 5.1. These checks do not launch a game or certify subjective quality.

The Blender skill is adapted from [per-simmons/blender-production](https://github.com/per-simmons/blender-production) under its preserved MIT license. See its [package README](plugins/blender-production/README.md) for the upstream revision and local additions.

For fast offline structural checks:

```bash
VALIDATE_EXTERNAL=0 ./scripts/validate-skills.sh
```

See [Cross-client skill authoring](docs/agent-skills-learnings.md) for the research-backed design rules and verification matrix.

## License

MIT
