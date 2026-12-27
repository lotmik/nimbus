from __future__ import annotations

from dataclasses import replace

from gi import require_version

require_version("Adw", "1")
require_version("Gtk", "4.0")
require_version("Pango", "1.0")
from gi.repository import Adw, Gio, GLib, Gtk, Pango

from nimbus import __version__
from nimbus.features.rules.models import Rule
from nimbus.features.rules.store import RuleStore
from nimbus.features.settings import SettingsStore
from nimbus.features.ui import service_control
from nimbus.features.ui.rule_dialog import RuleDialog
from nimbus.features.ui.styles import WINDOW_CSS
from nimbus.paths import APP_ID


class NimbusWindow(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application, store: RuleStore) -> None:
        super().__init__(
            application=app,
            title="Nimbus",
            default_width=500,
            default_height=600,
            width_request=360,
            height_request=294,
        )
        self._store = store
        self._settings_store = SettingsStore()
        self._rules: list[Rule] = []
        self._list = Gtk.ListBox(
            selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"]
        )
        self._list.connect("row-activated", self._on_row_activated)
        self._enabled_row = Adw.SwitchRow(
            title="Text Replacement",
            subtitle="Replace triggers while you type in any app",
        )
        self._stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self._banner = Adw.Banner(button_label="Start")
        self._banner.connect("button-clicked", lambda _banner: self._start_service())
        self._toasts = Adw.ToastOverlay(child=self._stack)
        self._load_css()
        self._build_window()
        self._reload()
        self._enabled_row.set_active(self._settings_store.load().enabled)
        self._enabled_row.connect("notify::active", self._save_enabled_state)
        self._start_service()
        self._watch = GLib.timeout_add_seconds(5, self._check_service)
        self.connect("close-request", self._on_close)

    def open_rule_dialog(self, index: int | None = None) -> None:
        rule = self._rules[index] if index is not None else None
        taken = {item.trigger for item in self._rules if item is not rule}

        def save(new_rule: Rule) -> None:
            rules = list(self._rules)
            if index is None:
                rules.append(new_rule)
            else:
                rules[index] = new_rule
            self._save_rules(rules)

        RuleDialog(rule, taken, save).present(self)

    def _build_window(self) -> None:
        add_button = Gtk.Button(
            icon_name="list-add-symbolic",
            tooltip_text="New Rule (Ctrl+N)",
            action_name="win.new-rule",
        )
        header = Adw.HeaderBar()
        header.pack_start(add_button)
        menu = Gio.Menu()
        menu.append("About Nimbus", "win.about")
        header.pack_end(
            Gtk.MenuButton(
                icon_name="open-menu-symbolic",
                tooltip_text="Main Menu",
                menu_model=menu,
                primary=True,
            )
        )

        settings_group = Adw.PreferencesGroup()
        settings_group.add(self._enabled_row)
        rules_group = Adw.PreferencesGroup(title="Rules")
        rules_group.add(self._list)
        page = Adw.PreferencesPage()
        page.add(settings_group)
        page.add(rules_group)
        self._stack.add_named(page, "rules")
        self._stack.add_named(self._build_empty_state(), "empty")

        view = Adw.ToolbarView(content=self._toasts)
        view.add_top_bar(header)
        view.add_top_bar(self._banner)
        self.set_content(view)

        new_rule = Gio.SimpleAction.new("new-rule", None)
        new_rule.connect("activate", lambda *_args: self.open_rule_dialog())
        self.add_action(new_rule)
        about = Gio.SimpleAction.new("about", None)
        about.connect("activate", self._show_about)
        self.add_action(about)

    def _show_about(self, *_args: object) -> None:
        Adw.AboutDialog(
            application_name="Nimbus",
            application_icon=APP_ID,
            version=__version__,
            developer_name="lotmik",
            website="https://github.com/lotmik/nimbus",
            issue_url="https://github.com/lotmik/nimbus/issues",
            license_type=Gtk.License.MIT_X11,
        ).present(self)

    def _start_service(self) -> None:
        self._banner.set_revealed(False)
        service_control.start(lambda: GLib.timeout_add(1500, self._check_once))

    def _check_once(self) -> bool:
        self._check_service()
        return GLib.SOURCE_REMOVE

    def _check_service(self) -> bool:
        service_control.check(self._show_service_state)
        return GLib.SOURCE_CONTINUE

    def _show_service_state(self, running: bool) -> None:
        if not running:
            self._banner.set_title(service_control.problem())
        self._banner.set_revealed(not running)

    def _on_close(self, _window: Gtk.Window) -> bool:
        GLib.source_remove(self._watch)
        return False

    def _build_empty_state(self) -> Adw.StatusPage:
        button = Gtk.Button(
            label="Add Rule",
            halign=Gtk.Align.CENTER,
            action_name="win.new-rule",
            css_classes=["pill", "suggested-action"],
        )
        return Adw.StatusPage(
            icon_name="input-keyboard-symbolic",
            title="No Rules",
            description="Add a trigger and the text that replaces it",
            child=button,
        )

    def _load_css(self) -> None:
        provider = Gtk.CssProvider()
        provider.load_from_string(WINDOW_CSS)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _reload(self) -> None:
        self._rules = self._store.load_rules()
        self._list.remove_all()
        # Triggers share one width, so the replacements line up.
        triggers = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
        for rule in self._rules:
            self._list.append(self._build_row(rule, triggers))
        self._stack.set_visible_child_name("rules" if self._rules else "empty")

    def _build_row(self, rule: Rule, triggers: Gtk.SizeGroup) -> Adw.ActionRow:
        pill = Gtk.Label(
            label=rule.trigger,
            ellipsize=Pango.EllipsizeMode.END,
            max_width_chars=12,
            halign=Gtk.Align.START,
            valign=Gtk.Align.CENTER,
            css_classes=["trigger-pill", "monospace"],
        )
        column = Gtk.Box()
        column.append(pill)
        triggers.add_widget(column)
        delete = Gtk.Button(
            icon_name="user-trash-symbolic",
            tooltip_text="Delete Rule",
            valign=Gtk.Align.CENTER,
            css_classes=["flat", "dim-label"],
        )
        row = Adw.ActionRow(
            use_markup=False,
            title_lines=2,
            activatable=True,
        )
        row.set_title(rule.replacement)  # Only after markup is off.
        delete.connect("clicked", lambda _button: self._delete_rule(row.get_index()))
        row.add_prefix(column)
        row.add_suffix(delete)
        return row

    def _on_row_activated(self, _list: Gtk.ListBox, row: Gtk.ListBoxRow) -> None:
        self.open_rule_dialog(row.get_index())

    def _delete_rule(self, index: int) -> None:
        rules = list(self._rules)
        removed = rules.pop(index)
        self._save_rules(rules)
        toast = Adw.Toast(
            title=f"“{removed.trigger}” deleted",
            use_markup=False,
            button_label="Undo",
        )
        toast.connect("button-clicked", lambda _toast: self._restore(index, removed))
        self._toasts.add_toast(toast)

    def _restore(self, index: int, rule: Rule) -> None:
        rules = list(self._rules)
        if any(item.trigger == rule.trigger for item in rules):
            return
        rules.insert(index, rule)
        self._save_rules(rules)

    def _save_rules(self, rules: list[Rule]) -> None:
        self._store.save_rules(rules)
        self._reload()

    def _save_enabled_state(self, row: Adw.SwitchRow, _param: object) -> None:
        settings = replace(self._settings_store.load(), enabled=row.get_active())
        self._settings_store.save(settings)


class NimbusApplication(Adw.Application):
    def __init__(self, store: RuleStore) -> None:
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.FLAGS_NONE)
        self._store = store
        self.set_accels_for_action("win.new-rule", ["<Control>n"])
        self.set_accels_for_action("window.close", ["<Control>w", "<Control>q"])

    def do_activate(self) -> None:
        window = self.props.active_window
        if window is None:
            window = NimbusWindow(self, self._store)
        window.present()
