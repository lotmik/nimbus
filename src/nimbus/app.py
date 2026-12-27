from __future__ import annotations

from gi import require_version

require_version("Adw", "1")
from gi.repository import Adw

from nimbus.features.rules.store import default_store
from nimbus.features.ui.window import NimbusApplication


def run_app() -> int:
    Adw.init()
    app = NimbusApplication(default_store())
    return app.run([])
