from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "config.toml"


@dataclass
class CameraConfig:
    base_url: str = "http://localhost:5513"
    output_dir: str = "captures"


@dataclass
class PrintConfig:
    width_px: int = 384
    dither: str = "floyd-steinberg"
    gamma: float = 1.15
    contrast: float = 1.08
    dry_run: bool = True


@dataclass
class PrinterConfig:
    type: str = "file"
    usb_vendor: int = 0x0416
    usb_product: int = 0x5011
    usb_interface: int = 0
    serial_port: str = "COM3"
    serial_baud: int = 115200
    profile: str = "default"


@dataclass
class BoothConfig:
    countdown_seconds: int = 3
    fullscreen: bool = False


@dataclass
class Config:
    camera: CameraConfig
    print: PrintConfig
    printer: PrinterConfig
    booth: BoothConfig


def load(path: Path | None = None) -> Config:
    cfg_path = path or DEFAULT_CONFIG
    if not cfg_path.exists():
        cfg_path = ROOT / "config.example.toml"
    data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    return Config(
        camera=CameraConfig(**data.get("camera", {})),
        print=PrintConfig(**data.get("print", {})),
        printer=PrinterConfig(**data.get("printer", {})),
        booth=BoothConfig(**data.get("booth", {})),
    )
