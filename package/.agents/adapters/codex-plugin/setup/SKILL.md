---
name: setup
description: Configure a Git repository for the installed Agentic Coding Harness plugin or inspect settings from an earlier script-based installation.
---

# Set up the Agentic Coding Harness

Use `git rev-parse --show-toplevel` to find the project root from the active task directory.
Find the plugin root two directories above the directory containing the selected
`skills/setup/SKILL.md`. Use the absolute skill path from Codex's skill metadata. If either
root cannot be resolved, identify which one is missing and stop.

1. Inspect the project settings below. Report whether the effective provider and gate
   definitions come from the repository or the plugin. Identify missing or invalid settings
   needed to run the first workflow.

   | Project file | When absent |
   | --- | --- |
   | `.agents/rules/project-conventions.md` | Start from the plugin's `resources/rules/project-conventions-template.md`. Gather the project's settings, including exact verification commands, from the repository and user. |
   | `.agents/process/config.yaml` | Use the bundled `local` provider. Create the project file with `provider: github` only when the user chooses it. |
   | `.agents/process/gates.yaml` | Use the bundled gates with commands resolved from project conventions. Offer a project copy of `resources/process/gates.yaml` only when the user asks to customize gates. The project copy is a complete override. |

2. On explicit setup, create only missing project configuration files the user chooses.
   Preserve any existing file, including malformed files and files with unfinished
   placeholders. Identify settings the user needs to correct. Report the paths created and the
   settings used. Keep repository instruction files, existing workflow files, custom agents,
   and `.codex/config.toml` intact. Setup performs no tracker operations or workflow gate commands.
3. If shared harness files already exist under `.agents/` or `AGENTS.md` directs Codex to the
   script-installed harness, point out the legacy entry point. For native use, have the user
   select the installed plugin's `orchestrate` skill explicitly. It uses its bundled workflow
   files and reuses the project settings above. The user can keep selecting the legacy entry
   point, or review how the repository instructions route work and update them separately.
