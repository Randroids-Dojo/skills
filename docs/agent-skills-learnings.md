# Cross-client skill authoring

This repository treats the open Agent Skills format as the portable core and keeps Codex- or Claude-specific affordances in sidecars and adapters. The guidance below was refreshed on 2026-08-30 against current official documentation.

## Source hierarchy

Use the sources in this order when requirements differ:

1. [Agent Skills specification](https://agentskills.io/specification) for the portable `SKILL.md` contract.
2. [OpenAI: Build skills](https://developers.openai.com/codex/skills) for Codex discovery, metadata, and product behavior.
3. [Claude Code: Extend Claude with skills](https://docs.claude.com/en/docs/claude-code/skills) and [Claude skill authoring best practices](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/best-practices) for Claude discovery and authoring behavior.
4. [Claude Code plugins](https://docs.claude.com/en/docs/claude-code/plugins) for marketplace packaging, commands, hooks, and plugin manifests.

Client-specific fields and variables are not assumed portable merely because one client accepts them.

## Portable core

Every skill directory starts with `SKILL.md` and uses specification frontmatter:

```yaml
---
name: example-skill
description: Performs a concrete workflow. Use when the user asks for its specific outcome or names its domain artifacts.
---
```

The shared contract is intentionally narrow:

- `name` is lowercase hyphen-case, no more than 64 characters, and matches the directory.
- `description` is non-empty, no more than 1024 characters, and explains both what the skill does and when it should activate.
- Optional `license`, `compatibility`, `metadata`, and experimental `allowed-tools` fields are used only when their meaning is portable.
- Unsupported client-only keys do not belong in the portable frontmatter. Some clients reject unknown keys instead of ignoring them.

Descriptions are the primary routing surface. Use concrete user language, artifact names, tools, and boundary cases. For nearby skills, say enough to distinguish them: `spiral` owns Markdown ledgers, while `spiral-html` owns semantic HTML ledgers; the `randroid` router should not activate for a request that directly matches `randroid-loop`.

## Progressive disclosure

Skill loading has three practical tiers: the catalog loads `name` and `description`; activation loads the full `SKILL.md`; detailed resources load only when the workflow asks for them. Design around that cost model.

- Keep `SKILL.md` under 500 lines and roughly 5,000 tokens.
- Put essential workflow, safety boundaries, and navigation in the entrypoint.
- Move detailed API notes, rulesets, examples, and mode-specific procedures to `references/`.
- Prefer one-level-deep links from `SKILL.md`; avoid reference chains that make the agent hunt for the actual instruction.
- Use `scripts/` for deterministic or fragile operations and state whether the agent should execute or merely read each script.

Choose the right degree of freedom. Use outcome-oriented prose where context determines the implementation; use a parameterized helper for repeatable mechanics; use an exact ordered procedure for migrations, release steps, or other fragile operations.

## Cross-client paths and adapters

Portable instructions resolve resources from the directory containing `SKILL.md`:

```text
references/api.md
scripts/verify.sh
```

Do not put `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_SKILL_DIR}`, `$ARGUMENTS`, dynamic command injection, source-checkout paths, or client-specific slash-command names in the portable core.

Client extensions live beside the core:

- `agents/openai.yaml` supplies Codex `display_name`, `short_description`, and a default prompt that explicitly mentions `$skill-name`.
- `.claude-plugin/plugin.json` packages the directory for Claude Code.
- `commands/` may provide thin Claude-only user-invoked aliases or distinct command entrypoints.
- `hooks/` may use Claude plugin variables because hooks are a Claude adapter, not part of the portable skill contract.

When one marketplace plugin contains several coherent jobs, give each job its own nested skill. Expose those nested directories directly in `.agents/skills/` and use full-depth discovery when installing through the Skills CLI.

## Safety and completion contracts

Workflow skills should distinguish normal implementation work from external or irreversible actions. A skill may prepare a commit, PR, deployment, publication, reply, or merge, but it must perform that action only when the user authorized that boundary.

Use safe defaults. For example, the Randroid loop defaults to a bounded or until-complete stopping condition and a local commit workflow. Continuous execution, push, PR creation, merge, and publication are opt-in choices.

Completion criteria should name the evidence required: tests, artifact inspection, remote SHA, CI, deployed endpoint, browser state, or another signal appropriate to the workflow. Do not let a prose completion promise override failed or missing verification.

## Evaluation strategy

Schema validation proves that clients can load a skill; it does not prove that a model selects or follows it correctly. Maintain both structural checks and behavioral cases.

For every skill, keep at least:

- two prompts that should trigger it;
- two nearby prompts that should not trigger it;
- representative workflow scenarios with expected artifacts and verification behavior;
- at least one failure or authorization-boundary scenario for mutating workflows.

Run representative cases in fresh sessions on every client and model family the skill supports. Compare selection, files read, tools invoked, safety behavior, and final artifacts. Add a regression case whenever real use reveals a missed trigger, false trigger, skipped reference, or unsafe default.

This repository stores routing fixtures in `tests/trigger-cases.json`. They are coverage inputs, not a claim that a live model eval has run. Live client/model evaluation remains a release activity because selection depends on the current model and host.

## Verification matrix

| Layer | Check |
| --- | --- |
| Portable schema | Pinned official `skills-ref validate` for every discovered `SKILL.md` |
| Portability | Allowed keys, concise entrypoints, no client-only syntax, valid relative links |
| Codex | `agents/openai.yaml` fields, direct `.agents/skills/` exposure, Skills CLI full-depth discovery |
| Claude | Manifest fields, marketplace validation, plugin validation, command frontmatter |
| Executables | `bash -n` for shell helpers and Python byte-compilation in an isolated cache |
| Routing | Positive and negative trigger fixtures for every skill |
| Behavior | Fresh-session task execution on supported Codex and Claude models |

`scripts/validate-skills.sh` automates every deterministic row and runs Claude validation when the CLI is installed. CI runs the same script on pushes to `main` and pull requests.

## Release checklist

- The skill has one coherent job or is an explicit router to focused skills.
- `name` matches its directory and the description contains concrete trigger language.
- The portable core has no client-specific variables, injected arguments, or source-checkout paths.
- Conditional detail is in linked references and deterministic work is in tested scripts.
- Codex metadata and Claude manifests are present and current.
- Positive and negative trigger fixtures cover adjacent skills.
- Structural validation passes locally and in CI.
- Representative workflows have been exercised in fresh Codex and Claude Code sessions before claiming behavioral parity.

## Lessons from Theo's tstack (2026-12-17)

Sources:
- Theo Browne's video [My New Favorite Skill Is Effortless](https://youtu.be/oOSVfJ3PUIs) (2026-12-17).
- His MIT-licensed skills at [t3dotgg/tstack](https://github.com/t3dotgg/tstack).

`catch-up` and `file-pr` in this repository are adapted from tstack. His closing advice applies to all of this: take the lessons, not the markdown files.

- **Instructions files hold preferences; skills hold workflows.** `CLAUDE.md` and `AGENTS.md` work like global environment variables: short standing preferences and guards that always apply. A skill works like a script that runs only when you want that job done. A workflow written into an instructions file runs in every session, wanted or not.
- **A prompt you keep typing is a skill.** Theo kept asking threads why they existed, what had changed and what he should do now. He wrote that down once as `catch-up`.
- **Let the model call skills.** Name the trigger phrase in the description, for example: "Trigger this if the user says 'catch up'". Then the skill does not fire by accident, yet the model still picks it up from plain speech and can combine it with other skills. Slash-only invocation passes the user's words in a second time as an argument, and in most harnesses it stops skills from stacking.
- **Say what the request authorizes, and what it never does.** Open with one sentence of purpose, then draw the line. State which outward actions the trigger phrase allows, such as closing the thread's own PR or rebasing its own branch. State which it never allows, such as merging or touching someone else's work.
- **Decide from evidence, with a safe default.** Give the skill an explicit fork (DROP or CONTINUE; MODERNIZE, REWORK or CLOSE), the checks that choose a branch, and the branch to take when the call is borderline.
- **Clean up by recorded handle only.** Stop processes, jobs and branches by the ID the thread recorded, never by port, process name or pattern. Agents that "clean up dev servers" by pattern have killed the real app.
- **End with a fixed report the user can scan in 15 seconds.** Catch-up's four labels replace commit logs and diff narration: what this is, where it's at, what's left, next step.
- **Work that does not need the user should vanish.** A good drop path closes, hands off, cleans up and settles the thread, so the user never sees it again. Protecting attention is the point.
- **Keep personal settings out of shared skills.** Put choices such as which models sit on a review council in `CLAUDE.md` or `AGENTS.md`, so a skill update does not lose them.

**Adapted, not copied.** tstack's `file-pr` and `leaving-pr-comments` sign PRs and comments with the model's name. Here, `file-pr` follows the user's instructions file on attribution instead.

**Not added:**
- `council`, `sol-loop`, `full-send` and `full-stop` overlap review and release loops this setup already runs.
- `babysit-pr` overlaps T3 Code's PR watch.
- `catch-up` already carries the modernize steps.
- `randroid-address-pr-comments` covers review replies.
