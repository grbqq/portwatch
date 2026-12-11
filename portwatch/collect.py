"""Dinlenen portları topla ve ayrıştır.

İki kaynak desteklenir:
  * lsof    (macOS/Linux) — süreç adı ve PID de bilgisi verir
  * netstat (macOS/Linux) — lsof yoksa yedek plan

Burada ağ taraması YAPILMAZ; sadece yerel sistemin dinlediği portlar okunur.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class Listener:
    """Dinlenen tek bir soket."""

    port: int
    address: str = ""
    proto: str = "tcp"
    process: str = ""
    pid: int | None = None

    def key(self) -> tuple:
        """Kimlik: aynı portu aynı adreste iki kez saymamak için."""
        return (self.proto, self.port, self.address)

    def as_dict(self) -> dict:
        return {
            "port": self.port,
            "address": self.address,
            "proto": self.proto,
            "process": self.process,
            "pid": self.pid,
        }

    def __str__(self) -> str:
        who = self.process or "?"
        if self.pid:
            who = f"{who}({self.pid})"
        host = self.address or "*"
        return f"{self.proto}/{self.port:<6} {host:<22} {who}"


def _split_hostport(text: str) -> tuple[str, int] | None:
    """'127.0.0.1:8080', '[::1]:8080', '*.8080' gibi girdileri ayır."""
    text = text.strip()
    if not text:
        return None

    # [::1]:8080
    m = re.match(r"^\[(?P<addr>[^\]]*)\]:?(?P<port>\d+)$", text)
    if m:
        return m.group("addr"), int(m.group("port"))

    # 127.0.0.1:8080
    if ":" in text:
        addr, _, port = text.rpartition(":")
        if port.isdigit():
            return addr, int(port)

    # macOS netstat: '*.8080'
    if "." in text:
        addr, _, port = text.rpartition(".")
        if port.isdigit():
            return addr, int(port)

    return None


def parse_lsof(text: str) -> list[Listener]:
    """`lsof -nP -iTCP -sTCP:LISTEN` çıktısını ayrıştır.

    Örnek satır:
        node      4821 naim   23u  IPv6 0x1234      0t0  TCP *:3000 (LISTEN)
    """
    listeners: list[Listener] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("COMMAND"):
            continue
        # lsof sütunları: COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME
        parts = line.split(maxsplit=8)
        if len(parts) < 9:
            continue
        command, pid_s, _user, _fd, _type, _dev, _size, node, name = parts
        name = name.replace("(LISTEN)", "").strip()
        parsed = _split_hostport(name)
        if not parsed:
            continue
        address, port = parsed
        try:
            pid = int(pid_s)
        except ValueError:
            pid = None
        listeners.append(
            Listener(port=port, address=address, proto=node.lower(), process=command, pid=pid)
        )
    return listeners


def parse_netstat(text: str) -> list[Listener]:
    """`netstat -an` çıktısını ayrıştır (macOS ve Linux biçimleri).

    macOS: tcp46 0 0 *.8080 *.* LISTEN
    Linux: tcp   0 0 0.0.0.0:8080 0.0.0.0:* LISTEN
    """
    listeners: list[Listener] = []
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 6:
            continue
        proto = fields[0].lower()
        if not proto.startswith("tcp"):
            continue
        if "LISTEN" not in fields:
            continue
        # Sütunlar: protokol, recv-q, send-q, yerel adres, karşı adres, durum
        listen_at = fields.index("LISTEN")
        if listen_at < 3:
            continue
        local = fields[listen_at - 2]
        parsed = _split_hostport(local)
        if not parsed:
            continue
        address, port = parsed
        listeners.append(Listener(port=port, address=address, proto="tcp"))
    return listeners


def _run(cmd: list[str]) -> str:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout if result.returncode == 0 else ""


def collect() -> list[Listener]:
    """Sistemde dinlenen portları mümkün olan en iyi kaynaktan oku."""
    listeners = parse_lsof(_run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"]))
    if not listeners:
        listeners = parse_netstat(_run(["netstat", "-an"]))
    return sorted(listeners, key=lambda item: (item.port, item.address))
