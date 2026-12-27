from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from nimbus import __version__
from nimbus.desktop import autostart
from nimbus.desktop.typing_state import TypingState
from nimbus.desktop.window import NimbusWindow
from nimbus.desktop.windows import KeyboardHook
from nimbus.features.rules.store import default_store
from nimbus.features.settings import SettingsStore
from nimbus.paths import APP_ID, rules_path

WEBSITE = "https://github.com/lotmik/nimbus"
WATCH_MILLISECONDS = 1500


def run_app() -> int:
    background = autostart.BACKGROUND in sys.argv
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Nimbus")
    app.setApplicationVersion(__version__)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(_icon("nimbus.png"))
    if _show_running_instance():
        return 0
    nimbus = Nimbus(app)
    if not background:
        nimbus.show_window()
    return app.exec()


class Nimbus(QObject):
    def __init__(self, app: QApplication) -> None:
        super().__init__(app)
        first_run = not rules_path().exists()
        store = default_store()
        settings = SettingsStore()
        self._state = TypingState(store.load_rules(), settings.load().enabled)
        self.hook = KeyboardHook(self._state)
        self._window = NimbusWindow(store, settings, self._check_hook)
        self._window.rules_changed.connect(self._state.update_rules)
        self._window.enabled_changed.connect(self._set_enabled)
        if first_run and autostart.available():
            autostart.set_enabled(True)

        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        QLocalServer.removeServer(APP_ID)
        self._server.listen(APP_ID)
        self._server.newConnection.connect(self._on_second_start)

        self._menu = QMenu()
        self._build_menu()
        self._tray = QSystemTrayIcon(_icon("nimbus.png"), self)
        self._tray.setToolTip("Nimbus")
        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_tray)
        self._tray.show()

        app.aboutToQuit.connect(self.hook.stop)
        self._watch = QTimer(self, interval=WATCH_MILLISECONDS)
        self._watch.timeout.connect(self._check_hook)
        self._watch.start()
        self._check_hook()

    def show_window(self) -> None:
        self._window.show()
        self._window.setWindowState(
            self._window.windowState() & ~Qt.WindowState.WindowMinimized
        )
        self._window.raise_()
        self._window.activateWindow()

    def _build_menu(self) -> None:
        self._menu.addAction("Open Nimbus", self.show_window)
        self._menu.addSeparator()
        enabled = self._menu.addAction("Text Replacement")
        enabled.setCheckable(True)
        enabled.setChecked(self._window.switch.isChecked())
        enabled.toggled.connect(self._window.switch.setChecked)
        self._window.enabled_changed.connect(enabled.setChecked)
        if autostart.available():
            login = QAction("Start at Login", self._menu, checkable=True)
            login.setChecked(autostart.is_enabled())
            login.toggled.connect(autostart.set_enabled)
            self._menu.addAction(login)
        self._menu.addSeparator()
        self._menu.addAction("About Nimbus", self._show_about)
        self._menu.addAction("Quit Nimbus", QApplication.quit)

    def _on_tray(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_window()

    def _on_second_start(self) -> None:
        connection = self._server.nextPendingConnection()
        connection.disconnected.connect(connection.deleteLater)
        self.show_window()

    def _set_enabled(self, enabled: bool) -> None:
        self._state.enabled = enabled

    def _check_hook(self) -> None:
        if self.hook.start():
            self._window.show_problem("")
        else:
            self._window.show_problem("Nimbus cannot read the keyboard.")

    def _show_about(self) -> None:
        self.show_window()
        QMessageBox.about(
            self._window,
            "About Nimbus",
            f"<h3>Nimbus {__version__}</h3>"
            f'<p><a href="{WEBSITE}">{WEBSITE.removeprefix("https://")}</a></p>'
            "<p>MIT License. Uses Qt for Python under the LGPL.</p>",
        )


def _show_running_instance() -> bool:
    socket = QLocalSocket()
    socket.connectToServer(APP_ID)
    if not socket.waitForConnected(500):
        return False
    socket.disconnectFromServer()
    return True


def _icon(name: str) -> QIcon:
    folder = Path(getattr(sys, "_MEIPASS", Path(__file__).parents[3] / "build"))
    return QIcon(str(folder / "icons" / name))
