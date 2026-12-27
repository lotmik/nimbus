from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile

from nimbus.paths import settings_path


@dataclass(frozen=True, slots=True)
class NimbusSettings:
    enabled: bool = True
    # Overrides layout detection, for example ("de", "us+intl").
    layouts: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> "NimbusSettings":
        enabled = payload.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError("Setting 'enabled' must be a boolean.")
        layouts = payload.get("layouts", [])
        if not isinstance(layouts, list) or not all(
            isinstance(item, str) for item in layouts
        ):
            raise ValueError("Setting 'layouts' must be a list of layout names.")
        return cls(enabled=enabled, layouts=tuple(layouts))

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {"enabled": self.enabled}
        if self.layouts:
            payload["layouts"] = list(self.layouts)
        return payload


class SettingsStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or settings_path()

    def load(self) -> NimbusSettings:
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return NimbusSettings()
        if not isinstance(payload, dict):
            raise ValueError("Settings file must contain a JSON object.")
        return NimbusSettings.from_dict(payload)

    def save(self, settings: NimbusSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(
            "w",
            delete=False,
            dir=self.path.parent,
            encoding="utf-8",
        ) as handle:
            json.dump(settings.to_dict(), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            temp_path = Path(handle.name)
        temp_path.replace(self.path)
