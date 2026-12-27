from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QKeySequence, QMouseEvent, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from nimbus.desktop.rule_dialog import RuleDialog
from nimbus.desktop.style import Switch, sheet
from nimbus.features.rules.models import Rule
from nimbus.features.rules.store import RuleStore
from nimbus.features.settings import SettingsStore

MAX_LINES = 3


class NimbusWindow(QWidget):
    rules_changed = Signal(list)
    enabled_changed = Signal(bool)

    def __init__(
        self,
        store: RuleStore,
        settings: SettingsStore,
        fix_problem: Callable[[], None],
    ) -> None:
        super().__init__()
        self.setObjectName("page")
        self.setWindowTitle("Nimbus")
        self.resize(500, 620)
        self.setMinimumSize(380, 360)
        self._store = store
        self._settings = settings
        self._rules = store.load_rules()

        self._banner_text = QLabel(wordWrap=True)
        self._banner_button = QPushButton()
        self._banner_button.clicked.connect(fix_problem)
        self._banner = QFrame(objectName="banner")
        banner = QHBoxLayout(self._banner)
        banner.setContentsMargins(16, 12, 12, 12)
        banner.addWidget(self._banner_text, 1)
        banner.addWidget(self._banner_button)
        self._banner.hide()

        self.switch = Switch()
        self.switch.setAccessibleName("Text Replacement")
        self.switch.setChecked(settings.load().enabled)
        self.switch.toggled.connect(self._save_enabled)
        switch_text = QVBoxLayout()
        switch_text.setSpacing(2)
        switch_text.addWidget(QLabel("Text Replacement"))
        switch_text.addWidget(
            QLabel(
                "Works in every app, also when this window is closed",
                objectName="dim",
                wordWrap=True,
            )
        )
        switch_card = QFrame(objectName="card")
        switch_row = QHBoxLayout(switch_card)
        switch_row.setContentsMargins(16, 12, 14, 12)
        switch_row.addLayout(switch_text, 1)
        switch_row.addWidget(self.switch)

        new_rule = QPushButton("New Rule")
        new_rule.clicked.connect(lambda: self.edit_rule())
        heading = QHBoxLayout()
        heading.addWidget(QLabel("Rules", objectName="heading"), 1)
        heading.addWidget(new_rule)

        self._list = QWidget(objectName="list")
        self._list_layout = QVBoxLayout(self._list)
        self._list_layout.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setWidget(self._list)
        self._stack = QStackedWidget()
        self._stack.addWidget(scroll)
        self._stack.addWidget(self._empty_state())

        self._toast_text = QLabel()
        self._toast_undo: Callable[[], None] = lambda: None
        undo = QPushButton("Undo")
        undo.clicked.connect(self._undo)
        self._toast = QFrame(objectName="toast")
        toast = QHBoxLayout(self._toast)
        toast.setContentsMargins(16, 8, 8, 8)
        toast.addWidget(self._toast_text, 1)
        toast.addWidget(undo)
        self._toast.hide()
        self._toast_timer = QTimer(self, singleShot=True, interval=6000)
        self._toast_timer.timeout.connect(self._toast.hide)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)
        layout.addWidget(self._banner)
        layout.addWidget(switch_card)
        layout.addLayout(heading)
        layout.addWidget(self._stack, 1)
        layout.addWidget(self._toast)

        QShortcut(QKeySequence.StandardKey.New, self, activated=self.edit_rule)
        QShortcut(QKeySequence.StandardKey.Close, self, activated=self.close)
        self._restyle()
        self._show_rules()

    def show_problem(self, text: str, button: str) -> None:
        self._banner_text.setText(text)
        self._banner_button.setText(button)
        self._banner.setVisible(bool(text))

    def edit_rule(self, index: int | None = None) -> None:
        rule = self._rules[index] if index is not None else None
        taken = {item.trigger for item in self._rules if item is not rule}
        dialog = RuleDialog(self, rule, taken)
        if not dialog.exec():
            return
        rules = list(self._rules)
        if index is None:
            rules.append(dialog.rule())
        else:
            rules[index] = dialog.rule()
        self._save_rules(rules)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.ThemeChange:
            self._restyle()

    def closeEvent(self, event: QCloseEvent) -> None:
        event.ignore()
        self.hide()

    def _restyle(self) -> None:
        self.setStyleSheet(sheet(QApplication.palette()))

    def _empty_state(self) -> QWidget:
        page = QWidget()
        title = QLabel("No Rules", objectName="title")
        text = QLabel("Add a trigger and the text that replaces it", objectName="dim")
        button = QPushButton("Add Rule")
        button.clicked.connect(lambda: self.edit_rule())
        layout = QVBoxLayout(page)
        layout.setSpacing(10)
        layout.addStretch()
        for widget in (title, text, button):
            layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()
        return page

    def _show_rules(self) -> None:
        while item := self._list_layout.takeAt(0):
            if widget := item.widget():
                widget.hide()
                widget.deleteLater()
        card = QFrame(objectName="card")
        rows = QVBoxLayout(card)
        rows.setContentsMargins(1, 1, 1, 1)
        rows.setSpacing(0)
        pills = [self._pill(rule.trigger) for rule in self._rules]
        # Triggers share one width, so the replacements line up.
        width = max((pill.sizeHint().width() for pill in pills), default=0)
        for index, (rule, pill) in enumerate(zip(self._rules, pills)):
            rows.addWidget(self._row(index, rule, pill, width))
        self._list_layout.addWidget(card)
        self._list_layout.addStretch()
        self._stack.setCurrentIndex(0 if self._rules else 1)

    def _pill(self, trigger: str) -> QLabel:
        pill = QLabel(objectName="pill", textFormat=Qt.TextFormat.PlainText)
        pill.setStyleSheet(self.styleSheet())
        pill.ensurePolished()
        pill.setText(
            pill.fontMetrics().elidedText(trigger, Qt.TextElideMode.ElideRight, 120)
        )
        return pill

    def _row(self, index: int, rule: Rule, pill: QLabel, width: int) -> QWidget:
        lines = rule.replacement.splitlines()
        shown = "\n".join(lines[:MAX_LINES]) + ("…" if len(lines) > MAX_LINES else "")
        if len(shown) > 200:
            shown = shown[:200].rstrip() + "…"
        text = QLabel(shown, textFormat=Qt.TextFormat.PlainText, wordWrap=True)
        delete = QToolButton(objectName="delete", text="Delete")
        delete.setAccessibleName(f"Delete {rule.trigger}")
        delete.clicked.connect(lambda: self._delete(index))
        row = RuleRow(objectName="row")
        row.setProperty("first", index == 0)
        row.setProperty("last", index == len(self._rules) - 1)
        row.setAccessibleName(f"Edit {rule.trigger}")
        row.activated.connect(lambda: self.edit_rule(index))
        layout = QHBoxLayout(row)
        layout.setContentsMargins(15, 12, 10, 12)
        column = QWidget(row)
        column.setFixedWidth(width)
        column_layout = QHBoxLayout(column)
        column_layout.setContentsMargins(0, 0, 0, 0)
        column_layout.addWidget(pill)
        column_layout.addStretch()
        layout.addWidget(column)
        layout.addSpacing(10)
        layout.addWidget(text, 1)
        layout.addWidget(delete)
        return row

    def _delete(self, index: int) -> None:
        rules = list(self._rules)
        removed = rules.pop(index)
        self._save_rules(rules)

        def restore() -> None:
            current = list(self._rules)
            if all(item.trigger != removed.trigger for item in current):
                current.insert(index, removed)
                self._save_rules(current)

        self._toast_undo = restore
        self._toast_text.setText(f"“{removed.trigger}” deleted")
        self._toast.show()
        self._toast_timer.start()

    def _undo(self) -> None:
        self._toast.hide()
        self._toast_undo()

    def _save_rules(self, rules: list[Rule]) -> None:
        self._store.save_rules(rules)
        self._rules = rules
        self.rules_changed.emit(rules)
        self._show_rules()

    def _save_enabled(self, enabled: bool) -> None:
        self._settings.save(replace(self._settings.load(), enabled=enabled))
        self.enabled_changed.emit(enabled)


class RuleRow(QFrame):
    activated = Signal()

    def __init__(self, **properties: object) -> None:
        super().__init__(**properties)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(
            event.position().toPoint()
        ):
            self.activated.emit()

    def keyPressEvent(self, event) -> None:  # type: ignore[no-untyped-def]
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.activated.emit()
        else:
            super().keyPressEvent(event)
