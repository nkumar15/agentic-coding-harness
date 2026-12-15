---
name: orchestrate
description: Drive a tracked work item through its declared process, enforcing gates and delegating each phase to the declared role. Use when starting, advancing, or resuming feature, bug, chore, or docs work.
license: Proprietary
compatibility: Host-neutral repository workflow
metadata:
  author: Neeraj
  version: "4.0"
---

<!-- Generated from package/.agents/. -->

## Runtime paths for the installed Claude Code plugin

Apply these bindings throughout the orchestration instructions below, including when a
role or skill refers to a canonical `.agents/` path.

1. The installed plugin root is `${CLAUDE_PLUGIN_ROOT}`. Claude Code expands that path
   when loading the skill. Pass the resulting absolute path to tools. Stop and report the
   path if it is unavailable or lacks the required plugin resources.
2. Resolve the project root with `git rev-parse --show-toplevel` from the active task
   directory. Stop if Git cannot locate the worktree. Use that worktree for Git, provider,
   and verification commands and as the base for relative project artifact paths.
3. Read the command execution, source control, and agent behavior rules from
   `${CLAUDE_PLUGIN_ROOT}/resources/rules/`. Apply the target repository's instructions.

| Canonical reference | Effective source |
| --- | --- |
| `.agents/process/config.yaml` | Project file when present, otherwise `${CLAUDE_PLUGIN_ROOT}/resources/process/config.yaml` with `local` selected |
| `.agents/process/gates.yaml` | Project file when present, otherwise `${CLAUDE_PLUGIN_ROOT}/resources/process/gates.yaml` |
| `.agents/process/<type>.yaml` and `.agents/process/provider.<provider>.yaml` | `${CLAUDE_PLUGIN_ROOT}/resources/process/` |
| `.agents/rules/project-conventions.md` | Project file |
| Other shared rules and supporting skills | `${CLAUDE_PLUGIN_ROOT}/resources/rules/` and `${CLAUDE_PLUGIN_ROOT}/resources/skills/` |

Support `feature`, `bug`, `chore`, and `docs` with the `local` or `github` provider.
A project gate file supplies the entire gate definition. Use bundled defaults only if the
corresponding project file is absent. Resolve required gate definitions, commands, conventions,
and roles for the active phase before changing its branch or tracker state. Report missing
resources, invalid explicit settings, and unresolved command placeholders with their effective
paths. Leave the affected operation pending.

### Dispatch and resume

- For each role declared by the phase or gate, use the Agent tool with
  `subagent_type: agentic-coding-harness:<role>` and wait for its result. Pass the absolute
  plugin and project roots, effective configuration paths, active phase or gate, expected
  artifacts, and available evidence. Have the agent work in the selected Git worktree.
- Evaluate gates in order against the verifier's actual command and result and the reviewer's
  verdict. Report the blocker and leave the workflow pending when a required namespaced
  agent is unavailable or the returned evidence is incomplete. Follow the declared
  failure routing for a failed gate.
- When stopping for local approval, report the pending gate, work item, branch, reviewed
  commit, and gate results. On the next invocation, require explicit user approval of
  that work item and review state before resuming at the pending gate. If the reviewed
  state changed, re-evaluate the affected checks and request approval for the new state.

# SDLC Orchestration Engine

This skill drives work through the process declared under `.agents/process/`. It knows how to load
the declarations, identify the next phase, enforce gates, and delegate work. It does not own project
facts, concrete commands, or host-specific launch mechanics.

## Inputs

| Input | File | Purpose |
|---|---|---|
| Config | `.agents/process/config.yaml` | Selects the active provider adapter. |
| Process spec | `.agents/process/<type>.yaml` | Defines phases, branch patterns, artifacts, and gates. |
| Gates | `.agents/process/gates.yaml` | Defines gate meaning, gate agents, commands, manual stops, and routing. |
| Provider | `.agents/process/provider.<provider>.yaml` | Maps abstract tracker/VCS operations to concrete commands or manual operations. |
| Project conventions | `.agents/rules/project-conventions.md` | Supplies application-specific facts for feature, bug, chore, and docs work. |

## Provider Operations

The engine uses abstract operations. The active provider maps them to concrete commands or manual
instructions:

| Op | Purpose |
|---|---|
| `find_ticket` | Locate an existing work item. |
| `create_ticket` | Create a work item with type and priority. |
| `set_phase` | Mark the active phase. |
| `open_change_request` | Open or describe the review request for the phase. |
| `change_request_merged` | Confirm human approval or merge. |
| `mark_done` | Mark the work item complete. |

## Execution Model

1. Read `.agents/process/config.yaml`, the selected process spec, `.agents/process/gates.yaml`, and
   `.agents/process/provider.<provider>.yaml`.
2. Resolve the work item. Search first; create only when the user asked to start new tracked work
   and no duplicate exists. Ask for missing priority when the active provider requires it.
3. Determine the next phase from the process spec, existing phase markers, and human approval gate
   state. Do not infer phase completion from an artifact file alone.
4. Run exactly one phase per invocation:
   - Check the phase `entry_gate`.
   - Set the phase marker through the provider.
   - Create or switch to the phase branch pattern.
   - Delegate the phase to its declared `agent`, or perform the phase inline when no agent is
     declared.
   - Evaluate the phase `exit_gate`.
5. Stop at every human or manual gate. Resume on the next invocation after the user confirms the
   gate has passed.
6. After the final phase's final human gate passes, run the provider `mark_done` operation.

## Gate Vocabulary

| Gate form | Meaning |
|---|---|
| `none` | Always passes. |
| `change_request_merged` | Current phase review is approved or merged by a human. |
| `change_request_merged:<phase>` | A named prior phase review is approved or merged by a human. |
| agent gate | A gate in `gates.yaml` with `agent` and optional `checks`; delegate it and route failures to `on_fail`. |
| manual gate | A gate in `gates.yaml` with `manual: true`; stop for external confirmation. |
| gate with `requires` | Evaluate only after the prerequisite gate has passed. |
| `all_of` | Evaluate each listed gate in order and stop at the first blocker. |

Gate failures are hard stops. Do not skip, downgrade, or work around a failed gate.

## Resume Checkpoint

A process with expensive offline gates followed by a manual deploy boundary may define a checkpoint
path. If it does, write a checkpoint after all offline gates pass and before the manual deploy gate.
Record:

- work-unit name
- branch
- gate verdicts
- reviewer or approver for review gates
- `checkpoint_commit`
- next gate

On resume, trust the checkpoint only when `HEAD` still matches `checkpoint_commit`; otherwise rerun
the offline gates.

## Extending

- Add a lifecycle by creating `.agents/process/<type>.yaml`.
- Add a gate by editing `.agents/process/gates.yaml`.
- Add a provider by creating `.agents/process/provider.<provider>.yaml` and selecting it in
  `.agents/process/config.yaml`.
- Add a role under `.agents/roles/` and adapter metadata under `.agents/adapters/`.

## Hard Rules

1. Do not start a phase before its entry gate passes.
2. Do not run more than one process phase in one invocation.
3. Do not continue past a human or manual gate.
4. Do not hardcode project paths, commands, domains, URLs, or environment names in this skill.
5. Do not edit generated host adapter files directly.
