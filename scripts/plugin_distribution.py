"""Shared staging and comparison for native harness plugin distributions."""

import argparse
import json
import re
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory


PLUGIN_NAME = "agentic-coding-harness"
BASE_PROCESS_FILES = (
    "bug.yaml", "chore.yaml", "config.yaml", "docs.yaml", "feature.yaml",
    "gates.yaml", "provider.github.yaml", "provider.local.yaml",
)
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def require_resource(path: Path) -> None:
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"{path}: expected a regular file")


def read_object(path: Path) -> dict:
    require_resource(path)
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def copy_resource(source: Path, destination: Path) -> None:
    require_resource(source)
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


def render_orchestration(canonical: Path, source: Path, plugin: Path) -> None:
    skill_path = canonical / "skills/orchestrate/SKILL.md"
    bindings_path = source / "runtime-bindings.md"
    require_resource(skill_path)
    require_resource(bindings_path)
    skill = skill_path.read_text(encoding="utf-8")
    header, delimiter, body = skill.partition("\n---\n")
    if not header.startswith("---\n") or not delimiter:
        raise ValueError("canonical orchestrate skill is missing its YAML front matter")
    bindings = bindings_path.read_text(encoding="utf-8").strip()
    orchestrate = plugin / "skills/orchestrate/SKILL.md"
    orchestrate.parent.mkdir(parents=True, exist_ok=True)
    orchestrate.write_text(
        f"{header}{delimiter}\n<!-- Generated from package/.agents/. -->\n\n"
        f"{bindings}\n\n{body.lstrip()}",
        encoding="utf-8",
        newline="\n",
    )


def copy_common_resources(canonical: Path, plugin: Path) -> None:
    resources = plugin / "resources"
    for name in BASE_PROCESS_FILES:
        copy_resource(canonical / "process" / name, resources / "process" / name)
    copy_resource_tree(canonical / "rules", resources / "rules", {"project-conventions.md"})
    copy_resource_tree(canonical / "skills", resources / "skills", {"orchestrate"})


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


def stale_paths(
    expected_root: Path,
    actual_root: Path,
    marketplace_path: Path,
    plugin_path: Path,
) -> list[Path]:
    parents = set(marketplace_path.parents) | set(plugin_path.parents)
    for relative in sorted(parents - {Path(".")}):
        directory = actual_root / relative
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError(f"{directory}: expected a directory")

    expected_files = {marketplace_path}
    expected_files.update(plugin_path / file for file in files_under(expected_root / plugin_path))
    actual_files = {plugin_path / file for file in files_under(actual_root / plugin_path)}
    marketplace = actual_root / marketplace_path
    if marketplace.is_symlink() or (marketplace.exists() and not marketplace.is_file()):
        raise ValueError(f"{marketplace}: expected a generated regular file")
    if marketplace.is_file():
        actual_files.add(marketplace_path)

    stale = expected_files ^ actual_files
    for file in expected_files & actual_files:
        if (expected_root / file).read_bytes() != (actual_root / file).read_bytes():
            stale.add(file)
    return sorted(stale)


def run_cli(
    argv: list[str] | None, *,
    root: Path, marketplace_path: Path, plugin_path: Path,
    render: Callable[[Path, Path], None], host: str, script: str,
) -> int:
    parser = argparse.ArgumentParser(description=f"Generate or check the standalone {host} marketplace and plugin.")
    parser.add_argument("--check", action="store_true", help="check committed output without writing")
    args = parser.parse_args(argv)
    try:
        with TemporaryDirectory(prefix="harness-plugin-") as directory:
            expected = Path(directory)
            render(root, expected)
            stale = stale_paths(expected, root, marketplace_path, plugin_path)
            if args.check and stale:
                for path in stale:
                    print(f"stale generated {host} plugin output: {path}", file=sys.stderr)
                print(f"Run python3 {script}", file=sys.stderr)
                return 1

            if marketplace_path in stale:
                copy_resource(expected / marketplace_path, root / marketplace_path)
            if any(path != marketplace_path for path in stale):
                plugin = root / plugin_path
                if plugin.exists():
                    shutil.rmtree(plugin)
                shutil.copytree(expected / plugin_path, plugin)
    except (OSError, ValueError) as error:
        print(f"{host} plugin generation failed: {error}", file=sys.stderr)
        return 1

    print(f"{host} plugin distribution is current" if args.check else f"Generated the {host} plugin")
    return 0
