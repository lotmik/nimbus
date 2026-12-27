from __future__ import annotations

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from nimbus.features.rules.models import Rule
from nimbus.paths import config_dir, rules_path


class RuleStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or rules_path()

    def ensure_exists(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            return
        self.save_rules([])

    def load_rules(self) -> list[Rule]:
        self.ensure_exists()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        rules = payload.get("rules", [])
        return [Rule.from_dict(item) for item in rules]

    def save_rules(self, rules: list[Rule]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "rules": [rule.to_dict() for rule in rules],
        }
        with NamedTemporaryFile(
            "w",
            delete=False,
            dir=self.path.parent,
            encoding="utf-8",
        ) as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
            temp_path = Path(handle.name)
        temp_path.replace(self.path)


def default_store() -> RuleStore:
    config_dir().mkdir(parents=True, exist_ok=True)
    return RuleStore()
