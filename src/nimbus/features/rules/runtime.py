from __future__ import annotations

from dataclasses import dataclass

from nimbus.features.rules.models import Rule


# Besides Space, Enter and Tab, only the characters that end a sentence or a
# clause complete a trigger.
COMPLETING_CHARS = frozenset(".,!?:;…")

# Characters that may stand directly before a trigger, as in "(brb".
BOUNDARY_CHARS = frozenset(".,!?;:()[]{}<\"'„“”‚‘’«»")

MAX_TOKEN_LENGTH = 256


@dataclass(frozen=True, slots=True)
class ReplacementMatch:
    trigger: str
    replacement: str


class ReplacementRuntime:
    """Tracks the text typed since the last whitespace and finds triggers."""

    def __init__(self, rules: list[Rule]) -> None:
        self._token = ""
        self.update_rules(rules)

    def update_rules(self, rules: list[Rule]) -> None:
        self._rule_map = {rule.trigger: rule.replacement for rule in rules}

    def reset(self) -> None:
        self._token = ""

    def push_backspace(self) -> None:
        self._token = self._token[:-1]

    def push_text(self, text: str) -> ReplacementMatch | None:
        """Add typed text. Punctuation after a trigger completes it."""
        if text in COMPLETING_CHARS:
            match = self._find_match()
            if match is not None and not self._continues_trigger(match, text):
                self.reset()
                return match
        self._token = (self._token + text)[-MAX_TOKEN_LENGTH:]
        return None

    def on_whitespace(self) -> ReplacementMatch | None:
        match = self._find_match()
        self.reset()
        return match

    def _find_match(self) -> ReplacementMatch | None:
        for start in range(len(self._token)):
            trigger = self._token[start:]
            replacement = self._rule_map.get(trigger)
            if replacement is None:
                continue
            before = self._token[start - 1] if start else ""
            if before and (before not in BOUNDARY_CHARS or before == trigger[0]):
                continue
            return ReplacementMatch(trigger, replacement)
        return None

    def _continues_trigger(self, match: ReplacementMatch, text: str) -> bool:
        if match.trigger.endswith(text):
            return True  # "...." is not "..." followed by a full stop.
        longer = match.trigger + text
        return any(trigger.startswith(longer) for trigger in self._rule_map)
