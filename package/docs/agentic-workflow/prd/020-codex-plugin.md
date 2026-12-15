# PRD for the native Codex plugin

- [Issue #20](https://github.com/nkumar15/agentic-coding-harness/issues/20)
- Status is draft for PRD review.

## Overview

Today a team adopts the Portable Agentic Coding Harness by running a standalone installer in each repository. The installer copies the shared harness into that repository and configures it for the project. Codex users should be able to install and update the harness through Codex's plugin flow, then configure their repository's own conventions and commands where the team can maintain them.

## Goals

- Make a versioned harness plugin available through a Codex marketplace.
- Support the existing feature, bug, chore, and documentation workflows, including phase transitions and verification and approval gates.
- Let teams adopt, update, or migrate to the plugin while retaining their repository-specific settings.

## Non-goals

- Removing the standalone installer or delivering the Claude Code plugin, which is tracked in [issue #21](https://github.com/nkumar15/agentic-coding-harness/issues/21).
- Redesigning the workflows, gate policy, or provider operations.
- Migrating independently installed add-ons or publishing to the public Codex plugin directory in the first release.

## Users

- A Codex user adopting the harness in a Git repository for the first time.
- A team moving from the script-based install with existing conventions, gates, and provider settings.
- A maintainer releasing a new harness version from the shared source.

## User stories and acceptance criteria

| Story | Acceptance criteria |
| --- | --- |
| A Codex user installs and starts the harness. | The documented marketplace and plugin flow works in a supported Codex client. A clean Git repository can invoke the orchestration skill and begin a work item after project setup, without running the standalone installer or copying the shared harness into the repo. |
| A developer runs tracked work with the team's gates. | Codex can load all four workflows and the instructions for their named roles. It uses the selected provider and runs the configured verification command in the target repository. A failed gate or pending human approval stops advancement at the same point as the existing harness. |
| A team migrates or upgrades. | The documented migration path reuses or carries forward the team's conventions, customized gate commands, and provider selection. Upgrading the plugin preserves those settings, and reopening the repository still uses them. |
| A maintainer publishes a release. | The marketplace points to an installable package with an identifiable version. The distributed workflow, rule, and skill content comes from the same canonical sources as the existing package, and validation detects missing or stale plugin content. |

## Functional requirements

1. Distribute the orchestration entry point and the shared workflows, role instructions, rules, provider definitions, and skills required to run it from an installed plugin.
2. Provide a documented repository setup path. It must let the user configure project conventions, gate commands, and the `local` or `github` provider. If a workflow requires a project setting that is missing or invalid, surface the setting that needs attention before performing the affected operation.
3. Preserve existing phase order and gate behavior. If a named custom Codex agent is unavailable in plugin mode, provide a documented way to apply its role instructions while enforcing the same gates. Document any differences in delegation or per-role model settings.
4. Keep project-owned configuration under the team's control. Installation, migration, and upgrades must preserve existing project instructions and settings. Migration documentation must identify any legacy files that affect plugin behavior and explain how users can switch modes safely.
5. Document how to install, enable, update, and invoke the plugin, including the Codex clients and versions verified for the release.

## Technical and integration considerations

- The canonical workflow content lives under `package/.agents/`. Release packaging must keep plugin assets traceable to that source and exclude repository-specific maintainer conventions.
- Workflows need access to both the installed plugin's shared resources and the consumer repository's settings and working directory. A test from the source checkout alone cannot establish that these paths resolve correctly after installation.
- Codex documents custom agents in user or project directories. Architecture should verify the supported plugin-mode behavior before relying on named custom agents. [Codex subagent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents)
- Marketplace metadata, plugin versioning, and supported install surfaces should follow current Codex documentation. [Codex plugin packaging](https://developers.openai.com/plugins/build/plugins)

## Verification Requirements

- **Distribution and discovery**. Check manifest and marketplace references, the version, and that the packaged resources exist and match the canonical source. Install from the documented marketplace in a supported Codex client and confirm the orchestration skill is discoverable.
- **Workflow behavior**. Use a disposable Git repository with no harness files and a small verification command whose result and working directory can be observed. Complete a local work item through its configured verification gate and human approval. Repeat with a failing command and confirm the next phase or completion is blocked. Confirm that the other workflow definitions and their named roles resolve from the installed plugin. Verify the GitHub provider resolves its configured tracker operations without requiring changes to a live consumer issue.
- **Migration and upgrade**. Use a second fixture with a script-based installation, customized gate commands, a selected provider, and filled project conventions. Compare those settings before and after migration and an upgrade, and verify the plugin actually reads them. Check that an existing project instruction file is preserved.
- **Maintainer checks**. Run `python3 package/scripts/generate-agent-adapters.py` and then `python3 package/scripts/validate-agent-portability.py`. Architecture should specify the exact packaging and feature checks. Record command results, the tested Codex client and version, and the smoke-test outcome in the implementation PR body.
- Public-directory approval, performance benchmarks, and production deployment validation are outside verification scope.

## Open questions

- Which Codex client and minimum version should be the first supported release target?
- Can installed plugins make the existing custom agents available directly on that client, or should the release document the inline role path?
- How should onboarding identify an existing script installation and present migration choices when both modes are present?
