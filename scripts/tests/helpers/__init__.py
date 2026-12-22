"""What the tests share, importable from any test folder as `helpers.*`.

- media:                  test videos and photos with chosen metadata
- file_times:             setting birth times, and what a correction would change
- processes:              the exiftool processes a test run left behind
- pipeline:               running media-pipeline as the app does
- pipeline_schema:        checking pipeline events against the schema
- metadata_call_counter:  a stand-in exiftool that logs each call (run, not imported)
"""

import os
from pathlib import Path

import pytest

# scripts/, the folder every command, lib/ and media-profiles.yaml are found from.
SCRIPT_DIR = Path(__file__).resolve().parents[2]

# For tests that force a failure by making a file unreadable or a folder read-only,
# which root ignores.
needs_file_permissions = pytest.mark.skipif(
    os.getuid() == 0, reason="root bypasses filesystem permissions")
