import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import release  # noqa: E402

NOW = datetime(2026, 1, 31, tzinfo=timezone.utc)


def item(tag, day=1, **extra):
    return {"tag_name": tag, "draft": False, "prerelease": False, "published_at": f"2026-01-{day:02}T00:00:00Z", **extra}


class Newest(unittest.TestCase):
    def test_compares_numbers_not_text(self):
        self.assertEqual(release.newest([item("v1.9.0"), item("v1.10.0")], set(), 0, NOW), "v1.10.0")

    def test_skips_new_blocked_and_unstable_releases(self):
        releases = [
            item("v1.0.0"),
            item("v1.1.0"),
            item("v1.2.0", day=30),
            item("v1.3.0", prerelease=True),
            item("v1.4.0", draft=True),
            item("nightly"),
        ]
        self.assertEqual(release.newest(releases, {"v1.1.0"}, 2, NOW), "v1.0.0")

    def test_nothing_eligible(self):
        self.assertIsNone(release.newest([], set(), 0, NOW))


class Plan(unittest.TestCase):
    def test_new_release_goes_to_both(self):
        self.assertEqual(release.plan("v1.1.0", "v1.0.0", "v1.0.0", set()), ("v1.1.0", True, True))

    def test_live_catches_up_with_test(self):
        self.assertEqual(release.plan("v1.1.0", "v1.1.0", "v1.0.0", set()), ("v1.1.0", False, True))

    def test_up_to_date(self):
        self.assertEqual(release.plan("v1.1.0", "v1.1.0", "v1.1.0", set()), ("v1.1.0", False, False))

    def test_never_downgrades(self):
        self.assertEqual(release.plan("v1.0.0", "v1.1.0", "v1.1.0", set()), ("v1.1.0", False, False))

    def test_release_blocked_on_live_is_not_retried(self):
        self.assertEqual(release.plan("v1.0.0", "v1.1.0", "v1.0.0", {"v1.1.0"}), ("v1.1.0", False, False))


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        path = release.release_file(self.root, "test")
        path.parent.mkdir(parents=True)
        path.write_text(f"---\n# note\nzammad_release: v1.0.0\nzammad_release_sha256: {'a' * 64}\n", encoding="utf-8")

    def test_set_keeps_comments(self):
        release.write_release(self.root, "test", "v1.1.0", "b" * 64)
        self.assertEqual(release.read_release(self.root, "test"), ("v1.1.0", "b" * 64))
        self.assertIn("# note", release.release_file(self.root, "test").read_text(encoding="utf-8"))

    def test_set_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            release.write_release(self.root, "test", "v1.1.0; rm", "b" * 64)
        with self.assertRaises(ValueError):
            release.write_release(self.root, "test", "v1.1.0", "xyz")

    def test_block_is_idempotent(self):
        release.block(self.root, "v1.1.0")
        release.block(self.root, "v1.1.0")
        self.assertEqual(release.read_blocked(self.root), {"v1.1.0"})


if __name__ == "__main__":
    unittest.main()
