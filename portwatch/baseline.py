"""Baseline (referans anlık görüntü) kaydet ve yükle."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from .collect import Listener

FORMAT_VERSION = 1


def save(listeners: list[Listener], path: str) -> None:
    payload = {
        "version": FORMAT_VERSION,
        "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "listeners": [listener.as_dict() for listener in listeners],
    }
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def load(path: str) -> list[Listener]:
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    if payload.get("version") != FORMAT_VERSION:
        raise ValueError(f"desteklenmeyen baseline sürümü: {payload.get('version')!r}")

    return [
        Listener(
            port=int(item["port"]),
            address=item.get("address", ""),
            proto=item.get("proto", "tcp"),
            process=item.get("process", ""),
            pid=item.get("pid"),
        )
        for item in payload.get("listeners", [])
    ]
