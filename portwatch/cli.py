"""portwatch komut satırı."""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime

from . import __version__, baseline
from .collect import Listener, collect
from .diff import Change, diff


def _stamp() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _print_change(change: Change) -> None:
    if not change.any:
        return
    for listener in change.opened:
        print(f"  + {listener}")
    for listener in change.closed:
        print(f"  - {listener}")


def cmd_list(args: argparse.Namespace) -> int:
    listeners = collect()
    if args.json:
        print(json.dumps([listener.as_dict() for listener in listeners], ensure_ascii=False, indent=2))
        return 0

    if not listeners:
        print("dinlenen port bulunamadı (lsof/netstat erişimi?)", file=sys.stderr)
        return 1

    for listener in listeners:
        print(listener)
    print(f"\n{len(listeners)} dinleyici", file=sys.stderr)
    return 0


def cmd_save(args: argparse.Namespace) -> int:
    listeners = collect()
    baseline.save(listeners, args.path)
    print(f"{len(listeners)} dinleyici kaydedildi: {args.path}")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    try:
        before = baseline.load(args.path)
    except FileNotFoundError:
        print(f"baseline bulunamadı: {args.path}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"geçersiz baseline: {exc}", file=sys.stderr)
        return 1

    change = diff(before, collect())
    if not change.any:
        print("değişiklik yok")
        return 0

    _print_change(change)
    return 0


def cmd_watch(args: argparse.Namespace) -> int:
    if args.baseline:
        try:
            previous: list[Listener] = baseline.load(args.baseline)
        except (FileNotFoundError, ValueError) as exc:
            print(f"baseline okunamadı: {exc}", file=sys.stderr)
            return 1
    else:
        previous = collect()

    print(f"[{_stamp()}] izleniyor: {len(previous)} dinleyici, {args.interval}s aralık (Ctrl-C ile çık)")

    if args.once:
        print("tek seferlik mod: izleme yapılmadı")
        return 0

    try:
        while True:
            time.sleep(args.interval)
            current = collect()
            change = diff(previous, current)
            if change.any:
                print(f"[{_stamp()}] değişiklik:")
                _print_change(change)
                previous = current
    except KeyboardInterrupt:
        print(f"\n[{_stamp()}] durduruldu")
        return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="portwatch",
        description="Dinlenen portları listele, referans kaydet, değişimleri izle.",
    )
    parser.add_argument("--version", action="version", version=f"portwatch {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="şu an dinlenen portları göster")
    p_list.add_argument("--json", action="store_true", help="JSON çıktı")
    p_list.set_defaults(func=cmd_list)

    p_save = sub.add_parser("save", help="mevcut durumu baseline olarak kaydet")
    p_save.add_argument("path", help="baseline dosyası (ör. ports.json)")
    p_save.set_defaults(func=cmd_save)

    p_diff = sub.add_parser("diff", help="baseline ile şimdiki durumu karşılaştır")
    p_diff.add_argument("path", help="baseline dosyası")
    p_diff.set_defaults(func=cmd_diff)

    p_watch = sub.add_parser("watch", help="değişimleri canlı izle")
    p_watch.add_argument("--interval", type=float, default=5.0, help="kontrol aralığı (sn)")
    p_watch.add_argument("--baseline", help="başlangıç referansı (opsiyonel)")
    p_watch.add_argument("--once", action="store_true", help="sadece başlangıç durumunu yaz ve çık")
    p_watch.set_defaults(func=cmd_watch)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
