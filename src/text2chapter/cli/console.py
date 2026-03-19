"""Rich console singleton and shared formatting utilities."""

from __future__ import annotations

from rich.console import Console
from rich.theme import Theme

custom_theme = Theme({
    "info": "cyan",
    "success": "green",
    "warning": "yellow",
    "error": "red bold",
    "stage": "magenta bold",
    "cost": "yellow",
})

console = Console(theme=custom_theme)
