# tests/integrations/build_openbb_cassettes.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Write the openbb provider's cassettes under tests/providers/cassettes/openbb/.

Run ``uv run --no-config python tests/integrations/build_openbb_cassettes.py``
after a change to the provider, its transport or the scripted OpenBB; the drift
test (test_openbb_cassettes.py) names this command when the files are out of
date. The scripted OpenBB answers, through the real openbb-core and the recorder
every other provider's cassettes come from, so no source is asked anything.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from openbb_support import CASSETTES, build_cassettes, prepared


def main() -> None:
    """Write one cassette per case, in a configuration of the script's own."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        root = Path(directory)
        os.environ["PYECONOMICS_CONFIG_DIR"] = str(root / "config")
        os.environ["PYECONOMICS_CACHE_DIR"] = str(root / "cache")
        with prepared(root):
            built = build_cassettes()
    CASSETTES.mkdir(parents=True, exist_ok=True)
    for name, document in built.items():
        (CASSETTES / f"{name}.json").write_bytes(document)
    sys.stdout.write(f"wrote {len(built)} cassettes to {CASSETTES}\n")


if __name__ == "__main__":
    main()
