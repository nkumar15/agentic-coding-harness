# Native Claude Code plugin architecture

[Approved PRD](../prd/021-claude-code-plugin.md) · [Issue #21](https://github.com/nkumar15/agentic-coding-harness/issues/21)

## Overview

Distribute a versioned Claude Code plugin from this repository. It will use the shared harness workflow and native Claude Code subagents against the active Git worktree. Claude Code, Codex, and standalone installations can use the same project configuration files.

## Inputs and assumptions

- Target the interactive Claude Code CLI. Use `2.1.278` as the first verification baseline. Record the client version that passes the installed workflow smoke test and advertise a minimum version only after it passes the same test.
- The supported workflows are `feature`, `bug`, `chore`, and `docs`. The supported providers are `local` and `github`. Git and `gh` remain the runtime dependencies of the workflows that use them.
- The canonical workflow assets are under `package/.agents/`. The existing Codex distribution is built by `scripts/generate-codex-plugin.py`, with its catalog at `.agents/plugins/marketplace.json` and bundle at `plugins/agentic-coding-harness/`. The copy-based installer ships `package/`.

## Packaging and marketplace

Store Claude Code manifest, catalog, setup skill, and path-binding sources in `package/.agents/adapters/claude-plugin/`. Add `scripts/generate-claude-plugin.py` to generate and check the repository's native Claude Code distribution. The current project-scoped Claude agents are already generated from `package/.agents/adapters/claude/*.yaml` and the corresponding roles. Render the new native agent definitions from those same inputs using the field and path rules below. Reuse host-independent file staging and drift checking from the Codex generator where practical while preserving its command, output, and catalog.

```text
.claude-plugin/marketplace.json                   generated Claude Code catalog at repo root
plugins/agentic-coding-harness-claude/             generated Claude Code bundle
  .claude-plugin/plugin.json                       plugin identity and version
  agents/<role>.md                                 Claude Code subagent definitions
  skills/orchestrate/SKILL.md                      canonical skill with Claude path bindings
  skills/setup/SKILL.md                            setup and migration entry point
  resources/process/                               base workflows, defaults, and providers
  resources/rules/                                 shared rules and project conventions template
  resources/skills/                                supporting canonical skills
```

Use `agentic-coding-harness` as the Claude manifest, catalog, and catalog entry name and `./plugins/agentic-coding-harness-claude` as the entry's relative `source`. Include Claude catalog owner and description metadata and plugin author and description metadata. Declare the version in the plugin manifest and publish tagged Git refs containing both catalogs and bundles. The marketplace source must stay within its checkout. Track the generated catalog and bundle so the plugin manager can read them directly from the Git ref. Keep generated native assets outside `package/`. [Claude Code plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference) · [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace)

Build from the canonical sources into a temporary directory. `--check` compares the catalog and complete bundle file set and bytes, reporting missing, changed, and stale files, including unexpected files that Git does not track. Require regular files and validate version metadata, catalog and manifest names, the source path, and required packaged resources. Write only the Claude distribution's generated paths. Keep the installed copy self-contained and exclude maintainer settings, project-specific conventions, and checkout-relative symlinks.

Codex can recognize `.claude-plugin/marketplace.json` as a compatibility location. In a Git-backed probe with both catalogs and the shared install ID, Codex `0.177.4` selected `./plugins/agentic-coding-harness` from its native catalog and Claude Code `2.1.278` cached the Claude bundle, including Claude-only agent and skill files. Retain both native catalogs and repeat this discovery check on the generated bundles before release. The probe verified packaging and selection. Running the installed workflow remains part of implementation verification. [Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)

## Runtime and project configuration

In the Markdown bodies of the plugin skills and agents, refer to the installed directory with `${CLAUDE_PLUGIN_ROOT}`. Claude Code substitutes this into the loaded Markdown. Use the resulting absolute path in a tool call. The Bash tool environment does not supply that variable. From the active task directory, get the consumer Git worktree with `git rev-parse --show-toplevel`. Use the resolved worktree to locate the project's files and to execute Git, provider, and verification commands. Pass both absolute roots and selected config paths to subagents. If either root is missing or the installed version's required files cannot be read, identify the path and stop. [Claude Code plugin path variables](https://code.claude.com/docs/en/plugins/manifest-reference#path-variables)

| Input | Effective path in plugin mode |
| --- | --- |
| Process specs | Installed `resources/process/<type>.yaml` |
| Provider selection | Project `.agents/process/config.yaml` when present, otherwise installed `resources/process/config.yaml` with `local` selected |
| Provider adapters | Installed `resources/process/provider.<provider>.yaml` for the selected supported provider |
| Gate definitions | Project `.agents/process/gates.yaml` when present, otherwise installed `resources/process/gates.yaml` |
| Project conventions and commands | Project `.agents/rules/project-conventions.md` |
| Shared rules and supporting skills | Installed `resources/rules/` and `resources/skills/` |
| Branches and artifacts | Detected Git worktree and project-declared artifact paths |

Treat a project `gates.yaml` as the full gate definition file, using the same override contract as the Codex plugin. An explicit invalid provider or gate override blocks the affected operation. Missing overrides get the bundled defaults, with any required command placeholders resolved from project conventions. Explicit plugin invocation uses the installed process and provider definitions even if equivalent legacy files remain in the repository. Validate the required gate, settings, commands, and roles for the active phase before changing its branch or tracker state. Preserve gate ordering, failure routing, and the one-phase-per-invocation rule. Use the existing provider operations for the final approval, and require a new review if the reviewed work changes before local approval.

### Subagent dispatch and skill dependencies

Generate the five `agents/<role>.md` files for `prd-writer`, `architect`, `full-stack-developer`, `verifier`, and `code-reviewer`. Preserve each adapter's name, description, model, tool list, and turn limit where defined, and prepend the role's installed path bindings to its canonical role body. Keep plugin front matter limited to fields that the plugin uses. Load the skills listed in each adapter as required by its role and the active project. Generate absolute `${CLAUDE_PLUGIN_ROOT}/resources/skills/<skill>/SKILL.md` references from the adapter's skill list and read the applicable skills explicitly. This keeps skill selection aligned with project conventions and avoids loading a same-named skill from a legacy installation. Validate that every listed skill exists in the plugin resources. No new project agent files or persistent agent memory are required.

Use the Claude Code Agent tool with `agentic-coding-harness:<role>` for each declared phase or gate role, and wait for its result before evaluating the gate. Keep all roles in the already selected worktree. Pass the active phase or gate, effective paths, expected artifacts, and available evidence. Require the verifier's actual command output and the reviewer's verdict. If the required namespaced agent is unavailable or returns incomplete evidence, report the blocker and leave the phase pending. Plugin mode requires the named roles so reviewer and verifier remain separate from the implementation session. Preserve their report-only responsibilities and run the human approval through the provider. [Claude Code plugin subagents](https://code.claude.com/docs/en/plugins/components#agents) · [Claude Code subagent reference](https://code.claude.com/docs/en/sub-agents)

## Setup, migration, and release

- Expose `/agentic-coding-harness:setup` and `/agentic-coding-harness:orchestrate`. Setup finds the Git worktree and reports the provider and gate sources. On explicit setup, create only the missing project conventions or requested customization files, drawing on the bundled template and defaults. Flag malformed or incomplete existing settings for correction. Setup performs no tracker operations or gate commands.
- Detect legacy shared `.agents/` files, Claude entry points or agents under `.claude/`, and harness routing in `CLAUDE.md` or `AGENTS.md`. Explain how to select the namespaced Claude Code entry point while preserving existing instructions and custom agents. Leave any edits to legacy routing to the repository owner. Claude Code and Codex continue reading the same three project settings files documented above. Keep existing configuration and instruction files byte-identical across install, setup, migration, and update.
- Document `claude plugin marketplace add https://github.com/nkumar15/agentic-coding-harness.git` for deterministic HTTPS registration and `claude plugin install agentic-coding-harness@agentic-coding-harness` for native installation. Document pinned Git refs, `claude plugin marketplace update agentic-coding-harness` followed by `claude plugin update agentic-coding-harness@agentic-coding-harness`, and restarting the session to use the new installed version. Document disabling the plugin or reinstating a previously verified marketplace ref as rollback options. [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace)

## State, permissions, and interface

The plugin uses existing project settings and workflow artifacts for project data, with Claude Code managing plugin installation state and session UI. No new datastore, service, or custom UI is needed. GitHub workflows continue using the project's existing `gh` authentication and provider approval rules. The plugin carries no credentials and uses the active Claude Code permissions for subagent work and command execution. Installation and enablement make the workflow available without scheduling tasks or running commands automatically.

## Verification strategy

Run the source repository checks below. Add the Claude files, generator, and tests to the repository portability workflow's path filters. Run the two generators' read-only checks and Python tests in CI so packaging can be checked without host credentials. Use the actual CLI validations and installed workflow smoke as release verification. Record results in the implementation PR body.

```bash
python3 package/scripts/generate-agent-adapters.py
python3 package/scripts/validate-agent-portability.py
python3 scripts/generate-codex-plugin.py --check
python3 scripts/generate-claude-plugin.py --check
python3 -m unittest discover -s scripts/tests -p 'test_*_plugin.py'
claude plugin validate --strict .
claude plugin validate --strict plugins/agentic-coding-harness-claude
```

| Requirement | Check and evidence |
| --- | --- |
| Distribution and drift | Add `scripts/tests/test_claude_plugin.py` using `unittest`. Verify catalog/manifest/version and paths, deterministic regeneration, skill dependency resolution, all workflow and gate role references including `on_fail`, copied resource parity, retained role tool limits, and detection of missing, modified, and unexpected generated files. Verify absence of native generated assets inside `package/`. |
| Dual marketplace discovery | Put both generated catalogs and bundles in a disposable Git marketplace ref. Register the same ref in isolated Claude Code and Codex profiles. Install each host's package and record `claude plugin list --json`, `codex plugin list --json`, the installed paths, and the host-specific manifest at each path. Check the installed skill and agent inventory with `claude plugin details agentic-coding-harness@agentic-coding-harness`. |
| Installed Claude workflow and gates | Record `claude --version`. In a separate clean Git worktree, using the native install, run `/agentic-coding-harness:setup` and `/agentic-coding-harness:orchestrate` for a local chore. Configure `sh verify.sh` to emit a fixture marker and the current directory, and fail outside the fixture root. Capture actual tool invocations of the packaged developer, verifier, and reviewer by namespaced ID and the verifier's literal output. Confirm the human stop and resume only after explicit approval in a subsequent skill invocation. On a second work item make the command fail and confirm the workflow stops before review, approval, or completion. Confirm each installed process and its roles resolve. |
| Effective settings and GitHub | Exercise bundled defaults, a customized project gate override, a missing required gate, an invalid provider, and an unresolved command. On the GitHub fixture use dummy work-item values to render the chosen tracker and change request commands without sending a request. Verify the local fixture invokes no GitHub operation. |
| Migration, update, and coexistence | In a legacy fixture, save byte snapshots of filled conventions, custom gate commands, provider selection, `CLAUDE.md`, and `AGENTS.md`. Invoke the namespaced setup with legacy files present and check effective paths. Update to a second fixture ref with an incremented manifest version and restart Claude Code. Verify the new version and preserved bytes, and invoke the Codex setup in the same repository to confirm it reads the same settings. Disable Claude Code's plugin and verify the legacy routing files are still available. |

## Implementation order

1. Add the canonical Claude plugin adapter, manifest and marketplace sources, and deterministic distribution generation and check.
2. Add Claude-specific setup and orchestration bindings, render the scoped subagents and skill dependencies, and generate the marketplace and bundle.
3. Add semantic file checks and CI triggers, and run both existing standalone and Codex regression checks.
4. Validate and install both marketplace entries from the dual-catalog fixture, complete the workflow and migration smoke tests, and document the supported CLI and installation and upgrade procedures.

## Open verification items

- Record the lowest Claude Code version that passes the native install and actual subagent smoke tests before establishing a support floor.
- Capture both hosts' catalog selection with current supported CLIs before publishing a shared marketplace ref.
