# Portable Agentic Coding Harness

## Introduction

Portable Agentic Coding Harness is a lightweight agentic coding workflow for repositories that want
repeatable coding lifecycles without locking the project to one LLM host. It gives teams a small,
portable structure for phases, gates, roles, reusable skills, and project conventions, then exposes
that same structure to both Codex and Claude Code.

The core rule is:

```text
Edit .agents/ -> generate .claude/ and .codex/agents/ -> validate
```

`.agents/` is the canonical source. `.claude/` and `.codex/agents/` are generated host adapters.

## First-Time Reader Path

- If you are evaluating this for a team, read `Introduction`, `Workflow Overview`,
  `Supported Workflows`, and `What This Repo Is Not`.
- If you are onboarding a Python/FastAPI repository today, follow the
  [Python/FastAPI onboarding example](package/docs/agentic-workflow/onboarding/python-fastapi.md).
- If you are onboarding another stack, start from
  `package/.agents/rules/project-conventions-template.md`, then use the workflow docs to decide which
  skills and gates apply.
- If you are running actual work, choose the matching workflow process file and use the role named
  by that phase or gate.
- If you are maintaining this package, see `CLAUDE.md`/`AGENTS.md` and `MAINTAINER-CONVENTIONS.md` at
  this repo's root.

## How To Use This

### Codex CLI plugin

Register the marketplace and install the plugin with a Codex CLI version that supports
`codex plugin add`. Plugin installation and skill discovery were verified with Codex CLI
`0.177.4`.

```bash
codex plugin marketplace add nkumar15/agentic-coding-harness
codex plugin add agentic-coding-harness@agentic-coding-harness
```

Open a new Codex session in your Git repository and choose `agentic-coding-harness:setup`
in the skill picker. Fill `.agents/rules/project-conventions.md` with the project's
paths and exact verification commands. The plugin uses bundled gates and the `local` provider
by default. Set `provider: github` in `.agents/process/config.yaml` to use GitHub tracking.
If you supply `.agents/process/gates.yaml`, it replaces the bundled gate definitions in full.
Select `agentic-coding-harness:orchestrate` to start or resume a feature, bug, chore, or docs
work item. Inline roles use your current Codex session and model settings.

If you installed the harness with the script, plugin setup reuses your project conventions,
provider settings, and gates. Select the plugin skill explicitly while both entry points are
present. You can keep using the legacy entry point from the repository's existing instructions.
Review those instructions before changing or removing them. If setup flags an unquoted colon
in `checks_green.description` in an older `gates.yaml`, quote the description in your project
copy to keep using your existing gate commands.

