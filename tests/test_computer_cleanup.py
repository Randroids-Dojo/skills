"""Synthetic local fixtures only; no accounts, real profiles or cleanup targets."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/computer-cleanup/scripts"
sys.path.insert(0, str(SCRIPTS))
import backup
import cleanup_config as config
import inventory


class Fixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="computer-cleanup-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def put(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")


class Profiles(Fixtures):
    def test_init_preserves_preferences_binding_and_enforces_ignores(self):
        root = self.root / "profile"
        root.mkdir()
        original = {"version": 1, "protected_apps": ["Chosen editor"]}
        self.put(root / "profile.json", original)
        (root / ".gitignore").write_text("machine-id\n!machine-id\ncustom/", encoding="utf-8")
        config.initialize(root, "desktop")
        self.assertEqual(json.loads((root / "profile.json").read_text()), original)
        once = (root / ".gitignore").read_text()
        self.assertIn("custom/", once)
        self.assertTrue(once.endswith(config.PRIVATE_IGNORE))
        config.initialize(root, "desktop")
        self.assertEqual((root / ".gitignore").read_text(), once)
        with self.assertRaises(config.ProfileError):
            config.initialize(root, "laptop")
        self.assertEqual((root / "machine-id").read_text().strip(), "desktop")
        if shutil.which("git"):
            subprocess.run(["git", "init", "--quiet", str(root)], check=True)
            result = subprocess.run(["git", "-C", str(root), "check-ignore", "machine-id", "resolved.local.json", "machines/desktop.local.json", "reports/receipt.json", "archives/data.zip"], capture_output=True, text=True, check=True)
            self.assertEqual(len(result.stdout.splitlines()), 5)

    def test_layers_preserve_protections_and_merge_destinations(self):
        root = self.root / "profile"
        self.put(root / "profile.json", {"version": 1, "protected_apps": ["Editor"], "protected_paths": ["${HOME}/Keep"], "backup_destinations": {"archive": {"provider": "google-drive", "location": "folder-id"}}, "default_backup_destination": "archive", "inactive_days": 90})
        self.put(root / "machines/desktop.json", {"platform": "windows", "workspace_roots": ["D:/Projects"], "protected_apps": ["Editor", "Game engine"], "backup_destinations": {"archive": {"account_hint": "personal"}}})
        self.put(root / "profile.local.json", {"inactive_days": 80})
        self.put(root / "machines/desktop.local.json", {"inactive_days": 70})
        result = config.resolve(root, "desktop", home="C:/Users/person", os_name="windows")
        self.assertEqual(result["protected_apps"], ["Editor", "Game engine"])
        self.assertEqual(result["protected_paths"], [r"C:\Users\person\Keep"])
        self.assertEqual(result["workspace_roots"], [r"D:\Projects"])
        self.assertEqual(result["inactive_days"], 70)
        self.assertEqual(result["backup_destinations"]["archive"]["account_hint"], "personal")
        with self.assertRaises(config.ProfileError):
            config.resolve(root, "desktop", home="/Users/person", os_name="macos")

    def test_mac_expansion_and_missing_profile_are_read_only(self):
        root = self.root / "not-created"
        result = config.resolve(root, "laptop", home="/Users/person", os_name="macos")
        self.assertFalse(root.exists())
        self.assertEqual(result["protected_apps"], [])
        self.assertEqual(config.expand_path("~/Projects/${MACHINE_ID}", "/Users/person", "laptop", "macos"), "/Users/person/Projects/laptop")
        for value in ("relative", "~someone/Projects", "${UNKNOWN}/Projects"):
            with self.assertRaises(config.ProfileError):
                config.expand_path(value, "/Users/person", "laptop", "macos")

    def test_schema_rejects_credentials_wrong_types_and_traversal(self):
        for value in ({"token": "do-not-print"}, {"inactive_days": True}, {"target_free_gib": float("nan")}, {"protected_apps": "Editor"}, {"version": True}, {"platform": []}):
            with self.assertRaises(config.ProfileError):
                config.validate_layer(value)
        for alias in ("../desktop", "UPPER", "desktop/../laptop"):
            with self.assertRaises(config.ProfileError):
                config.machine_alias(self.root, alias)
        for url in ("https://user:secret@example.invalid/archive", "https://example.invalid/?sig=secret", "https://[bad"):
            with self.assertRaises(config.ProfileError) as raised:
                config.validate_layer({"backup_destinations": {"backup": {"provider": "generic", "location": url}}})
            self.assertNotIn("secret", str(raised.exception))

    def test_profile_writes_refuse_source_and_nested_checkouts(self):
        with self.assertRaises(config.ProfileError):
            config.reject_skill_output(SCRIPTS / "private.json")
        other = self.root / "other-source"
        (other / ".git").mkdir(parents=True)
        for operation in (lambda: config.initialize(other / "private", "desktop"), lambda: config.config_write_directory(other / "private")):
            with self.assertRaises(config.ProfileError):
                operation()
        private = self.root / "private-repo"
        (private / ".git").mkdir(parents=True)
        config.initialize(private, "desktop")

    def test_linked_profile_is_not_read(self):
        self.put(self.root / "external.json", {"version": 1})
        root = self.root / "profile"
        root.mkdir()
        try:
            (root / "profile.json").symlink_to(self.root / "external.json")
        except OSError:
            self.skipTest("Symlink creation unavailable on this host")
        with self.assertRaises(config.ProfileError):
            config.resolve(root, "desktop")

    def test_save_bootstraps_ignored_state_without_printing_preferences(self):
        root = self.root / "new-profile"
        run = subprocess.run([sys.executable, str(SCRIPTS / "cleanup_config.py"), "--config-dir", str(root), "resolve", "--machine", "desktop", "--save"], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["saved"], "resolved.local.json")
        self.assertNotIn("backup_destinations", run.stdout)
        self.assertTrue((root / ".gitignore").read_text().endswith(config.PRIVATE_IGNORE))
        self.assertTrue((root / "resolved.local.json").is_file())


class Backups(Fixtures):
    def test_portable_names_reject_case_and_unicode_aliases(self):
        for first, second in (("A.zip", "a.zip"), ("caf\u00e9.zip", "cafe\u0301.zip")):
            with self.subTest(names=(first, second)):
                one = self.root / "one" / first
                two = self.root / "two" / second
                one.parent.mkdir(exist_ok=True)
                two.parent.mkdir(exist_ok=True)
                one.write_bytes(b"original one")
                two.write_bytes(b"original two")
                output = self.root / "invalid-manifest.json"
                with self.assertRaises(backup.BackupError):
                    backup.record([one, two], output)
                self.assertFalse(output.exists())
                self.put(output, {"version": 1, "artifacts": [backup.digest(one), backup.digest(two)], "assemblies": []})
                with self.assertRaises(backup.BackupError):
                    backup.load_manifest(output)
                output.unlink()
        distinct = self.root / "two" / "B.zip"
        distinct.write_bytes(b"different")
        output = self.root / "valid-manifest.json"
        backup.record([self.root / "one/A.zip", distinct], output)
        self.assertEqual(len(backup.load_manifest(output)["artifacts"]), 2)

    def parts(self, size=2 * 1024 * 1024 + 17):
        source = self.root / "archive.bin"
        source.write_bytes((bytes(range(256)) * (size // 256 + 1))[:size])
        backup.split(source, self.root / "parts", 1)
        downloaded = self.root / "downloaded"
        shutil.copytree(self.root / "parts", downloaded)
        return source, downloaded, backup.load_manifest(downloaded / "backup-manifest.json")

    def test_download_verify_and_assemble_roundtrip(self):
        source, downloaded, data = self.parts()
        self.assertEqual(backup.verify(data, downloaded), {"verified": True, "artifacts": 3, "assemblies": 1})
        output = self.root / "restored.bin"
        backup.assemble(data, downloaded, output)
        self.assertEqual(output.read_bytes(), source.read_bytes())

    def test_empty_and_exact_boundary_archives(self):
        for size in (0, 1024 * 1024):
            source = self.root / f"archive-{size}.bin"
            source.write_bytes(b"x" * size)
            folder = self.root / str(size)
            data = backup.split(source, folder, 1)
            self.assertEqual(len(data["artifacts"]), 1)
            output = self.root / f"restored-{size}.bin"
            backup.assemble(data, folder, output)
            self.assertEqual(output.read_bytes(), source.read_bytes())

    def test_same_size_corruption_blocks_assembly_and_preserves_source(self):
        source, downloaded, data = self.parts()
        original = source.read_bytes()
        part = downloaded / data["artifacts"][0]["name"]
        payload = bytearray(part.read_bytes())
        payload[0] ^= 1
        part.write_bytes(payload)
        with self.assertRaises(backup.BackupError):
            backup.verify(data, downloaded)
        output = self.root / "restored.bin"
        with self.assertRaises(backup.BackupError):
            backup.assemble(data, downloaded, output)
        self.assertFalse(output.exists())
        self.assertEqual(source.read_bytes(), original)

    def test_part_order_and_missing_parts_are_detected(self):
        _, downloaded, data = self.parts()
        altered = copy.deepcopy(data)
        altered["assemblies"][0]["parts"].reverse()
        with self.assertRaises(backup.BackupError):
            backup.verify(altered, downloaded)
        (downloaded / data["artifacts"][0]["name"]).unlink()
        with self.assertRaises(OSError):
            backup.verify(data, downloaded)

    def test_manifest_rejects_traversal_reserved_names_and_duplicate_parts(self):
        _, _, data = self.parts()
        for change in ("traversal", "duplicate", "reserved"):
            altered = copy.deepcopy(data)
            if change != "duplicate":
                altered["artifacts"][0]["name"] = "../outside" if change == "traversal" else "CON.bin"
            else:
                altered["assemblies"][0]["parts"].append(altered["assemblies"][0]["parts"][0])
            manifest = self.root / f"{change}.json"
            self.put(manifest, altered)
            with self.assertRaises(backup.BackupError):
                backup.load_manifest(manifest)

    def test_existing_outputs_are_never_clobbered(self):
        source, downloaded, data = self.parts()
        output = self.root / "existing.bin"
        output.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            backup.assemble(data, downloaded, output)
        self.assertEqual(output.read_bytes(), b"keep")
        manifest = self.root / "manifest.json"
        backup.record([source], manifest)
        original = manifest.read_bytes()
        with self.assertRaises(FileExistsError):
            backup.record([output], manifest)
        self.assertEqual(manifest.read_bytes(), original)
        with self.assertRaises(backup.BackupError):
            backup.record([], self.root / "empty.json")


class Inventory(Fixtures):
    def test_directory_open_or_iteration_error_does_not_drop_readable_siblings(self):
        for failure in ("open", "iteration"):
            with self.subTest(failure=failure):
                folder = self.root / failure
                good = folder / "good"
                bad = folder / "bad"
                good.mkdir(parents=True)
                bad.mkdir()
                (good / "keep").write_bytes(b"data")
                scandir = os.scandir

                def failing_scan(path):
                    if Path(path) == bad:
                        if failure == "open":
                            raise PermissionError("fixture directory inaccessible")
                        class BrokenIterator:
                            def __enter__(self):
                                return self
                            def __exit__(self, *args):
                                return False
                            def __iter__(self):
                                raise OSError("fixture iteration error")
                        return BrokenIterator()
                    if Path(path) == folder:
                        # Queue good first so LIFO visits the failing directory first.
                        with scandir(path) as entries:
                            ordered = sorted(entries, key=lambda entry: entry.name, reverse=True)
                        class OrderedEntries:
                            def __enter__(self):
                                return iter(ordered)
                            def __exit__(self, *args):
                                return False
                        return OrderedEntries()
                    return scandir(path)

                with mock.patch.object(inventory.os, "scandir", side_effect=failing_scan):
                    result = inventory.scan([folder])
                self.assertFalse(result["complete"])
                self.assertEqual(result["errors"], 1)
                self.assertEqual((result["files"], result["logical_bytes"]), (1, 4))

    def populate(self):
        folder = self.root / "scan"
        (folder / "child").mkdir(parents=True)
        (folder / "a").write_bytes(b"a" * 3)
        (folder / "child/b").write_bytes(b"b" * 7)
        return folder

    def test_ordinary_file_metadata_is_counted_on_both_platforms(self):
        result = inventory.scan([self.populate()])
        self.assertTrue(result["complete"])
        self.assertEqual((result["files"], result["logical_bytes"], result["unique_file_bytes"]), (2, 10, 10))
        self.assertEqual(result["skipped_mounts"], 0)

    def test_limit_reports_partial_without_changing_source(self):
        folder = self.populate()
        result = inventory.scan([folder], max_files=1)
        self.assertFalse(result["complete"])
        self.assertEqual(result["files"], 1)
        self.assertIn("stop_reason", result)
        self.assertEqual((folder / "child/b").read_bytes(), b"b" * 7)

    def test_overlap_bad_limits_and_non_directory_roots(self):
        folder = self.populate()
        with self.assertRaises(ValueError):
            inventory.scan([folder, folder / "child"])
        for args in ({"max_files": True}, {"max_seconds": float("nan")}, {"max_seconds": 0}):
            with self.assertRaises(ValueError):
                inventory.scan([folder], **args)
        result = inventory.scan([folder / "a"])
        self.assertFalse(result["complete"])
        self.assertEqual(result["errors"], 1)

    def test_hard_links_do_not_inflate_unique_estimate(self):
        folder = self.populate()
        try:
            os.link(folder / "a", folder / "hardlink")
        except OSError:
            self.skipTest("Hard links unavailable on this filesystem")
        result = inventory.scan([folder])
        self.assertEqual((result["logical_bytes"], result["unique_file_bytes"]), (13, 10))

    def test_symlink_targets_are_never_traversed(self):
        folder = self.populate()
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "private").write_bytes(b"untouched")
        try:
            (folder / "link").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Symlinks unavailable on this host")
        result = inventory.scan([folder])
        self.assertFalse(result["complete"])
        self.assertEqual((result["skipped_links"], result["files"]), (1, 2))
        self.assertEqual((outside / "private").read_bytes(), b"untouched")


if __name__ == "__main__":
    unittest.main()
