# src/pyeconomics/integrations/__init__.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Pyeconomics inside other programs (ADR-0014 decision 18).

Each subpackage is loaded by the program it is written for, never by
pyeconomics: nothing here is imported by ``import pyeconomics`` or by any of its
surfaces. A model still runs only through :func:`pyeconomics.surfaces.invoke`.
"""

from __future__ import annotations

__all__: list[str] = []
