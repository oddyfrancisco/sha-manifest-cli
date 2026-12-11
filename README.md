# sha-manifest-cli

Build and verify a SHA-256 manifest of a directory before and after a transfer.
Files are hashed in sorted order, so the same tree always produces the same
manifest text.

python manifest_cli.py build src/ --out manifest.txt

Check the received copy against that manifest:

python manifest_cli.py verify src/ --manifest manifest.txt

Exit codes: 0 when every entry matched, 1 when a file changed or vanished,
2 when the manifest or the arguments could not be used.

Run the tests with:

python -m unittest discover -s tests
