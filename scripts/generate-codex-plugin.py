#!/usr/bin/env python3
"""Generate or check the standalone Codex marketplace and plugin."""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_NAME = "agentic-coding-harness"
PLUGIN_PATH = Path("plugins") / PLUGIN_NAME
MARKETPLACE_PATH = Path(".agents/plugins/marketplace.json")
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
BASE_PROCESS_FILES = (
    "bug.yaml", "chore.yaml", "config.yaml", "docs.yaml", "feature.yaml",
    "gates.yaml", "provider.github.yaml", "provider.local.yaml",
)
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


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


def copy_resource(source: Path, destination: Path) -> None:
    if not source.is_file() or source.is_symlink():
        raise ValueError(f"{source}: expected a regular file")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)


def copy_resource_tree(source: Path, destination: Path, exclude: set[str] | None = None) -> None:
    if not source.is_dir() or source.is_symlink():
        raise ValueError(f"{source}: expected a directory")
    for file in sorted(source.iterdir()):
        if exclude and file.name in exclude:
            continue
        output = destination / file.name
        if file.is_dir() and not file.is_symlink():
            copy_resource_tree(file, output)
        else:
            copy_resource(file, output)


def render(source_root: Path, output_root: Path) -> None:
    canonical = source_root / "package/.agents"
    source = canonical / "adapters/codex-plugin"
    validate_metadata(source)

    plugin = output_root / PLUGIN_PATH
    copy_resource(source / "marketplace.json", output_root / MARKETPLACE_PATH)
    copy_resource(source / "plugin.json", plugin / "plugin.json")
    copy_resource(source / "setup/SKILL.md", plugin / "skills/setup/SKILL.md")

    skill = (canonical / "skills/orchestrate/SKILL.md").read_text(encoding="utf-8")
    header, delimiter, body = skill.partition("\n---\n")
    if not header.startswith("---\n") or not delimiter:
        raise ValueError("canonical orchestrate skill is missing its YAML front matter")
    bindings = (source / "runtime-bindings.md").read_text(encoding="utf-8").strip()
    orchestrate = plugin / "skills/orchestrate/SKILL.md"
    orchestrate.parent.mkdir(parents=True, exist_ok=True)
    orchestrate.write_text(
        f"{header}{delimiter}\n<!-- Generated from package/.agents/. -->\n\n"
        f"{bindings}\n\n{body.lstrip()}",
        encoding="utf-8",
        newline="\n",
    )

    resources = plugin / "resources"
    for name in BASE_PROCESS_FILES:
        copy_resource(canonical / "process" / name, resources / "process" / name)
    copy_resource_tree(canonical / "rules", resources / "rules", {"project-conventions.md"})
    copy_resource_tree(canonical / "roles", resources / "roles")
    copy_resource_tree(canonical / "skills", resources / "skills", {"orchestrate"})
    copy_resource_tree(canonical / "adapters/codex", resources / "adapters/codex")


def files_under(directory: Path) -> set[Path]:
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError(f"{directory}: expected a generated directory")
    entries = set()
    for entry in directory.rglob("*"):
        if entry.is_symlink():
            raise ValueError(f"{entry}: generated files must not be symlinks")
        if not entry.is_dir():
            if not entry.is_file():
                raise ValueError(f"{entry}: expected a generated regular file")
            entries.add(entry.relative_to(directory))
    return entries


def stale_paths(expected_root: Path, actual_root: Path) -> list[Path]:
    for relative in (Path(".agents"), MARKETPLACE_PATH.parent, PLUGIN_PATH.parent):
        directory = actual_root / relative
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"{directory}: expected a directory")

    expected_files = {MARKETPLACE_PATH}
    expected_files.update(PLUGIN_PATH / file for file in files_under(expected_root / PLUGIN_PATH))
    actual_files = {PLUGIN_PATH / file for file in files_under(actual_root / PLUGIN_PATH)}
    marketplace = actual_root / MARKETPLACE_PATH
    if marketplace.is_symlink() or (marketplace.exists() and not marketplace.is_file()):
        raise ValueError(f"{marketplace}: expected a generated regular file")
    if marketplace.is_file():
        actual_files.add(MARKETPLACE_PATH)

    stale = expected_files ^ actual_files
    for file in expected_files & actual_files:
        if (expected_root / file).read_bytes() != (actual_root / file).read_bytes():
            stale.add(file)
    return sorted(stale)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check committed output without writing")
    args = parser.parse_args(argv)
    try:
        with TemporaryDirectory(prefix="codex-plugin-") as directory:
            expected = Path(directory)
            render(ROOT, expected)
            stale = stale_paths(expected, ROOT)
            if args.check and stale:
                for path in stale:
                    print(f"stale generated Codex plugin output: {path}", file=sys.stderr)
                print("Run python3 scripts/generate-codex-plugin.py", file=sys.stderr)
                return 1

            if MARKETPLACE_PATH in stale:
                copy_resource(expected / MARKETPLACE_PATH, ROOT / MARKETPLACE_PATH)
            if any(path != MARKETPLACE_PATH for path in stale):
                plugin = ROOT / PLUGIN_PATH
                if plugin.exists():
                    shutil.rmtree(plugin)
                shutil.copytree(expected / PLUGIN_PATH, plugin)
    except (OSError, ValueError) as error:
        print(f"Codex plugin generation failed: {error}", file=sys.stderr)
        return 1

    print("Codex plugin distribution is current" if args.check else "Generated the Codex plugin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
