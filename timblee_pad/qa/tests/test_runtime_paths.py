#!/usr/bin/env python3
"""Regression tests for Timblee Pad runtime and preference paths."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from timblee_pad.runtime_paths import RuntimePaths


class RuntimePathsTests(unittest.TestCase):
    def test_linux_paths_and_sheepy_preference_import(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "timblee_pad").mkdir()
            home = root / "home"
            with (
                patch.object(sys, "platform", "linux"),
                patch.object(Path, "home", return_value=home),
                patch.dict(os.environ, {}, clear=True),
            ):
                paths = RuntimePaths.detect(root / "main.py")
                legacy = paths.legacy_config_paths
            self.assertEqual(paths.package_root, root / "timblee_pad")
            self.assertEqual(paths.icon_path, root / "timblee_pad/assets/icons/timbleepad.png")
            self.assertEqual(
                paths.config_path,
                home / ".config/brunonlinespace/timbleepad/timbleepad.json",
            )
            self.assertEqual(
                legacy,
                (home / ".config/brunonlinespace/sheepypad/sheepypad.json",),
            )

    def test_windows_paths_and_sheepy_preference_import(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "timblee_pad").mkdir()
            appdata = root / "AppData/Roaming"
            with (
                patch.object(sys, "platform", "win32"),
                patch.dict(os.environ, {"APPDATA": str(appdata)}, clear=True),
            ):
                paths = RuntimePaths.detect(root / "main.py")
                legacy = paths.legacy_config_paths
            self.assertEqual(
                paths.config_path,
                appdata / "brunonlinespace/TimbleePad/timbleepad.json",
            )
            self.assertEqual(
                legacy,
                (appdata / "brunonlinespace/SheepyPad/sheepypad.json",),
            )



if __name__ == "__main__":
    unittest.main()
