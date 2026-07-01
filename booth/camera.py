from __future__ import annotations

import time
import uuid
from pathlib import Path

import requests

from booth.config import CameraConfig, ROOT


class CameraError(RuntimeError):
    pass


class DigiCamControl:
    """Talk to digiCamControl over its built-in HTTP API."""

    def __init__(self, cfg: CameraConfig):
        self.cfg = cfg
        self.output_dir = (ROOT / cfg.output_dir).resolve()
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def _get(self, **params: str) -> str:
        r = requests.get(self.cfg.base_url, params=params, timeout=30)
        r.raise_for_status()
        text = r.text.strip()
        if text and not text.startswith("OK"):
            raise CameraError(text)
        return text

    def ping(self) -> bool:
        try:
            self._get(CMD="All_Minimize")
            return True
        except (requests.RequestException, CameraError):
            return False

    def capture(self) -> Path:
        stem = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
        dest = self.output_dir / f"{stem}.jpg"
        folder = str(self.output_dir)

        self._get(slc="set", param1="session.folder", param2=folder)
        self._get(slc="set", param1="session.filenametemplate", param2=stem)
        self._get(slc="capture", param1="", param2="")

        # Poll until file lands or timeout.
        for _ in range(60):
            if dest.exists() and dest.stat().st_size > 0:
                return dest
            time.sleep(0.25)

        last = self._get(slc="get", param1="lastcaptured", param2="").removeprefix("OK").strip()
        if last:
            candidate = self.output_dir / last
            if candidate.exists():
                return candidate

        raise CameraError(f"Capture timed out; expected {dest}")
