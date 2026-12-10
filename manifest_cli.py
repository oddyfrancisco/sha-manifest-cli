'''Command line entry point for the SHA-256 manifest tool.'''

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from manifest_core import (
    ManifestError,
    build_entries,
    parse_manifest,
    render_manifest,
    verify_entries,
)

EXIT_OK = 0
EXIT_MISMATCH = 1
EXIT_USAGE = 2


def build_command(args: argparse.Namespace) -> int:
    '''Hash a directory and write the manifest to a file or stdout.'''
    try:
        entries = build_entries(Path(args.directory))
    except (ManifestError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return EXIT_USAGE
    text = render_manifest(entries)
    if args.out == '-':
        sys.stdout.write(text)
        return EXIT_OK
    try:
        Path(args.out).write_text(text, encoding='utf-8')
    except OSError as exc:
        print(f'error: {exc}', file=sys.stderr)
        return EXIT_USAGE
    print(f'wrote {len(entries)} entries to {args.out}')
    return EXIT_OK


def verify_command(args: argparse.Namespace) -> int:
    '''Check a directory against a stored manifest.'''
    try:
        text = Path(args.manifest).read_text(encoding='utf-8')
        entries = parse_manifest(text)
    except (OSError, ManifestError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return EXIT_USAGE
    problems = verify_entries(Path(args.directory), entries)
    for problem in problems:
        print(f'{problem.path}: {problem.reason}')
    if problems:
        print(f'{len(problems)} of {len(entries)} entries failed', file=sys.stderr)
        return EXIT_MISMATCH
    print(f'all {len(entries)} entries verified')
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    '''Create the argument parser with the build and verify subcommands.'''
    parser = argparse.ArgumentParser(
        prog='manifest',
        description='Build or verify a SHA-256 manifest of a directory.',
    )
    subparsers = parser.add_subparsers(dest='command', required=True)

    build = subparsers.add_parser('build', help='hash a directory into a manifest')
    build.add_argument('directory', help='directory to hash')
    build.add_argument('--out', default='-', help='manifest path, or - for stdout')
    build.set_defaults(handler=build_command)

    verify = subparsers.add_parser('verify', help='check a directory against a manifest')
    verify.add_argument('directory', help='directory to check')
    verify.add_argument('--manifest', default='manifest.txt', help='manifest file to read')
    verify.set_defaults(handler=verify_command)
    return parser


def main(argv: list[str] | None = None) -> int:
    '''Run the requested subcommand and return its exit code.'''
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.handler(args)


if __name__ == '__main__':
    raise SystemExit(main())
