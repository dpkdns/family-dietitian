"""Unit tests for scripts/config.py and scripts/init_family.py."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import config  # noqa: E402
import init_family  # noqa: E402


class TestConfigResolution(unittest.TestCase):
    def test_explicit_beats_env_and_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = base / "config.json"
            cfg.write_text(json.dumps({"data_dir": str(base / "saved")}), encoding="utf-8")
            with mock.patch.dict(os.environ, {config.DATA_DIR_ENV: str(base / "env")}):
                resolved = config.resolve_data_dir(
                    base / "explicit",
                    config_path=cfg,
                    repo_root=base / "repo",
                    default_dir=base / "default",
                )
            self.assertEqual(resolved, (base / "explicit").resolve())

    def test_env_beats_saved_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = base / "config.json"
            cfg.write_text(json.dumps({"data_dir": str(base / "saved")}), encoding="utf-8")
            with mock.patch.dict(os.environ, {config.DATA_DIR_ENV: str(base / "env")}):
                resolved = config.resolve_data_dir(
                    config_path=cfg,
                    repo_root=base / "repo",
                    default_dir=base / "default",
                )
            self.assertEqual(resolved, (base / "env").resolve())

    def test_saved_config_beats_repo_and_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = base / "config.json"
            repo = base / "repo"
            (repo / "data").mkdir(parents=True)
            (repo / "data" / "family_profile.md").write_text("# profile\n", encoding="utf-8")
            saved = config.save_data_dir(base / "custom", config_path=cfg)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(config.DATA_DIR_ENV, None)
                resolved = config.resolve_data_dir(
                    config_path=cfg,
                    repo_root=repo,
                    default_dir=base / "default",
                )
            self.assertEqual(resolved, saved)

    def test_falls_back_to_existing_repo_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            (repo / "data").mkdir(parents=True)
            (repo / "data" / "family_profile.md").write_text("# profile\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(config.DATA_DIR_ENV, None)
                resolved = config.resolve_data_dir(
                    config_path=base / "missing.json",
                    repo_root=repo,
                    default_dir=base / "default",
                )
            self.assertEqual(resolved, repo.resolve())

    def test_defaults_to_default_dir_when_fresh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(config.DATA_DIR_ENV, None)
                resolved = config.resolve_data_dir(
                    config_path=base / "missing.json",
                    repo_root=base / "empty-repo",
                    default_dir=base / "default",
                )
            self.assertEqual(resolved, (base / "default").resolve())

    def test_save_preserves_existing_keys(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = base / "config.json"
            cfg.write_text(json.dumps({"other": 123}), encoding="utf-8")
            config.save_data_dir(base / "data", config_path=cfg)
            payload = json.loads(cfg.read_text(encoding="utf-8"))
            self.assertEqual(payload["other"], 123)
            self.assertEqual(payload["data_dir"], str((base / "data").resolve()))

    def test_invalid_json_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "config.json"
            cfg.write_text("{broken", encoding="utf-8")
            with self.assertRaises(ValueError):
                config.load_saved_data_dir(cfg)

    def test_initialize_data_dir_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "household"
            created, skipped = init_family.initialize_data_dir(target)
            self.assertEqual(len(created), 4)
            self.assertEqual(skipped, [])
            self.assertTrue((target / "data" / "family_profile.md").exists())
            self.assertTrue((target / "logs" / "food_log.csv").exists())
            self.assertTrue((target / "plans").is_dir())
            self.assertTrue((target / "exports").is_dir())

            created2, skipped2 = init_family.initialize_data_dir(target)
            self.assertEqual(created2, [])
            self.assertEqual(len(skipped2), 4)


if __name__ == "__main__":
    unittest.main()
