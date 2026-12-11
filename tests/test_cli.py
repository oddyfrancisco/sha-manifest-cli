import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import manifest_cli


class CliTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        (self.root / 'notes.txt').write_text('ssh config draft\n', encoding='utf-8')

    def run_cli(self, argv: list[str]) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = manifest_cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_build_then_verify(self) -> None:
        manifest = self.root / 'manifest.txt'
        code, out, _ = self.run_cli(['build', str(self.root), '--out', str(manifest)])
        self.assertEqual(code, 0)
        self.assertIn('1 entries', out)
        code, out, _ = self.run_cli(['verify', str(self.root), '--manifest', str(manifest)])
        self.assertEqual(code, 0)
        self.assertIn('verified', out)

    def test_verify_reports_mismatch(self) -> None:
        manifest = self.root / 'manifest.txt'
        self.run_cli(['build', str(self.root), '--out', str(manifest)])
        (self.root / 'notes.txt').write_text('altered content!\n', encoding='utf-8')
        code, out, err = self.run_cli(['verify', str(self.root), '--manifest', str(manifest)])
        self.assertEqual(code, 1)
        self.assertIn('digest changed', out)
        self.assertIn('failed', err)
