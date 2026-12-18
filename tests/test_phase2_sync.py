#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise release verification and mirroring without a radio or network."""

from contextlib import ExitStack, redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


set_firmware = module("set_firmware")
COMMIT = "a" * 40
GIT_TIME = 1796770800


def firmware(board, variant, commit=COMMIT):
    version = (f"{commit[:8]}-p25p2" if variant == "p25-phase2" else
               f"bringup-{commit[:8]}" if board == "dm36" else f"2026.12.08-{commit[:8]}")
    name = f"rfoundry-{board}-{version}"
    image = f"{board}:{variant}:{commit}".encode()
    manifest = {
        "format": "rfoundry-release/1", "board": board, "variant": variant,
        "version": version, "git": commit[:8], "git_full": commit, "git_time": GIT_TIME,
        "features": "DMR,P25,P25_TRUNK" + (",P25_PHASE2" if variant == "p25-phase2" else ",M17"),
        "off": "DMR_REPLAY,M17" if variant == "p25-phase2" else "",
        "image": {"file": name + ".bin", "size": len(image), "sha256": sha256(image).hexdigest()},
        "ranges": [{"addr": "0xc000", "size": len(image)}],
        "codec": {"included": False, "windows": [{"addr": "0xf0000", "size": 65536}]},
    }
    return name + ".json", manifest, image


class DM32ImportTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.dest = self.root / "firmware/dm32"
        self.dest.mkdir(parents=True)
        (self.root / "data").mkdir()
        self.catalog = self.root / "data/releases.json"
        self.other = {"board": "dm36", "variant": "full", "version": "existing"}
        self.catalog.write_text(json.dumps({"releases": [self.other]}))
        self.source = self.root / "incoming"
        self.source.mkdir()
        self.stack.enter_context(patch.object(set_firmware, "ROOT", str(self.root)))
        self.stack.enter_context(patch.object(set_firmware, "DIR", str(self.dest)))
        self.stack.enter_context(patch.object(set_firmware, "stamp_pages", return_value=0))
        self.stack.enter_context(redirect_stdout(io.StringIO()))

    def write(self, release):
        filename, manifest, image = release
        (self.source / manifest["image"]["file"]).write_bytes(image)
        path = self.source / filename
        path.write_text(json.dumps(manifest))
        return path

    def test_imports_same_commit_phase2_suffix_and_keeps_other_board(self):
        full = self.write(firmware("dm32", "full"))
        phase2 = self.write(firmware("dm32", "p25-phase2"))
        set_firmware.main([phase2, full])
        rows = json.loads(self.catalog.read_text())["releases"]
        self.assertEqual([r["variant"] for r in rows[:2]], ["full", "p25-phase2"])
        self.assertNotEqual(rows[0]["version"], rows[1]["version"])
        self.assertEqual(rows[-1], self.other)
        for row in rows[:2]:
            self.assertEqual(sha256((self.root / row["image"]).read_bytes()).hexdigest(), row["sha256"])
            self.assertEqual(json.loads((self.root / row["manifest"]).read_text())["variant"], row["variant"])
        for line in (self.dest / "SHA256SUMS").read_text().splitlines():
            digest, filename = line.split()
            self.assertEqual(sha256((self.dest / filename).read_bytes()).hexdigest(), digest)

    def test_rejects_bad_phase2_before_replacing_existing_release(self):
        full = self.write(firmware("dm32", "full"))
        old = self.dest / "rfoundry-dm32-kept.bin"
        old.write_bytes(b"keep until every incoming variant is verified")
        before = self.catalog.read_bytes()
        for problem in ("board", "hash", "commit", "features", "version", "codec", "codec-overlap"):
            with self.subTest(problem=problem):
                filename, manifest, image = firmware("dm32", "p25-phase2", "b" * 40 if problem == "commit" else COMMIT)
                if problem == "board":
                    manifest["board"] = "dm36"
                elif problem == "hash":
                    image += b"damaged download"
                elif problem == "features":
                    manifest["features"] = "DMR,P25,P25_TRUNK"
                elif problem == "version":
                    manifest["version"] = "bbbbbbbb-p25p2"
                elif problem == "codec":
                    manifest["codec"]["included"] = True
                elif problem == "codec-overlap":
                    manifest["codec"]["windows"][0]["addr"] = "0xc000"
                phase2 = self.write((filename, manifest, image))
                with self.assertRaises(SystemExit):
                    set_firmware.main([full, phase2])
                self.assertTrue(old.is_file())
                self.assertEqual(self.catalog.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
