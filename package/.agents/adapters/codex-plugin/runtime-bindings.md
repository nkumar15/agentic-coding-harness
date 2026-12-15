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
