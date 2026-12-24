"""PinkPop OS — game-install OS layer built on Pop!_OS / COSMIC.

This package holds the pieces that turn the cure-oracle QPU backend into an
OS-level service:

pinkpop.service   systemd entry point (``python -m pinkpop.service``)
pinkpop.status    ``/api/v1/pinkpop/*`` — the MENTE / IBM indicators that the
                  panel widget and the tray applet read

The service listens on loopback only by default; widgets read the public
(VIEWER) status endpoint and never hold an API token.
"""

from __future__ import annotations

OS_NAME: str = "PinkPop OS"
VERSION: str = "cure-S1-r57"

# Theme: pink × QPU-circuit blue × gold
THEME_PINK: str = "#FF69B4"
THEME_QPU_BLUE: str = "#00c8c0"
THEME_GOLD: str = "#f5c518"

DEFAULT_HOST: str = "127.0.0.1"
DEFAULT_PORT: int = 8739

__all__ = [
    "OS_NAME",
    "VERSION",
    "THEME_PINK",
    "THEME_QPU_BLUE",
    "THEME_GOLD",
    "DEFAULT_HOST",
    "DEFAULT_PORT",
]
