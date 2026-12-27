import unittest

from manifest_core import ManifestError, parse_manifest


class ParseGuardTest(unittest.TestCase):
    def test_rejects_non_hex_digest(self) -> None:
        line = 'z' * 64 + '  4  a.txt'
        with self.assertRaises(ManifestError):
            parse_manifest(line + '\n')

    def test_rejects_negative_size(self) -> None:
        digest = 'a' * 64
        with self.assertRaises(ManifestError):
            parse_manifest(f'{digest}  -1  a.txt\n')

    def test_ignores_blank_and_comment_lines(self) -> None:
        digest = 'a' * 64
        text = f'# header\n\n{digest}  2  a.txt\n'
        entries = parse_manifest(text)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].size, 2)
