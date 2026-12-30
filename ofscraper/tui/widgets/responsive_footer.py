"""Responsive Textual Footer that compacts on narrow terminals."""

from __future__ import annotations

from textual.events import Resize
from textual.widgets import Footer

COMPACT_FOOTER_WIDTH = 100
HIDE_PALETTE_WIDTH = 80


class ResponsiveFooter(Footer):
    """A :class:`~textual.widgets.Footer` that switches to compact mode on
    narrow terminals and hides only the right-pinned ``^p palette`` hint on
    ultra-narrow widths so it never overlaps the last shortcut."""

    def on_mount(self) -> None:
        width = self.size.width or (self.app.size.width if self.app else 0)
        self._sync_width(width)

    def on_resize(self, event: Resize) -> None:
        self._sync_width(event.size.width)

    def _sync_width(self, width: int) -> None:
        if width <= 0:
            return
        self.compact = width < COMPACT_FOOTER_WIDTH
        want_palette = width >= HIDE_PALETTE_WIDTH
        if want_palette != self.show_command_palette:
            self.show_command_palette = want_palette
            if self.is_mounted:
                self.refresh(recompose=True)
