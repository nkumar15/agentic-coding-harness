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

## Runtime paths for the installed Codex plugin

Apply these bindings throughout the orchestration instructions below, including when a loaded
role or skill refers to a canonical `.agents/` path.

1. Locate the installed plugin root two directories above the directory containing the
   `skills/orchestrate/SKILL.md` that Codex selected. Use the absolute skill path from Codex's
   skill metadata. If it is unavailable, ask the user to select the installed skill again.
2. Resolve the target project root with `git rev-parse --show-toplevel` from the active task
   directory. Use that Git worktree for tracker, Git, and verification commands and as the base
   for relative project artifact paths. Stop and report the working directory if Git cannot
   resolve the project root.
3. Read the shared command execution, source control, and agent behavior rules from the
   plugin's `resources/rules/`. Use the target repository's applicable instructions.

| Canonical reference | Effective source |
| --- | --- |
| `.agents/process/config.yaml` | Project file when present, otherwise the bundled `resources/process/config.yaml` with `local` selected |
| `.agents/process/gates.yaml` | Project file when present, otherwise the bundled `resources/process/gates.yaml` |
| `.agents/process/<type>.yaml` and `.agents/process/provider.<provider>.yaml` | Plugin `resources/process/` |
| `.agents/rules/project-conventions.md` | Project file |
| Other shared rules, roles, supporting skills, and Codex role metadata | Plugin `resources/rules/`, `resources/roles/`, `resources/skills/`, and `resources/adapters/codex/` |

Support `feature`, `bug`, `chore`, and `docs` with the `local` or `github` provider. A
project gate file replaces the bundled gate file in full. For the current phase, resolve required
gate definitions, commands, conventions, and role resources before changing branches or tracker
state. Follow the declared gate order. When a required gate is missing or invalid, a command
placeholder is unresolved, a provider config is malformed or unsupported, or a required
conventions or plugin resource is missing, stop and identify the effective path and setting.
Use the bundled defaults only when the corresponding project file is absent.

### Dispatch and resume

- Pass the installed plugin root, project root, effective configuration paths, and current
  phase or gate to any delegated role. Use a named Codex custom agent only when it is available
  and can use these bindings. Otherwise load the bundled role instructions and its applicable
  skills and apply them inline. Use the bundled Codex role metadata to select skills that also
  apply to the project. Report the role and whether it ran inline or in a separate agent.
- Use the verifier's actual command results and the reviewer's findings to evaluate their gates.
  While applying the review role, inspect and report findings without editing the project.
  Inline roles share the active model, settings, and thread.
- For local approval, report the pending gate, work item, branch, reviewed commit, and gate
  results when stopping. On the next invocation, require the user's explicit approval for
  that work item and review state. If the reviewed state changed, re-evaluate the affected
  checks and obtain approval for the new state. Resume at the pending gate with valid evidence.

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
