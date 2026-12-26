#!/usr/bin/env python3
"""Generate or check the standalone Codex marketplace and plugin."""

import sys
from pathlib import Path

from plugin_distribution import (
    PLUGIN_NAME,
    VERSION,
    copy_common_resources,
    copy_resource,
    copy_resource_tree,
    read_object,
    render_orchestration,
    run_cli,
)


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_PATH = Path("plugins") / PLUGIN_NAME
MARKETPLACE_PATH = Path(".agents/plugins/marketplace.json")
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"


def validate_metadata(source: Path) -> None:
    manifest = read_object(source / "plugin.json")
    if manifest.get("$schema") != PLUGIN_SCHEMA or manifest.get("name") != PLUGIN_NAME:
        raise ValueError("plugin.json: expected the portable schema and the stable plugin name")
    version = manifest.get("version")
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError("plugin.json: expected a version in MAJOR.MINOR.PATCH format")
    description = manifest.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("plugin.json: expected a description")

    marketplace = read_object(source / "marketplace.json")
    entries = marketplace.get("plugins")
    if marketplace.get("name") != PLUGIN_NAME or not isinstance(entries, list) or len(entries) != 1:
        raise ValueError("marketplace.json: expected the stable marketplace name and one entry")
    entry = entries[0]
    if not isinstance(entry, dict) or entry.get("name") != manifest["name"]:
        raise ValueError("marketplace.json: the entry name must match the plugin manifest")
    expected_source = {"source": "local", "path": f"./{PLUGIN_PATH.as_posix()}"}
    if entry.get("source") != expected_source:
        raise ValueError(f"marketplace.json: expected the local plugin at {expected_source['path']}")


def render(source_root: Path, output_root: Path) -> None:
    canonical = source_root / "package/.agents"
    source = canonical / "adapters/codex-plugin"
    validate_metadata(source)

    plugin = output_root / PLUGIN_PATH
    copy_resource(source / "marketplace.json", output_root / MARKETPLACE_PATH)
    copy_resource(source / "plugin.json", plugin / "plugin.json")
    copy_resource(source / "setup/SKILL.md", plugin / "skills/setup/SKILL.md")

    render_orchestration(canonical, source, plugin)
    copy_common_resources(canonical, plugin)
    resources = plugin / "resources"
    copy_resource_tree(canonical / "roles", resources / "roles")
    copy_resource_tree(canonical / "adapters/codex", resources / "adapters/codex")


def main(argv: list[str] | None = None) -> int:
    return run_cli(
        argv, root=ROOT, marketplace_path=MARKETPLACE_PATH, plugin_path=PLUGIN_PATH,
        render=render, host="Codex", script="scripts/generate-codex-plugin.py",
    )


if __name__ == "__main__":
    sys.exit(main())
