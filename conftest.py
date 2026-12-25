# conftest.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Load test isolation for tests, source doctests and documentation alike."""

pytest_plugins = ["isolation_plugin"]

# OpenBB loads this module (its entry point); importing it imports OpenBB, which
# reads the home directory of whoever runs the tests. tests/integrations/ loads
# it inside a home of its own.
collect_ignore = ["src/pyeconomics/integrations/openbb/router.py"]
