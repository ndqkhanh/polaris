"""Polaris brand — north-star deep blue + polar white."""
from __future__ import annotations

from harness_tui.theme import Theme
from harness_tui.themes import catppuccin_mocha

POLARIS_LOGO = r"""
       [bold #FACC15]✦[/]
      [bold #1E40AF]·[/] [bold #1E40AF]·[/]
   [bold #1E40AF]·[/]   [bold #FACC15]★[/]   [bold #1E40AF]·[/]      [dim]Polaris[/]
      [bold #1E40AF]·[/] [bold #1E40AF]·[/]
       [bold #1E40AF]·[/]
""".strip("\n")


def polaris_theme() -> Theme:
    return catppuccin_mocha().with_brand(
        name="polaris",
        primary="#60A5FA",
        primary_alt="#1E40AF",
        accent="#FACC15",
        ascii_logo=POLARIS_LOGO,
        spinner_frames=("✦", "✧", "✶", "✷"),
    )
