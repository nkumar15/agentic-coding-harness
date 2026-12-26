#!/usr/bin/env python3
"""Generate or check the standalone Claude Code marketplace and plugin."""

import json
import runpy
import sys
from pathlib import Path

from plugin_distribution import (
    PLUGIN_NAME,
    VERSION,
    copy_common_resources,
    copy_resource,
    read_object,
    render_orchestration,
    require_resource,
    run_cli,
)


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_PATH = Path("plugins/agentic-coding-harness-claude")
MARKETPLACE_PATH = Path(".claude-plugin/marketplace.json")
MANIFEST_PATH = Path(".claude-plugin/plugin.json")
INSTALLED_ROOT = "${CLAUDE_PLUGIN_ROOT}"
ROLES = ("prd-writer", "architect", "full-stack-developer", "verifier", "code-reviewer")
read_metadata = runpy.run_path(str(ROOT / "package/scripts/generate-agent-adapters.py"))["read_metadata"]


def has_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate_metadata(source: Path) -> None:
    manifest = read_object(source / "plugin.json")
    if manifest.get("name") != PLUGIN_NAME:
        raise ValueError("plugin.json: expected the stable plugin name")
    version = manifest.get("version")
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError("plugin.json: expected a version in MAJOR.MINOR.PATCH format")
    author = manifest.get("author")
    if not isinstance(author, dict) or not has_text(author.get("name")):
        raise ValueError("plugin.json: expected an author name")
    if not has_text(manifest.get("description")):
        raise ValueError("plugin.json: expected a description")

    marketplace = read_object(source / "marketplace.json")
    entries = marketplace.get("plugins")
    if marketplace.get("name") != PLUGIN_NAME or not isinstance(entries, list) or len(entries) != 1:
        raise ValueError("marketplace.json: expected the stable marketplace name and one entry")
    owner = marketplace.get("owner")
    if not isinstance(owner, dict) or not has_text(owner.get("name")):
        raise ValueError("marketplace.json: expected an owner name")
    if not has_text(marketplace.get("description")):
        raise ValueError("marketplace.json: expected a description")
    entry = entries[0]
    if not isinstance(entry, dict) or entry.get("name") != manifest["name"]:
        raise ValueError("marketplace.json: the entry name must match the plugin manifest")
    expected_source = f"./{PLUGIN_PATH.as_posix()}"
    if entry.get("source") != expected_source:
        raise ValueError(f"marketplace.json: expected the local plugin at {expected_source}")


def render_agent(canonical: Path, plugin: Path, role: str) -> None:
    adapter = canonical / "adapters/claude" / f"{role}.yaml"
    role_path = canonical / "roles" / f"{role}.md"
    require_resource(adapter)
    require_resource(role_path)
    metadata = read_metadata(adapter)
    if metadata.get("name") != role or metadata.get("source_role") != f".agents/roles/{role}.md":
        raise ValueError(f"{adapter}: expected the canonical role {role}")

    frontmatter = ["---", f"name: {role}"]
    for field in ("description", "model"):
        value = metadata.get(field)
        if not has_text(value):
            raise ValueError(f"{adapter}: expected a {field}")
        frontmatter.append(f"{field}: {json.dumps(value, ensure_ascii=False)}")

    tools = metadata.get("tools")
    if not isinstance(tools, list) or not tools or not all(map(has_text, tools)):
        raise ValueError(f"{adapter}: expected a non-empty tool list")
    frontmatter.append(f"tools: {json.dumps(tools)}")
    if "maxTurns" in metadata:
        max_turns = metadata["maxTurns"]
        if not isinstance(max_turns, int) or max_turns < 1:
            raise ValueError(f"{adapter}: expected a positive maxTurns")
        frontmatter.append(f"maxTurns: {max_turns}")
    frontmatter.append("---")

    bindings = [
        "## Plugin role paths",
        "",
        "Use the project Git worktree and effective configuration paths passed by the orchestrator.",
        f"The installed plugin root is `{INSTALLED_ROOT}`. Use the expanded absolute path.",
        "If the worktree or a required resource cannot be resolved, report the path and stop.",
        "Resolve `.agents/rules/project-conventions.md` in the project. Read other shared rules",
        f"from `{INSTALLED_ROOT}/resources/rules/`. Resolve `.agents/process/gates.yaml` to",
        "the effective gate path passed by the orchestrator. Run commands and write artifacts in",
        "the project worktree according to the assigned role.",
    ]

    skills = metadata.get("skills", [])
    if not isinstance(skills, list) or not all(map(has_text, skills)):
        raise ValueError(f"{adapter}: expected a skill list")
    if skills:
        bindings.extend([
            "",
            "Read these installed skills when applicable to the assigned work and project conventions.",
        ])
    for skill in skills:
        if Path(skill).name != skill or skill in (".", ".."):
            raise ValueError(f"{adapter}: invalid skill name {skill!r}")
        skill_path = f"resources/skills/{skill}/SKILL.md"
        if not (plugin / skill_path).is_file():
            raise ValueError(f"{adapter}: missing bundled skill {skill}")
        bindings.append(f"- `{INSTALLED_ROOT}/{skill_path}`")

    output = plugin / "agents" / f"{role}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    content = "\n\n".join([
        "\n".join(frontmatter),
        "<!-- Generated from package/.agents/. -->",
        "\n".join(bindings),
        role_path.read_text(encoding="utf-8").rstrip(),
    ])
    output.write_text(content + "\n", encoding="utf-8", newline="\n")


def render(source_root: Path, output_root: Path) -> None:
    canonical = source_root / "package/.agents"
    source = canonical / "adapters/claude-plugin"
    validate_metadata(source)

    plugin = output_root / PLUGIN_PATH
    copy_resource(source / "marketplace.json", output_root / MARKETPLACE_PATH)
    copy_resource(source / "plugin.json", plugin / MANIFEST_PATH)
    copy_resource(source / "setup/SKILL.md", plugin / "skills/setup/SKILL.md")
    render_orchestration(canonical, source, plugin)
    copy_common_resources(canonical, plugin)
    if not (plugin / "resources/rules/project-conventions-template.md").is_file():
        raise ValueError("missing bundled project conventions template")
    for role in ROLES:
        render_agent(canonical, plugin, role)


def main(argv: list[str] | None = None) -> int:
    return run_cli(
        argv, root=ROOT, marketplace_path=MARKETPLACE_PATH, plugin_path=PLUGIN_PATH,
        render=render, host="Claude Code", script="scripts/generate-claude-plugin.py",
    )


if __name__ == "__main__":
    sys.exit(main())
