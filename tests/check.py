"""Offline egg and startup contract tests. No installation data required."""

import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from entrypoint import settings

EGG = json.loads((ROOT / "egg-openbhd.json").read_text())
ENV = {v["env_variable"]: v["default_value"] for v in EGG["variables"]}
ENV.update(STARTUP=EGG["startup"], SERVER_PORT="28492")


class EggTests(unittest.TestCase):
    def test_import(self):
        self.assertEqual(EGG["meta"]["version"], "PTDL_v2")
        self.assertEqual(len(EGG["docker_images"]), 1)
        self.assertEqual(EGG["config"]["stop"], "stop")
        self.assertEqual(json.loads(EGG["config"]["startup"])["done"], "Listening on 0.0.0.0:")
        for key in ("files", "logs"):
            self.assertEqual(json.loads(EGG["config"][key]), {})
        self.assertEqual(len(ENV), len(EGG["variables"]) + 2)
        for v in EGG["variables"]:
            self.assertRegex(v["env_variable"], "^OB_[A-Z]+$")
            self.assertTrue(v["rules"] and v["user_viewable"])
            self.assertIsInstance(v["default_value"], str)

    def test_install_twice(self):
        installer = EGG["scripts"]["installation"]
        self.assertRegex(installer["container"], r"@sha256:[0-9a-f]{64}$")
        with tempfile.TemporaryDirectory() as work:
            sentinel = Path(work) / "game" / "sample"
            for _ in range(2):
                script = installer["script"].replace("cd /mnt/server", "cd .")
                subprocess.run(["sh", "-ec", script], cwd=work, check=True)
                self.assertTrue(all((Path(work) / name).is_dir() for name in ("game", "state", "mods")))
                if sentinel.exists():
                    self.assertEqual(sentinel.read_bytes(), b"keep")
                sentinel.write_bytes(b"keep")

    def test_defaults(self):
        args = settings(ENV, ROOT)
        self.assertEqual((args.port, args.mode, args.players, args.mission), (28492, "coop", 2, "BH01"))
        self.assertFalse(args.revive)
        self.assertEqual(args.game, ROOT / "game")

    def test_rotation(self):
        args = settings(dict(ENV, OB_ROTATION="TDMM_01A,TDMM_01B", OB_MODE="tdm",
                             OB_PLAYERS="32", OB_BOTS="31", OB_RATE="125"), ROOT)
        self.assertEqual((args.mission, args.mode, args.players, args.bots, args.rate),
                         ("TDMM_01A", "tdm", 32, 31, 125))

    def test_bad_settings(self):
        for bad in (dict(STARTUP="shell"), dict(OB_REVIVE="enabled"), dict(OB_RATE="high"),
                    dict(SERVER_PORT=""), dict(SERVER_PORT="80"), dict(SERVER_PORT="65536")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                settings(dict(ENV, **bad), ROOT)

    def test_workflow_pins(self):
        for path in (ROOT / ".github/workflows").glob("*.yml"):
            text = path.read_text()
            self.assertNotIn("pull_request_target", text)
            self.assertIn("concurrency:", text)
            for action in re.findall(r"uses: (\S+)", text):
                self.assertRegex(action, "@[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
