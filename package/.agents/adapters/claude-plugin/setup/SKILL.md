---
name: setup
description: Configure the current Git repository for the Claude Code harness plugin or inspect settings from an earlier script-based installation.
---

# Set up the Agentic Coding Harness

Find the consumer repository with `git rev-parse --show-toplevel` in the active task
directory. Use the plugin root that Claude Code expands into `${CLAUDE_PLUGIN_ROOT}`.
Stop and report the missing root if either location cannot be found.

1. Inspect the project settings below. Report the effective provider, gate source, and
   any missing or invalid settings needed before the first workflow.

   | Project file | When absent |
   | --- | --- |
   | `.agents/rules/project-conventions.md` | Use `${CLAUDE_PLUGIN_ROOT}/resources/rules/project-conventions-template.md` as the starting point. Gather the project's settings and exact verification commands. |
   | `.agents/process/config.yaml` | Use the bundled `local` provider. Create the project file with `provider: github` if the user chooses it. |
   | `.agents/process/gates.yaml` | Use the bundled gates with command placeholders filled from project conventions. Offer to copy `${CLAUDE_PLUGIN_ROOT}/resources/process/gates.yaml` only when the user wants to customize the complete gate definition. |

2. On explicit setup, create only missing configuration files the user chooses. Keep
   all existing files byte-identical, including unfinished or invalid settings. Report
   the paths created and any settings that need correction. Setup performs no tracker
   operations or verification commands.
3. Detect legacy harness workflows under `.agents/`, Claude entry points or agents under
   `.claude/`, and harness routing in `CLAUDE.md` or `AGENTS.md`. If present, explain
   that `/agentic-coding-harness:orchestrate` selects the native plugin while reusing the
   three project settings above. The repository owner can keep using or edit legacy routing
   separately. Codex uses the same project settings.
