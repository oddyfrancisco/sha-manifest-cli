'''Build and verify SHA-256 manifests for directory transfers.'''

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Sequence

CHUNK_SIZE = 256 * 1024
MANIFEST_HEADER = '# sha256 manifest v1'
FIELD_SEP = '  '
HEX_DIGITS = '0123456789abcdef'


class ManifestError(Exception):
    '''Raised when a manifest cannot be parsed or a directory is missing.'''


@dataclass(frozen=True)
class Entry:
    '''One manifest row: digest, byte size and relative path.'''

    digest: str
    size: int
    path: str

    def render(self) -> str:
        return f'{self.digest}{FIELD_SEP}{self.size}{FIELD_SEP}{self.path}'


@dataclass(frozen=True)
class Problem:
    '''A single verification failure for one manifest entry.'''

    path: str
    reason: str


def hash_file(path: Path, chunk_size: int = CHUNK_SIZE) -> tuple[str, int]:
    '''Return the SHA-256 hex digest and byte size of one file.'''
    digest = hashlib.sha256()
    total = 0
    with path.open('rb') as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
    return digest.hexdigest(), total


def iter_files(root: Path) -> Iterator[Path]:
    '''Yield regular files below root in a stable sorted order.'''
    for path in sorted(root.rglob('*')):
        if path.is_symlink() or not path.is_file():
            continue
        yield path


def build_entries(root: Path) -> list[Entry]:
    '''Hash every regular file below root into manifest entries.'''
    root = root.resolve()
    if not root.is_dir():
        raise ManifestError(f'not a directory: {root}')
    entries = []
    for path in iter_files(root):
        digest, size = hash_file(path)
        entries.append(Entry(digest, size, path.relative_to(root).as_posix()))
    entries.sort(key=lambda entry: entry.path)
    return entries


def render_manifest(entries: Iterable[Entry]) -> str:
    '''Render entries as text with a header line and a trailing newline.'''
    lines = [MANIFEST_HEADER]
    lines.extend(entry.render() for entry in entries)
    return '\n'.join(lines) + '\n'


def parse_manifest(text: str) -> list[Entry]:
    '''Parse manifest text, skipping blank lines and comment lines.'''
    entries = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split(FIELD_SEP, 2)
        if len(parts) != 3:
            raise ManifestError(f'line {number}: expected digest, size and path')
        digest, size_text, path = parts
        lowered = digest.lower()
        if len(lowered) != 64 or any(ch not in HEX_DIGITS for ch in lowered):
            raise ManifestError(f'line {number}: digest is not a sha256 hex value')
        try:
            size = int(size_text)
        except ValueError as exc:
            raise ManifestError(f'line {number}: size is not an integer') from exc
        if size < 0:
            raise ManifestError(f'line {number}: size must not be negative')
        entries.append(Entry(lowered, size, path))
    return entries


def verify_entries(root: Path, entries: Sequence[Entry]) -> list[Problem]:
    '''Compare a manifest against the files currently on disk.'''
    root = root.resolve()
    problems: list[Problem] = []
    for entry in entries:
        target = root / entry.path
        if not target.is_file():
            problems.append(Problem(entry.path, 'missing'))
            continue
        digest, size = hash_file(target)
        if size != entry.size:
            problems.append(Problem(entry.path, 'size changed'))
            continue
        if digest != entry.digest:
            problems.append(Problem(entry.path, 'digest changed'))
    return problems
