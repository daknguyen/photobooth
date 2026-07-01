from __future__ import annotations

from pathlib import Path

from PIL import Image

from booth.config import PrintConfig, PrinterConfig, ROOT


class PrinterError(RuntimeError):
    pass


def _open_printer(cfg: PrinterConfig):
    if cfg.type == "usb":
        from escpos.printer import Usb

        return Usb(cfg.usb_vendor, cfg.usb_product, cfg.usb_interface, profile=cfg.profile)
    if cfg.type == "serial":
        from escpos.printer import Serial

        return Serial(devfile=cfg.serial_port, baudrate=cfg.serial_baud, profile=cfg.profile)
    if cfg.type == "file":
        return None
    raise PrinterError(f"Unknown printer.type: {cfg.type!r}")


def print_image(bitmap: Image.Image, print_cfg: PrintConfig, printer_cfg: PrinterConfig) -> Path | None:
    """Send 1-bit image to thermal printer, or save preview/raster in dry_run."""
    out_dir = ROOT / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    if print_cfg.dry_run or printer_cfg.type == "file":
        path = out_dir / "last_print.png"
        bitmap.save(path)
        return path

    p = _open_printer(printer_cfg)
    try:
        p.image(bitmap, center=True)
        p.text("\n")
        p.cut()
    finally:
        p.close()
    return None
