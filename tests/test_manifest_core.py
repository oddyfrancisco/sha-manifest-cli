import tempfile
import unittest
from pathlib import Path

from manifest_core import (
    ManifestError,
    build_entries,
    hash_file,
    parse_manifest,
    render_manifest,
    verify_entries,
)


class ManifestTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def write(self, name: str, data: bytes) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path


class HashFileTest(ManifestTestCase):
    def test_empty_file_digest(self) -> None:
        path = self.write('empty.txt', b'')
        digest, size = hash_file(path)
        self.assertEqual(size, 0)
        self.assertEqual(
            digest,
            'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
        )


class BuildEntriesTest(ManifestTestCase):
    def test_entries_are_sorted_and_relative(self) -> None:
        self.write('b.txt', b'two')
        self.write('nested/a.txt', b'one')
        entries = build_entries(self.root)
        self.assertEqual([entry.path for entry in entries], ['b.txt', 'nested/a.txt'])

    def test_missing_directory_raises(self) -> None:
        with self.assertRaises(ManifestError):
            build_entries(self.root / 'nope')


class RoundTripTest(ManifestTestCase):
    def test_render_and_parse_round_trip(self) -> None:
        self.write('a.txt', b'alpha')
        text = render_manifest(build_entries(self.root))
        entries = parse_manifest(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].path, 'a.txt')

    def test_parse_rejects_short_line(self) -> None:
        with self.assertRaises(ManifestError):
            parse_manifest('only-one-field\n')


class VerifyTest(ManifestTestCase):
    def test_verify_detects_size_change(self) -> None:
        path = self.write('a.txt', b'alpha')
        entries = build_entries(self.root)
        path.write_bytes(b'beta')
        problems = verify_entries(self.root, entries)
        self.assertEqual([problem.reason for problem in problems], ['size changed'])

    def test_verify_detects_missing_file(self) -> None:
        path = self.write('a.txt', b'alpha')
        entries = build_entries(self.root)
        path.unlink()
        problems = verify_entries(self.root, entries)
        self.assertEqual([problem.reason for problem in problems], ['missing'])

    def test_verify_clean_tree(self) -> None:
        self.write('a.txt', b'alpha')
        entries = build_entries(self.root)
        self.assertEqual(verify_entries(self.root, entries), [])
