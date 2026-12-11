"""Dinleyici listelerini karşılaştır."""

from __future__ import annotations

from dataclasses import dataclass

from .collect import Listener


@dataclass
class Change:
    """İki anlık görüntü arasındaki fark."""

    opened: list[Listener]
    closed: list[Listener]
    unchanged: int

    @property
    def any(self) -> bool:
        return bool(self.opened or self.closed)


def diff(before: list[Listener], after: list[Listener]) -> Change:
    """Önce/sonra listelerini anahtarlarına göre karşılaştır."""
    before_map = {listener.key(): listener for listener in before}
    after_map = {listener.key(): listener for listener in after}

    opened = [after_map[key] for key in sorted(after_map.keys() - before_map.keys())]
    closed = [before_map[key] for key in sorted(before_map.keys() - after_map.keys())]

    opened.sort(key=lambda item: (item.port, item.address))
    closed.sort(key=lambda item: (item.port, item.address))
    return Change(opened=opened, closed=closed, unchanged=len(before_map.keys() & after_map.keys()))
