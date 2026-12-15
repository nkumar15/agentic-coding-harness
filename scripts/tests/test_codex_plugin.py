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
    "generate_codex_plugin", ROOT / "scripts/generate-codex-plugin.py"
)
generator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generator)
CANONICAL = ROOT / "package/.agents"


class CodexPluginTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.rendered = self.temp / "rendered"
        generator.render(ROOT, self.rendered)
        self.plugin = self.rendered / generator.PLUGIN_PATH

    def test_marketplace_resolves_to_the_versioned_manifest(self):
        catalog = json.loads((self.rendered / generator.MARKETPLACE_PATH).read_text())
        manifest = json.loads((self.plugin / "plugin.json").read_text())
        entry = catalog["plugins"][0]
        self.assertEqual(entry["name"], manifest["name"])
        self.assertEqual(catalog["name"], manifest["name"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        location = (self.rendered / entry["source"]["path"]).resolve()
        self.assertEqual(location, self.plugin)
        self.assertTrue(location.is_relative_to(self.rendered))
        self.assertFalse((ROOT / "package" / generator.MARKETPLACE_PATH).exists())
        self.assertFalse((ROOT / "package" / generator.PLUGIN_PATH).exists())

    def test_required_workflows_roles_and_resources_match_canonical_content(self):
        resources = self.plugin / "resources"
        processes = (
            "feature.yaml", "bug.yaml", "chore.yaml", "docs.yaml", "gates.yaml",
            "config.yaml", "provider.local.yaml", "provider.github.yaml",
        )
        for name in processes:
            self.assertTrue((resources / "process" / name).is_file(), name)

        for relative in files_under(resources):
            with self.subTest(resource=relative):
                self.assertEqual(
                    (resources / relative).read_bytes(), (CANONICAL / relative).read_bytes()
                )

        for name in processes:
            process = (resources / "process" / name).read_text(encoding="utf-8")
            for role in re.findall(r"^\s+(?:agent|on_fail):\s+([\w-]+)", process, re.MULTILINE):
                self.assertTrue((resources / "roles" / f"{role}.md").is_file(), role)
                self.assertTrue(
                    (resources / "adapters/codex" / f"{role}.yaml").is_file(), role
                )

        self.assertTrue((resources / "rules/project-conventions-template.md").is_file())
        self.assertTrue((resources / "skills/application-verification/SKILL.md").is_file())
        self.assertFalse((resources / "rules/project-conventions.md").exists())
        self.assertFalse((resources / "MAINTAINER-CONVENTIONS.md").exists())
        self.assertTrue((self.plugin / "skills/setup/SKILL.md").is_file())
        canonical_skill = (CANONICAL / "skills/orchestrate/SKILL.md").read_text()
        front_matter, _, body = canonical_skill.partition("\n---\n")
        packaged_skill = (self.plugin / "skills/orchestrate/SKILL.md").read_text()
        self.assertTrue(packaged_skill.startswith(front_matter + "\n---\n"))
        self.assertTrue(packaged_skill.endswith(body.lstrip()))
        self.assertIn("Runtime paths for the installed Codex plugin", packaged_skill)

    def test_detects_missing_changed_and_unexpected_generated_files(self):
        second = self.temp / "second"
        generator.render(ROOT, second)
        self.assertEqual(
            stale_paths(self.rendered, second, generator.MARKETPLACE_PATH, generator.PLUGIN_PATH),
            [],
        )

        plugin = second / generator.PLUGIN_PATH
        (plugin / "skills/setup/SKILL.md").unlink()
        (plugin / "plugin.json").write_text("{}")
        (plugin / "obsolete.txt").touch()
        self.assertEqual(
            set(stale_paths(
                self.rendered, second, generator.MARKETPLACE_PATH, generator.PLUGIN_PATH,
            )),
            {generator.PLUGIN_PATH / name for name in (
                "skills/setup/SKILL.md", "plugin.json", "obsolete.txt",
            )},
        )

    def test_rejects_a_marketplace_entry_outside_the_published_tree(self):
        source = self.temp / "source/package/.agents/adapters/codex-plugin"
        shutil.copytree(CANONICAL / "adapters/codex-plugin", source)
        catalog_path = source / "marketplace.json"
        catalog = json.loads(catalog_path.read_text())
        catalog["plugins"][0]["source"]["path"] = "./../other-plugin"
        catalog_path.write_text(json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, "expected the local plugin"):
            generator.render(self.temp / "source", self.temp / "invalid")


if __name__ == "__main__":
    unittest.main()
