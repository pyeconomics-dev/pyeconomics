# src/pyeconomics/integrations/openbb/__init__.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Pyeconomics models as an OpenBB extension: ``obb.pyeconomics``.

OpenBB finds :mod:`~pyeconomics.integrations.openbb.router` through the
``openbb_core_extension`` entry point pyeconomics declares, and loads it when
OpenBB itself is loaded; :mod:`~pyeconomics.integrations.openbb.commands` holds
what each command answers and imports nothing of OpenBB. ``docs/data/openbb.md``
shows the commands in use.
"""

from __future__ import annotations

__all__: list[str] = []
