# Native Codex plugin architecture

[Approved PRD](../prd/020-codex-plugin.md) · [Issue #20](https://github.com/nkumar15/agentic-coding-harness/issues/20)

## Overview

Distribute the harness as a versioned, skills-based Codex plugin from a Git-backed marketplace in this repository. The installed plugin supplies the shared process. The active Git repository supplies project conventions, provider selection, gate customization, and work artifacts. Both installer and plugin distributions continue to use the canonical content under `package/.agents/`.

## Inputs and assumptions

- Target the interactive Codex CLI for the initial release. `0.177.4` is the first verification baseline, subject to the installed-plugin smoke test. Record the tested version in the README and PR, and advertise a minimum only if that minimum passes the same smoke test. [Codex plugin CLI reference](https://learn.chatgpt.com/docs/cli/reference#codex-plugin)
- The supported processes and providers are `feature`, `bug`, `chore`, and `docs`, and `local` and `github` respectively. A project may already have a copy-based installation with local settings.
- Use isolated Codex configuration and disposable Git repositories for verification. The native package needs skills and local workflow resources. Existing Git and `gh` behavior supplies version-control and GitHub operations.

## System fit and packaging

Add intentional plugin source files to `package/.agents/adapters/codex-plugin/` for the manifest, marketplace metadata, plugin-specific path bindings, and setup skill. Build and validate the native distribution using `scripts/generate-codex-plugin.py` at the source repository root. Keep the existing adapter generator and validator usable when copied into a consumer repo by the standalone installer.

```text
.agents/plugins/marketplace.json                 generated marketplace catalog
plugins/agentic-coding-harness/                  generated native distribution
  plugin.json
  skills/
    orchestrate/SKILL.md
    setup/SKILL.md
  resources/
    process/                                   bundled specs, defaults and provider adapters
    rules/                                     shared rules and project conventions template
    roles/                                     canonical role instructions
    skills/                                    supporting canonical skills
    adapters/codex/                            canonical role-to-skill mappings
```

Use portable root `plugin.json` with stable name `agentic-coding-harness`, version, and description. Name the marketplace `agentic-coding-harness` and set its `source.path` to `./plugins/agentic-coding-harness` relative to the marketplace checkout root. Generate `skills/orchestrate/SKILL.md` from the canonical orchestration skill with a plugin path-binding section and generate `skills/setup/SKILL.md` from the setup source. Copy the shared files and supporting skills as regular files so the installed package is self-contained. Include the four base process specs, the default config and gate files, the two providers, and the supported roles and skills. Exclude maintainer conventions and consumer-specific project conventions. Use the manifest source as the version authority and update its version with each native release. Publish releases from Git refs carrying the matching marketplace and plugin tree. [OpenAI plugin packaging guide](https://developers.openai.com/plugins/build/plugins)

Check in the generated marketplace and plugin so an external marketplace checkout works without a build step. The generator must provide `--check`, rendering into a temporary directory and comparing file paths and contents with the committed output. Fail for missing, changed, or stale generated files and invalid manifest or catalog references. Expose this read-only check in the source repository portability workflow. The native marketplace and plugin live outside the existing `package/` payload boundary.

## Runtime and configuration contract

The plugin entry point identifies its installed root from the actual `skills/orchestrate/SKILL.md` location that Codex selected, and identifies the active project root with `git rev-parse --show-toplevel` in the task working directory. Pass both roots explicitly to each phase or gate role. When applying the plugin skill, interpret the shared files' repo-relative references using the following bindings throughout orchestration and role execution.

| Input | Plugin runtime source |
| --- | --- |
| Process spec | `<plugin>/resources/process/<type>.yaml` |
| Provider selection | `<project>/.agents/process/config.yaml` if present, else bundled `config.yaml` (`local`) |
| Provider adapter | `<plugin>/resources/process/provider.<provider>.yaml` for `local` or `github` |
| Gates | `<project>/.agents/process/gates.yaml` if present, else bundled `gates.yaml` |
| Project conventions | `<project>/.agents/rules/project-conventions.md` |
| Role instructions, shared rules and supporting skills | `<plugin>/resources/roles`, `rules` and `skills`, using Codex adapter metadata for role-to-skill mappings |
| Git, GitHub, verification, and work artifacts | Project root and its declared worktree or artifact paths |

Use an existing repository `gates.yaml` as a complete override. This preserves the installed package's existing file contract and keeps resolution deterministic. Report a missing or invalid required gate in the chosen file and stop before its affected operation. An absent gate file uses the bundled definitions, with command placeholders resolved from the project's filled conventions. An explicit malformed provider config or unknown provider is an error. A missing conventions file, unresolved placeholder, missing installed resource, or unresolved Git root must identify the expected path or setting before the affected step. Perform these checks before mutating branches or tracker state when the invalid input is needed for the current phase. Preserve existing canonical phase order, gate evaluation, failure routing, and explicit human approval behavior.

### Role dispatch

Use a matching Codex custom agent when it is available in the session and resolves the same effective role, resources, and project settings. In a clean consumer repository, use the bundled role instructions inline with the current Codex session. Explicitly load the phase or gate role and its applicable skills and enforce its normal input, output, and stop conditions. This follows the existing Codex inline fallback. Document that inline execution uses the active model settings and does not provide a separate agent thread. Preserve the review role's read-only behavior and report which role ran and how. Human approval still comes from the provider. Document optional project-scoped custom agents only after verifying that path independently. [Codex custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)

## Setup, migration, and release

- Add a `setup` skill that identifies the Git root, reports the effective provider and gate source, and explains what needs configuration before the first work item. On explicit setup, create only missing project configuration files the user chooses. The minimum setup is a filled project-conventions file and working verification commands. The bundled local provider and gates can supply defaults, so a project needs a config or gate file only to override them. Existing repo files are read as input and preserved byte for byte.
- When existing `.agents/` shared files or harness instructions in `AGENTS.md` are present, treat the project as previously installed. Document how explicit selection of the plugin skill uses bundled shared resources while reusing local settings. Show users how to review duplicate orchestration instructions themselves, and how selecting the legacy entry point restores installer-based use until they choose to remove legacy files. Do not modify `AGENTS.md`, custom agents, existing workflow files, or `.codex/config.toml` during setup.
- Document marketplace registration with `codex plugin marketplace add nkumar15/agentic-coding-harness` and plugin installation with `codex plugin add agentic-coding-harness@agentic-coding-harness`. Document pinning a verified release with `--ref`, updating through the supported marketplace refresh path, and explicitly selecting the installed `setup` or `orchestrate` skill. Document how to disable or roll back the plugin using Codex's own configuration and versioned marketplace refs. [Codex plugin CLI reference](https://learn.chatgpt.com/docs/cli/reference#codex-plugin)
- The existing files remain the only persisted project settings. No database, service, new repository state store, or custom UI is needed. Codex supplies the existing skill invocation and approval UI.

## Security and privacy considerations

Execute repository and GitHub operations using the active Codex session's existing permissions and credential handling. The plugin ships no credentials and makes no independent service calls. Run the exact resolved gate commands from the selected gate file and conventions in the consumer project under Codex's normal execution approvals. Loading, enabling, or updating the plugin does not trigger tracker mutations or gate commands. Respect GitHub authentication and repository approval rules for the existing provider operations.

## Verification strategy

| Requirement | Check and expected evidence |
| --- | --- |
| Versioned discovery and source parity | Add `scripts/tests/test_codex_plugin.py` using Python `unittest`. Check manifest/cross-catalog names and in-tree paths, stable repeated generation, required resource files, equality of copied content, and detection of missing or stale generated assets. Include checks that the installer payload has no generated native distribution and the marketplace has no dependency on files outside the published repo tree. |
| Effective inputs | Record the loaded paths in the installed-plugin smoke test. Verify bundled specs and rules still resolve when there are no corresponding repo files. Exercise bundled defaults, repo overrides, invalid provider selection, an unresolved verification command, and a missing required gate. Fail closed for invalid explicit overrides. Confirm the four supported specs and every named phase and gate role have packaged resources. |
| Native smoke and gates | Use a Git-backed marketplace ref containing the built plugin and an isolated Codex profile. Record `codex --version`, install through the documented CLI commands, and verify `codex plugin list --json` shows the plugin. Open a separate disposable Git repo containing only its project conventions and `verify.sh`. Configure `sh verify.sh` as a global check. Have `verify.sh` emit its working directory and a fixture marker and fail if it is outside the fixture root. Run a local chore with the installed skill. Record the developer, verifier, and reviewer paths, the successful check, and the pause at human approval. Confirm approval in a new invocation and record completion. Repeat on a fresh work item with an intentional nonzero exit and confirm the gate stops before review, approval, and completion. |
| GitHub provider | In the smoke fixture select `github` and have the skill report the selected provider and render a tracker and PR operation with dummy inputs without executing either command. Confirm local mode did not use GitHub. |
| Existing install and upgrade | Use a second Git fixture with a legacy installation, filled conventions, `provider: github`, and a distinctive customized gate command. Snapshot those three files and `AGENTS.md`, run plugin setup, and confirm the plugin reads the existing settings. Refresh to a second Git marketplace ref with a changed manifest version, open a new CLI session, and confirm both the new plugin version and byte-identical project files. Exercise downgrade or disable and verify the legacy entry point is still available. |

Run the following from the source repository root. Record results, exact tested client and version, marketplace ref, and smoke evidence in the implementation PR body.

```bash
python3 package/scripts/generate-agent-adapters.py
python3 package/scripts/validate-agent-portability.py
python3 scripts/generate-codex-plugin.py --check
python3 -m unittest discover -s scripts/tests -p test_codex_plugin.py
```

## Implementation order

1. Add the manifest, marketplace source, runtime bindings, and deterministic generator with `--check`.
2. Add the setup skill and the runtime instructions for path resolution and role fallback. Generate the marketplace and plugin artifacts.
3. Add build tests and CI verification. Confirm standalone adapter generation and portability still pass.
4. Exercise the installed CLI flows and migration fixtures, then document verified release and update instructions in the README.

## Open verification items

- Record the earliest supported CLI version only after a marketplace installation and workflow smoke test passes on that version.
- Record any named custom-agent behavior observed in the supported CLI. The first release can run with the inline path and document the capability difference.
