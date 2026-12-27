from __future__ import annotations

from dataclasses import dataclass
import re


TRIGGER_PATTERN = re.compile(r"^[^\s]+$")


@dataclass(frozen=True, slots=True)
class Rule:
    trigger: str
    replacement: str

    @classmethod
    def from_dict(cls, payload: dict[str, str]) -> "Rule":
        return cls.validate(
            trigger=payload["trigger"].strip(),
            replacement=payload["replacement"],
        )

    @classmethod
    def validate(cls, trigger: str, replacement: str) -> "Rule":
        sanitized_trigger = trigger.strip()
        sanitized_replacement = replacement.strip()
        if not sanitized_trigger:
            raise ValueError("Trigger cannot be empty.")
        if not sanitized_replacement:
            raise ValueError("Replacement cannot be empty.")
        if not TRIGGER_PATTERN.match(sanitized_trigger):
            raise ValueError("Trigger cannot contain whitespace.")
        return cls(sanitized_trigger, sanitized_replacement)

    def to_dict(self) -> dict[str, str]:
        return {
            "trigger": self.trigger,
            "replacement": self.replacement,
        }
