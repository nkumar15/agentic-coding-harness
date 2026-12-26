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
