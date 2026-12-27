from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from nimbus.features.rules.models import Rule

HINT = "Type it, then press Space, Enter or Tab."


class RuleDialog(QDialog):
    def __init__(self, parent: QWidget, rule: Rule | None, taken: set[str]) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Rule" if rule else "New Rule")
        self.setMinimumWidth(420)
        self._taken = taken
        self._trigger = QLineEdit(rule.trigger if rule else "")
        self._trigger.setPlaceholderText("omw")
        self._trigger.selectAll()
        self._hint = QLabel(HINT)
        self._replacement = QPlainTextEdit(rule.replacement if rule else "")
        self._replacement.setPlaceholderText("On my way!")
        self._replacement.setTabChangesFocus(True)
        self._replacement.setMinimumHeight(130)
        trigger_label = QLabel("Trigger")
        trigger_label.setBuddy(self._trigger)
        replacement_label = QLabel("Replacement")
        replacement_label.setBuddy(self._replacement)
        for label in (trigger_label, replacement_label):
            label.setObjectName("heading")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        self._save = buttons.button(QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        shortcut.activated.connect(self._save.click)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 16)
        layout.setSpacing(8)
        layout.addWidget(trigger_label)
        layout.addWidget(self._trigger)
        layout.addWidget(self._hint)
        layout.addSpacing(8)
        layout.addWidget(replacement_label)
        layout.addWidget(self._replacement)
        layout.addSpacing(8)
        layout.addWidget(buttons)

        self._trigger.textChanged.connect(self._validate)
        self._replacement.textChanged.connect(self._validate)
        self._validate()

    def rule(self) -> Rule:
        return Rule.validate(self._trigger.text(), self._replacement.toPlainText())

    def _validate(self) -> None:
        trigger = self._trigger.text().strip()
        problem = ""
        if any(character.isspace() for character in trigger):
            problem = "A trigger cannot contain spaces."
        elif trigger in self._taken:
            problem = "Another rule already uses this trigger."
        self._hint.setText(problem or HINT)
        self._hint.setObjectName("problem" if problem else "dim")
        self._hint.style().unpolish(self._hint)
        self._hint.style().polish(self._hint)
        try:
            self.rule()
        except ValueError:
            problem = "incomplete"
        self._save.setEnabled(not problem)
