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
from textual.errors import NoWidget
from textual.geometry import Region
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


def _nearest(
    current: Widget,
    candidates: list[Widget],
    direction: str,
    on_screen: Callable[[Widget], Region] = _on_screen,
) -> Widget | None:
    """The visible control closest to ``current`` in ``direction``.

    A terminal cell is about twice as tall as it is wide, so columns count half.
    Only controls mainly that way count (within 45 degrees): one a little to
    the right but far below isn't "right". Being off to the side counts
    double, so the control straight ahead wins. A container of ``current``,
    such as a scrolling screen that can take focus, is never a target: focus
    there shows no highlight, so the selection seems to vanish.
    """
    here = current.region
    cx, cy = here.x + here.width / 2, here.y + here.height / 2
    holders = set(current.ancestors)
    best: tuple[float, Widget] | None = None
    for widget in candidates:
        if widget is current or widget in holders:
            continue
        region = on_screen(widget)
        if not region.area:
            continue
        dx = (region.x + region.width / 2 - cx) / 2
        dy = region.y + region.height / 2 - cy
        ahead, aside = {
            "down": (dy, dx),
            "up": (-dy, dx),
            "right": (dx, dy),
            "left": (-dx, dy),
        }[direction]
        if ahead <= 0 or abs(aside) > ahead:
            continue
        score = ahead + 2 * abs(aside)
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
        chain = self.screen.focus_chain
        target = _nearest(current, chain, direction) if current.region.area else None
        if target is None and direction in ("up", "down") and current in chain:
            # the next control may be scrolled out of view: step to it without
            # wrapping around, and focusing it scrolls it into view
            index = chain.index(current) + (1 if direction == "down" else -1)
            target = chain[index] if 0 <= index < len(chain) else None
        if target is None:
            raise SkipAction()
        target.focus()
