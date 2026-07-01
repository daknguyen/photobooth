#!/usr/bin/env python3
"""Photobooth: D750 via digiCamControl → dither → thermal print."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from booth.config import ROOT, load
from booth.process import prepare_for_print, save_preview
from booth.printer import print_image


def cmd_process(args: argparse.Namespace) -> int:
    cfg = load()
    bitmap = prepare_for_print(
        args.image,
        width_px=cfg.print.width_px,
        dither=cfg.print.dither,
        gamma=cfg.print.gamma,
        contrast=cfg.print.contrast,
    )
    out = save_preview(bitmap, ROOT / "output" / "processed.png")
    print(out)
    if args.print:
        print_image(bitmap, cfg.print, cfg.printer)
    return 0


def cmd_run(_: argparse.Namespace) -> int:
    from booth.app import main

    main()
    return 0


def cmd_setup(_: argparse.Namespace) -> int:
    dst = ROOT / "config.toml"
    src = ROOT / "config.example.toml"
    if dst.exists():
        print(f"config.toml already exists at {dst}")
    else:
        shutil.copy(src, dst)
        print(f"Created {dst} — edit printer settings before going live")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Nikon D750 photobooth → thermal printer")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("setup", help="Copy config.example.toml → config.toml")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("run", help="Launch photobooth UI")
    s.set_defaults(func=cmd_run)

    s = sub.add_parser("process", help="Process an image file (no camera)")
    s.add_argument("image", type=Path)
    s.add_argument("--print", action="store_true", help="Send to printer (honors dry_run)")
    s.set_defaults(func=cmd_process)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
