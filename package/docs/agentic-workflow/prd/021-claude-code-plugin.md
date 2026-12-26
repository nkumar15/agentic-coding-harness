# PRD for the native Claude Code plugin

- [Issue #21](https://github.com/nkumar15/agentic-coding-harness/issues/21)
- Approved PRD with a first-release verification revision in [PR #27](https://github.com/nkumar15/agentic-coding-harness/pull/27).

## Overview

Claude Code users currently run the standalone installer to copy the harness into each Git repository. The native plugin will let them install and update the shared harness through Claude Code and retain their own project conventions, verification commands, and provider settings in the repository.

## Goals

- Distribute a versioned harness through a Claude Code marketplace.
- Run the existing feature, bug, chore, and documentation workflows with the plugin's orchestration skill and named Claude Code subagents.
- Support setup, migration, and updates while preserving project settings and compatibility with the Codex plugin and the script-based installation.

## Non-goals

- Redesigning workflows, gates, or tracker operations.
- Retiring the standalone installer or changing the behavior of the native Codex plugin from [issue #20](https://github.com/nkumar15/agentic-coding-harness/issues/20).
- Migrating third-party add-ons or submitting to Anthropic's public directory in the first release.

## Users

- A Claude Code user adopting the harness in a Git repository.
- A team switching from the standalone installer or using both Claude Code and Codex in the same repository.
- A maintainer publishing and validating a native plugin release.

## User stories and acceptance criteria

| Story | Acceptance criteria |
| --- | --- |
| A developer adopts the harness in Claude Code. | The documented native marketplace install works in a supported Claude Code client. From a clean Git repository, the developer can run the installed orchestration skill after configuring project settings, without copying the shared harness or running its standalone installer. |
| A developer runs a tracked work item. | The skill resolves all four workflows and dispatches work to the named Claude Code subagents supplied by the plugin. Checks run in the consumer repository with its configured provider and commands. Failed checks and pending manual or human approvals block advancement. |
| A team migrates or updates its setup. | Migration reuses filled conventions, customized gates, and provider settings. An update preserves those files and existing project instructions. A repository with both host plugins or an earlier script installation can select the intended entry point and use the same project settings. |
| A maintainer releases a plugin version. | The marketplace resolves an identifiable version. The shared assets come from the canonical harness, and maintainers and CI can detect missing, invalid, or stale output. |

## Functional requirements

1. Package the orchestration skill, the supporting skills and rules, the four process definitions and providers, and the named Claude Code subagents used by the phases and gates. Preserve each role's task and review responsibilities.
2. Provide a documented project setup path for conventions, verification commands and gate customizations, and `local` or `github` provider selection. Identify missing or invalid required settings before the affected operation.
3. Preserve workflow phase order, gate evaluation, approval stops, and resumption after approval. A failed gate must block advancement and report the result. Commands and workflow artifacts must resolve in the consumer repository.
4. Preserve team-owned settings during install, setup, migration, and update. Document how to select the native entry point when legacy instructions or skills are also present, and how Claude Code and Codex users can share the project settings.
5. Document marketplace installation, enabling, updating, and invoking the plugin, including the verified Claude Code client and version.

## Technical and integration considerations

- Canonical workflow content lives under `package/.agents/`. Keep the published bundle traceable to that content and keep this repo's maintainer settings out of the bundle.
- Claude Code plugins can declare skills and subagents and can reference assets inside the installed plugin. Verify resource lookup from the installed copy and command execution in the consumer Git worktree. [Claude Code plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference)
- Use a Claude Code-compatible marketplace and verify that its presence alongside the Codex catalog still lets each host resolve its own plugin. [Claude Code marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) · [Codex marketplace packaging](https://developers.openai.com/plugins/build/plugins)

## Verification Requirements

- **Packaging and discovery.** Validate the plugin bundle and catalog with `claude plugin validate` at the paths defined by the architecture. Verify version metadata and installed paths, and check that the existing Codex catalog still resolves the Codex bundle. Add deterministic CI coverage for required components, canonical-source consistency, and stale output.
- **Installed CLI smoke test.** Install from the marketplace and invoke the packaged orchestration skill in a disposable Git repository. For the first release, use a local Messages endpoint with simulated model responses. Use the actual Claude Code CLI and named verifier subagent to check installed path expansion, dispatch, and execution of a project verification command in the consumer worktree. Capture the working directory and the success and failure results. Check that every workflow and its named roles are present in the installed bundle.
- **Migration and update.** Use a second fixture with filled conventions, custom gate commands, a chosen provider, and existing `CLAUDE.md` and `AGENTS.md` instructions. Update and disable the installed plugin, check that the project settings and instruction files are preserved, and verify that the legacy entry point is still available.
- **Hosted workflow follow-up.** The first release accepts the CLI and local protocol evidence above. Live verification remains open for developer and reviewer dispatch, fail-stop routing, human approval and resume, project settings resolution in both clients, and GitHub provider behavior. Record this scope in the development PR.
- **Maintainer checks.** Run `python3 package/scripts/generate-agent-adapters.py` followed by `python3 package/scripts/validate-agent-portability.py`. Architecture should specify the exact packaging and fixture commands. Record results, the tested Claude Code version, and smoke-test evidence in the development PR body.
- Automated tests against production GitHub issues, directory approval, and performance benchmarks are outside verification scope.

## Open questions

- Which Claude Code version and interface should the first release support?
- Which release and catalog layout lets both hosts resolve the right bundle while sharing the canonical source?
- How should setup surface existing legacy and native entry points when both are available?
