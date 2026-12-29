"""Arrow keys move between controls, as Tab does, in every OF-Scraper TUI.

Textual moves focus only with Tab. Arrow keys here go to the nearest control
in that direction on screen. A control that uses an arrow itself keeps it: a
text box keeps left and right for its cursor, and lists, tables, dropdowns and
tabs keep all four.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import ClassVar

from textual.actions import SkipAction
from textual.app import App
from textual.binding import Binding, BindingType
from textual.containers import ScrollableContainer
from textual.errors import NoWidget
from textual.geometry import Region
from textual.scroll_view import ScrollView
from textual.widget import Widget

_ARROWS = ("up", "down", "left", "right")


def _can_scroll(widget: Widget, key: str) -> bool:
    if key in ("up", "down"):
        return widget.max_scroll_y > 0
    return widget.max_scroll_x > 0


def _uses_key(widget: Widget, key: str) -> bool:
    """Whether ``widget``'s own class binds ``key`` (its containers don't count).

    Every scrollable widget, a one-line text box included, inherits scroll
    bindings for all four arrows; those count only if it can scroll that way.
    """
    for cls in type(widget).__mro__:
        for binding in cls.__dict__.get("BINDINGS", ()):
            keys, action = (binding.key, binding.action) if isinstance(binding, Binding) else binding[:2]
            if key not in (part.strip() for part in keys.split(",")):
                continue
            if not action.startswith("scroll_") or _can_scroll(widget, key):
                return True
    return False


def _on_screen(widget: Widget) -> Region:
    """The part of ``widget`` that's on screen: a control scrolled out of its
    container still has a region, which can lie over other controls."""
    try:
        return widget.screen.find_widget(widget).visible_region
    except NoWidget:
        return Region()


def _is_target(widget: Widget) -> bool:
    """A scroll area takes focus only to scroll with the arrows: one with
    nothing to scroll shows no highlight, so the selection seems to vanish."""
    # a text box or list is a ScrollView too, and is always a target
    if isinstance(widget, ScrollableContainer) and not isinstance(widget, ScrollView):
        return bool(widget.max_scroll_x or widget.max_scroll_y)
    return True


def _gap(start: int, end: int, other_start: int, other_end: int) -> int:
    """Cells between the ranges [start, end) and [other_start, other_end); 0 if they overlap."""
    return max(other_start - end, start - other_end, 0)


def _nearest(
    current: Widget,
    candidates: list[Widget],
    direction: str,
    on_screen: Callable[[Widget], Region] = _on_screen,
) -> Widget | None:
    """The visible control nearest to ``current`` in ``direction``.

    Measured between edges, not centers, so a wide tab bar or panel is judged
    by where it is, not by its middle. Only a control wholly past the current
    one's edge counts: for "right", one that starts at or after its right
    edge. The score is the gap ahead plus double the gap to the side (0 when
    they share rows or columns), then how far apart their middles are.
    A terminal cell is about twice as tall as it is wide, so columns count half.

    A container of ``current``, such as a scrolling screen that can take
    focus, is never a target, nor is a scroll area with nothing to scroll.
    """
    here = current.region
    holders = set(current.ancestors)
    best: tuple[tuple[float, float], Widget] | None = None
    for widget in candidates:
        if widget is current or widget in holders or not _is_target(widget):
            continue
        region = on_screen(widget)
        if not region.area:
            continue
        across_x = _gap(here.x, here.right, region.x, region.right) / 2
        across_y = _gap(here.y, here.bottom, region.y, region.bottom)
        if direction == "right" and region.x >= here.right:
            ahead, aside = (region.x - here.right) / 2, across_y
        elif direction == "left" and region.right <= here.x:
            ahead, aside = (here.x - region.right) / 2, across_y
        elif direction == "down" and region.y >= here.bottom:
            ahead, aside = region.y - here.bottom, across_x
        elif direction == "up" and region.bottom <= here.y:
            ahead, aside = here.y - region.bottom, across_x
        else:
            continue
        middles = abs(region.center[0] - here.center[0]) / 2 + abs(region.center[1] - here.center[1])
        score = (ahead + 2 * aside, middles)
        if best is None or score < best[0]:
            best = (score, widget)
    return best[1] if best else None

class ArrowKeysApp(App):
    """List this before ``App`` in an OF-Scraper app's bases."""

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding(key, f"arrow_focus('{key}')", show=False, priority=True) for key in _ARROWS
    ]

    def action_arrow_focus(self, direction: str) -> None:
        current = self.focused
        # the control uses this arrow itself, or there is nothing to move from;
        # SkipAction hands the key on as if this binding weren't there
        if current is None or _uses_key(current, direction):
            raise SkipAction()
        chain = [w for w in self.screen.focus_chain if w is current or _is_target(w)]
        target = _nearest(current, chain, direction) if current.region.area else None
        if target is None and direction in ("up", "down") and current in chain:
            # the next control may be scrolled out of view: step to it without
            # wrapping around, and focusing it scrolls it into view
            index = chain.index(current) + (1 if direction == "down" else -1)
            target = chain[index] if 0 <= index < len(chain) else None
        if target is None:
            raise SkipAction()
        target.focus()