For a release pin, add the marketplace with `--ref <release-tag>`. For a marketplace tracking
a branch, run `codex plugin marketplace upgrade agentic-coding-harness`, then
`codex plugin add agentic-coding-harness@agentic-coding-harness` to refresh the install and start
a new session. To disable the plugin, toggle it off in `/plugins`. For rollback, remove the
plugin and its marketplace registration, then repeat the install with the earlier Git ref.
The project settings stay in your repository across these operations.
[Codex CLI plugin commands](https://learn.chatgpt.com/docs/cli/reference#codex-plugin)

### Claude Code CLI plugin

Register the marketplace and install the plugin. Marketplace installation and plugin
component discovery were verified with Claude Code `2.1.278`.

```bash
claude plugin marketplace add https://github.com/nkumar15/agentic-coding-harness.git
claude plugin install agentic-coding-harness@agentic-coding-harness
```

Start a new Claude Code session in the consumer Git repository. Run
`/agentic-coding-harness:setup` to configure project conventions, verification commands,
and any provider or gate overrides. Run `/agentic-coding-harness:orchestrate` to start
or resume a feature, bug, chore, or docs work item. Claude Code dispatches the phase
and gate roles to the plugin's namespaced subagents.

Claude Code and Codex share `.agents/rules/project-conventions.md`,
`.agents/process/config.yaml`, and `.agents/process/gates.yaml`. If you have an existing
script-based installation, specify the namespaced skill to use the plugin while keeping
those files, existing instruction files, and agents. Use the legacy entry point when
you want the repository's own harness.

To update a branch-tracking install, run the following and start a new Claude Code session.

```bash
claude plugin marketplace update agentic-coding-harness
claude plugin update agentic-coding-harness@agentic-coding-harness
```

To disable the plugin, run `claude plugin disable agentic-coding-harness@agentic-coding-harness`.
To pin a release, append `#<release-tag>` to the marketplace Git URL. For rollback,
remove the current marketplace registration with
`claude plugin marketplace remove agentic-coding-harness`, then register the earlier
verified tag and install again. Project settings stay in the consumer repository.
[Claude Code marketplace configuration](https://code.claude.com/docs/en/plugins/marketplace-reference)

### Repository installer

1. From the target repository's root, run the installer for your platform:

   macOS/Linux:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/nkumar15/agentic-coding-harness/main/scripts/install.sh | sh
   ```

   Windows (PowerShell):

   ```powershell
   irm https://raw.githubusercontent.com/nkumar15/agentic-coding-harness/main/scripts/install.ps1 | iex
   ```

   Windows (classic `cmd.exe`):

   ```bat
   curl -fsSL https://raw.githubusercontent.com/nkumar15/agentic-coding-harness/main/scripts/install.bat -o install.bat && install.bat
   ```

   The installer copies `package/`'s contents into your repo's root, prompts for initial
   configuration, and runs the adapter generator and portability validator. Re-running it later
   updates the generic package files without touching an already-filled
   `project-conventions.md` or a customized `gates.yaml`. See the
   [installation-process PRD](package/docs/agentic-workflow/prd/002-installation-process.md) for
   the full design, and pass `--addon <name>` (or `-Addon <name>` on Windows) to layer an optional
   add-on package such as `migration-workflow`.
2. Fill `.agents/rules/project-conventions.md` from
   `.agents/rules/project-conventions-template.md`. For a Python stack, follow the
   [Python/FastAPI onboarding example](package/docs/agentic-workflow/onboarding/python-fastapi.md).
3. Replace placeholder gate commands in `.agents/process/gates.yaml` with commands backed by the
   convention files. See the [gate command example](package/docs/agentic-workflow/README.md#gate-command-example).
5. Choose the process provider in `.agents/process/config.yaml`, usually `local` first and `github`
   when tracker/change-request automation is ready.
6. Regenerate host adapters:

   ```bash
   python3 scripts/generate-agent-adapters.py
   python3 scripts/validate-agent-portability.py
   ```

7. Commit `.agents/`, `.claude/`, `.codex/agents/`, `AGENTS.md`, `CLAUDE.md`, `scripts/`, docs,
   and CI.
8. Restart Codex or Claude Code if newly generated agents are not discovered immediately.
9. Start work through the declared process in `.agents/process/<workflow>.yaml`, using the matching
   role from `.codex/agents/` or `.claude/agents/`.

## Why Conventions Matter

The convention files are the contract between your repository and the agents. Make them detailed.
Models work best when they can resolve paths, commands, stack choices, artifact locations, runtime
requirements, test commands, deployment boundaries, naming rules, and hard constraints without
guessing.

Put project-specific facts here:

- `.agents/rules/project-conventions.md` for application stack, source layout, PRD/architecture
  locations, verification commands, runtime commands, and stack-skill selection.

Do not duplicate those facts in roles, skills, generated host files, or ad hoc prompts. If a model
has to infer a command, path, API contract, module boundary, or environment name, the convention
file is not detailed enough.

## Workflow Overview

```mermaid
flowchart TD
  start[Work item] --> classify{Workflow}

  classify --> feature[Feature]
  feature --> prd[PRD]
  prd --> prdApproval[Human approval]
  prdApproval --> architecture[Architecture]
  architecture --> architectureApproval[Human approval]
  architectureApproval --> development[Development]
  development --> featureGates[Checks, feature verification, review, merge]

  classify --> bug[Bug]
  bug --> bugFix[Reproduce, fix, test]
  bugFix --> bugGates[Checks, review, merge]

  classify --> chore[Chore]
  chore --> choreWork[Scoped maintenance change]
  choreWork --> choreGates[Checks, review, merge]

  classify --> docs[Docs]
  docs --> docsWork[Documentation change]
  docsWork --> docsGates[Review, merge]
```

## Supported Workflows

| Workflow | Use when | Process file | Shape | Detailed docs |
|---|---|---|---|---|
| Feature | New behavior needs requirements and architecture before coding. | `.agents/process/feature.yaml` | PRD -> architecture -> development -> gates | [Feature workflow](package/docs/agentic-workflow/feature/README.md) |
| Bug | Existing behavior is wrong and needs a scoped fix plus regression evidence. | `.agents/process/bug.yaml` | reproduce -> fix -> test -> gates | [Bug workflow](package/docs/agentic-workflow/bug/README.md) |
| Chore | Maintenance work does not need product requirements or architecture. | `.agents/process/chore.yaml` | scoped maintenance -> gates | [Chore workflow](package/docs/agentic-workflow/chore/README.md) |
| Docs | The change is documentation-only. | `.agents/process/docs.yaml` | documentation change -> review -> merge | [Docs workflow](package/docs/agentic-workflow/docs/README.md) |

All workflows are declarative. Process files name phases, roles, branches, artifacts, and gates.
Gate definitions live in `.agents/process/gates.yaml`.

Each workflow guide explains the supported use case in detail: workflow diagram, roles, models,
skills, phase behavior, gates, failure routing, required convention detail, design rationale, and
done criteria.

## Onboarding Examples

| Stack | Guide | Covers |
|---|---|---|
| Python/FastAPI | [Python/FastAPI onboarding](package/docs/agentic-workflow/onboarding/python-fastapi.md) | Filling project conventions, selecting `python-fastapi` and `pytest`, replacing gate commands, validating adapters, and starting feature/bug/chore/docs workflows. |

## Related Comparisons

| Topic | Guide |
|---|---|
| BMAD Method comparison | [How this differs from BMAD](package/docs/agentic-workflow/bmad-comparison.md) |

## Supported Skills

Skills are reusable capability packages under `.agents/skills/`. They are not all used for every
repository. Feature agents select stack skills from `.agents/rules/project-conventions.md`. Skill
source files live under `.agents/skills/<skill>/SKILL.md`.

| Area | Skills | Used for |
|---|---|---|
| Workflow orchestration | `orchestrate` | Drive tracked work through process phases, gates, providers, and role routing. |
| Requirements and design | `prd`, `feature-architecture` | Produce feature PRDs and coding-ready feature architecture. |
| Application implementation and verification | `application-implementation`, `application-verification` | Implement scoped application changes and evaluate verification gates. |
| Backend stacks | `python-fastapi`, `java-springboot` | Python/FastAPI backend work and Java/Spring Boot backend work. |
| Frontend stack | `react-ui` | React UI changes using project-declared component, routing, state, and styling conventions. |
| Data | `postgres-migrations` | PostgreSQL schema/data migrations. |
| Test stacks | `pytest`, `junit` | Python tests and Java JUnit tests. |

### Adding Skills

To pull in a new skill from an external source (e.g. an `npx skills add`-compatible GitHub repo),
use `package/scripts/add-skill.py` (installed as `scripts/add-skill.py` in a consuming repo):

```bash
python3 scripts/add-skill.py <owner>/<repo> --skill <skill-name>
```

This fetches the skill directly into canonical `.agents/skills/<skill-name>/` and nowhere else —
it never writes into generated `.claude/skills/`. It does not wire the skill into any role, track
its source for later updates, or regenerate host adapters. After it runs:

1. Add `<skill-name>` to the relevant `skills:` list(s) in `.agents/adapters/{claude,codex}/*.yaml`.
2. Run `python3 scripts/generate-agent-adapters.py` and `python3 scripts/validate-agent-portability.py`.
   The validator fails if an imported skill is never referenced by an adapter or entrypoint file.

See
[`package/docs/agentic-workflow/agent-portability.md#importing-external-skills`](package/docs/agentic-workflow/agent-portability.md#importing-external-skills)
for the full detail.

## Supported External Integrations

| Integration | Built-in support | Where it is configured |
|---|---|---|
| Codex | Marketplace plugin or generated custom-agent wrappers for an installer-based repository. | [Codex CLI plugin](#codex-cli-plugin) or `.agents/adapters/codex/*.yaml` for the repository installer. |
| Claude Code | Marketplace plugin with namespaced subagents or generated project agents, rules, process files, and skills. | [Claude Code CLI plugin](#claude-code-cli-plugin) or `.agents/adapters/claude/*.yaml` for the repository installer. |
| Local/manual workflow mode | No external tracker or pull request system; approval gates become explicit human confirmations. | `.agents/process/config.yaml` with `provider: local`, backed by `.agents/process/provider.local.yaml` |
| GitHub Issues and Pull Requests | Work items map to GitHub Issues and change requests map to GitHub PRs through the `gh` CLI. | `.agents/process/config.yaml` with `provider: github`, backed by `.agents/process/provider.github.yaml` |
| GitHub Actions | Portability validation runs in CI. | `.github/workflows/agent-portability.yml` |
| Jira | Planned future tracker integration; not implemented in this package yet. | A future `.agents/process/provider.jira.yaml` can be selected from `.agents/process/config.yaml` |

Provider integrations are intentionally isolated. To add Azure DevOps or another tracker, add a
provider file such as `.agents/process/provider.azure-devops.yaml` and select it in
`.agents/process/config.yaml`; the workflow process files and roles should not change.

## Source And Adapter Flow

```mermaid
flowchart LR
  agents[.agents canonical source] --> rules[Rules]
  agents --> process[Process and gates]
  agents --> roles[Roles]
  agents --> skills[Skills]
  agents --> metadata[Adapter metadata]

  metadata --> generator[scripts/generate-agent-adapters.py]
  rules --> generator
  process --> generator
  roles --> generator
  skills --> generator

  generator --> claude[.claude generated Claude output]
  generator --> codex[.codex/agents generated Codex wrappers]
  validator[scripts/validate-agent-portability.py] --> agents
  validator --> claude
  validator --> codex
```

For native distributions, edit the canonical resources and plugin sources under
`package/.agents/`. Run `python3 scripts/generate-codex-plugin.py` and
`python3 scripts/generate-claude-plugin.py` from the source repository root to regenerate the
marketplace catalogs and plugin trees. Commit the generated paths with the source change.
The root portability workflow checks both distributions with the generators' `--check` flag.

## What This Repo Is Not

- It assists coding, verification, and review workflows; human engineering judgment, testing
  standards, code review decisions, and approval gates remain authoritative.
- It is not a project-specific prompt dump. Project facts belong in convention files.
- It is not a secret store, deployment system, ticketing system, or CI platform.
- It is not tied to one application stack. Stack behavior is selected by conventions and touched
  files.
- It is not proof that generated code is correct. Gates and reviewers still need real commands,
  artifacts, evidence, and human approval.
- It is not the place to copy Claude memory or local settings from another repository.

## Directory Layout

Paths below are relative to the installed package root. In this source repo, that root is
`package/`; once installed into a consuming repository, `package/`'s contents become that
repository's own root.

| Path | Purpose |
|---|---|
| `.agents/rules/` | Canonical behavior, SCM, command, project, and verification rules. |
| `.agents/process/` | Workflow process specs, gate definitions, provider adapters, and config. |
| `.agents/roles/` | Host-neutral role definitions. |
| `.agents/skills/` | Reusable skill packages. |
| `.agents/adapters/claude/` | Claude Code model/tool/frontmatter metadata. |
| `.agents/adapters/codex/` | Codex custom-agent metadata. |
| `.claude/` | Generated Claude-compatible agents, rules, process files, and skills. |
| `.codex/agents/` | Generated Codex custom-agent wrappers. |
| `docs/agentic-workflow/` | Workflow design, rationale, and adoption documentation. |
| `scripts/` | Adapter generator and portability validator. |

This source repo additionally has, at its own root (not part of the installed package):
`package/` (the directory holding everything above), `CLAUDE.md`/`AGENTS.md` (this repo's own
maintainer entrypoints), and `MAINTAINER-CONVENTIONS.md` (this repo's filled project facts).

## Maintenance Rules

Maintaining this package (the source repo itself) is a different concern from adopting it; see
`CLAUDE.md`, `AGENTS.md`, and `MAINTAINER-CONVENTIONS.md` at this repo's root for the full picture.
In short:

- Edit `package/.agents/` first.
- Do not hand-edit generated `package/.claude/` or `package/.codex/agents/` files.
- Keep roles and skills generic. They should refer to convention sections for project facts.
- Keep generated files committed so a fresh clone works for both host tools.
- After workflow-source or adapter changes, run:

  ```bash
  python3 package/scripts/generate-agent-adapters.py
  python3 package/scripts/validate-agent-portability.py
  ```

The GitHub Actions workflow at `.github/workflows/agent-portability.yml` runs the same portability
checks against `package/`.
