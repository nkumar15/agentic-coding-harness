import importlib.util
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from plugin_distribution import files_under, stale_paths


SPEC = importlib.util.spec_from_file_location(
    "generate_claude_plugin", ROOT / "scripts/generate-claude-plugin.py"
)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)
CANONICAL = ROOT / "package/.agents"


class ClaudePluginTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.rendered = self.temp / "rendered"
        generator.render(ROOT, self.rendered)
        self.plugin = self.rendered / generator.PLUGIN_PATH

    def test_marketplace_resolves_to_the_versioned_manifest(self):
        catalog = json.loads((self.rendered / generator.MARKETPLACE_PATH).read_text())
        manifest = json.loads((self.plugin / generator.MANIFEST_PATH).read_text())
        entry = catalog["plugins"][0]
        self.assertEqual(catalog["name"], manifest["name"])
        self.assertEqual(entry["name"], manifest["name"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(manifest["author"]["name"])
        self.assertTrue(catalog["owner"]["name"])
        self.assertTrue(manifest["description"])
        self.assertTrue(catalog["description"])
        location = (self.rendered / entry["source"]).resolve()
        self.assertEqual(location, self.plugin)
        self.assertTrue(location.is_relative_to(self.rendered))
        self.assertFalse((ROOT / "package" / generator.MARKETPLACE_PATH).exists())
        self.assertFalse((ROOT / "package" / generator.PLUGIN_PATH).exists())

    def test_workflows_and_resources_match_canonical_content(self):
        resources = self.plugin / "resources"
        required_processes = {
            "feature.yaml", "bug.yaml", "chore.yaml", "docs.yaml", "gates.yaml",
            "config.yaml", "provider.local.yaml", "provider.github.yaml",
        }
        self.assertEqual({file.name for file in (resources / "process").iterdir()}, required_processes)
        for relative in files_under(resources):
            with self.subTest(resource=relative):
                self.assertEqual(
                    (resources / relative).read_bytes(), (CANONICAL / relative).read_bytes()
                )
        self.assertTrue((resources / "rules/project-conventions-template.md").is_file())
        self.assertFalse((resources / "rules/project-conventions.md").exists())
        self.assertFalse((resources / "MAINTAINER-CONVENTIONS.md").exists())

        roles = set()
        for name in required_processes:
            process = (resources / "process" / name).read_text(encoding="utf-8")
            roles.update(re.findall(r"^\s+(?:agent|on_fail):\s+([\w-]+)", process, re.MULTILINE))
        self.assertEqual({file.stem for file in (self.plugin / "agents").glob("*.md")}, roles)

        canonical_skill = (CANONICAL / "skills/orchestrate/SKILL.md").read_text()
        front_matter, _, body = canonical_skill.partition("\n---\n")
        packaged_skill = (self.plugin / "skills/orchestrate/SKILL.md").read_text()
        self.assertTrue(packaged_skill.startswith(front_matter + "\n---\n"))
        self.assertTrue(packaged_skill.endswith(body.lstrip()))
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/resources/process/", packaged_skill)
        self.assertIn("subagent_type: agentic-coding-harness:<role>", packaged_skill)
        self.assertIn("${CLAUDE_PLUGIN_ROOT}/resources/rules/", (self.plugin / "skills/setup/SKILL.md").read_text())

    def test_agent_fields_and_skill_dependencies_match_canonical_adapters(self):
        for role in generator.ROLES:
            with self.subTest(role=role):
                adapter = generator.read_metadata(CANONICAL / f"adapters/claude/{role}.yaml")
                output = (self.plugin / f"agents/{role}.md").read_text()
                header, _, body = output.partition("\n---\n")
                fields = dict(line.split(": ", 1) for line in header.splitlines()[1:])
                self.assertEqual(fields.pop("name"), adapter["name"])
                for key, value in fields.items():
                    self.assertIn(key, {"description", "model", "tools", "maxTurns"})
                    self.assertEqual(json.loads(value), adapter[key])
                self.assertTrue({"description", "model", "tools"} <= fields.keys())
                self.assertEqual("maxTurns" in fields, "maxTurns" in adapter)
                self.assertTrue(body.rstrip().endswith((CANONICAL / f"roles/{role}.md").read_text().rstrip()))

                references = re.findall(r"^\s*- `\$\{CLAUDE_PLUGIN_ROOT\}/(resources/skills/[^/`]+/SKILL.md)`", body, re.MULTILINE)
                self.assertEqual(
                    references, [f"resources/skills/{skill}/SKILL.md" for skill in adapter["skills"]]
                )
                self.assertTrue(all((self.plugin / reference).is_file() for reference in references))

    def test_detects_missing_changed_and_unexpected_generated_files(self):
        second = self.temp / "second"
        generator.render(ROOT, second)
        paths = (self.rendered, second, generator.MARKETPLACE_PATH, generator.PLUGIN_PATH)
        self.assertEqual(stale_paths(*paths), [])

        plugin = second / generator.PLUGIN_PATH
        (second / generator.MARKETPLACE_PATH).unlink()
        (plugin / "agents/verifier.md").write_text("changed")
        (plugin / "obsolete.txt").touch()
        self.assertEqual(
            set(stale_paths(*paths)),
            {
                generator.MARKETPLACE_PATH,
                generator.PLUGIN_PATH / "agents/verifier.md",
                generator.PLUGIN_PATH / "obsolete.txt",
            },
        )

    def test_rejects_a_marketplace_entry_outside_the_published_tree(self):
        source = self.temp / "source"
        adapter = source / "package/.agents/adapters/claude-plugin"
        shutil.copytree(CANONICAL / "adapters/claude-plugin", adapter)
        catalog_path = adapter / "marketplace.json"
        catalog = json.loads(catalog_path.read_text())
        catalog["plugins"][0]["source"] = "./../other-plugin"
        catalog_path.write_text(json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, "expected the local plugin"):
            generator.render(source, self.temp / "invalid")

    def test_rejects_a_missing_agent_skill_dependency(self):
        source = self.temp / "source"
        canonical = source / "package/.agents"
        shutil.copytree(CANONICAL, canonical)
        (canonical / "skills/prd/SKILL.md").unlink()
        with self.assertRaisesRegex(ValueError, "missing bundled skill prd"):
            generator.render(source, self.temp / "invalid")


if __name__ == "__main__":
    unittest.main()
