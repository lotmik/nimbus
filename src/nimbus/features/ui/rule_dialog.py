from __future__ import annotations

from collections.abc import Callable

from gi.repository import Adw, Gdk, Gtk

from nimbus.features.rules.models import Rule


class RuleDialog(Adw.Dialog):
    def __init__(
        self,
        rule: Rule | None,
        taken_triggers: set[str],
        on_save: Callable[[Rule], None],
    ) -> None:
        super().__init__(
            title="Edit Rule" if rule else "New Rule",
            content_width=440,
        )
        self._taken_triggers = taken_triggers
        self._on_save = on_save
        self._save_button = Gtk.Button(label="Save" if rule else "Add")
        self._save_button.add_css_class("suggested-action")
        self._save_button.connect("clicked", self._save)
        cancel = Gtk.Button(label="Cancel")
        cancel.connect("clicked", lambda _button: self.close())
        header = Adw.HeaderBar(
            show_start_title_buttons=False, show_end_title_buttons=False
        )
        header.pack_start(cancel)
        header.pack_end(self._save_button)

        self._trigger = Adw.EntryRow(title="Trigger")
        self._trigger.set_text(rule.trigger if rule else "")
        self._trigger_group = Adw.PreferencesGroup()
        self._trigger_group.add(self._trigger)

        self._replacement = Gtk.TextView(
            wrap_mode=Gtk.WrapMode.WORD_CHAR,
            accepts_tab=False,
            top_margin=12,
            bottom_margin=12,
            left_margin=12,
            right_margin=12,
        )
        self._replacement.get_buffer().set_text(rule.replacement if rule else "")
        self._replacement.update_property(
            [Gtk.AccessibleProperty.LABEL], ["Replacement"]
        )
        editor = Gtk.ScrolledWindow(
            child=self._replacement,
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            min_content_height=120,
            max_content_height=280,
            propagate_natural_height=True,
            overflow=Gtk.Overflow.HIDDEN,
            css_classes=["card", "replacement-editor"],
        )
        replacement_group = Adw.PreferencesGroup(title="Replacement")
        replacement_group.add(editor)

        page = Adw.PreferencesPage()
        page.add(self._trigger_group)
        page.add(replacement_group)
        view = Adw.ToolbarView(content=page)
        view.add_top_bar(header)
        self.set_child(view)
        self.set_focus(self._trigger)

        self._trigger.connect("changed", self._validate)
        self._trigger.connect(
            "entry-activated", lambda _row: self._replacement.grab_focus()
        )
        self._replacement.get_buffer().connect("changed", self._validate)
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self._validate()

    def _rule(self) -> Rule:
        buffer = self._replacement.get_buffer()
        return Rule.validate(
            self._trigger.get_text(),
            buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), True),
        )

    def _validate(self, *_args: object) -> None:
        trigger = self._trigger.get_text().strip()
        problem = ""
        if any(character.isspace() for character in trigger):
            problem = "A trigger cannot contain spaces."
        elif trigger in self._taken_triggers:
            problem = "Another rule already uses this trigger."
        self._trigger_group.set_description(
            problem or "Type it, then press Space, Enter or Tab."
        )
        if problem:
            self._trigger.add_css_class("error")
        else:
            self._trigger.remove_css_class("error")
        try:
            self._rule()
        except ValueError:
            self._save_button.set_sensitive(False)
        else:
            self._save_button.set_sensitive(not problem)

    def _on_key(
        self,
        _controller: Gtk.EventControllerKey,
        keyval: int,
        _keycode: int,
        state: Gdk.ModifierType,
    ) -> bool:
        is_enter = keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter)
        if is_enter and state & Gdk.ModifierType.CONTROL_MASK:
            self._save()
            return True
        return False

    def _save(self, *_args: object) -> None:
        if not self._save_button.get_sensitive():
            return
        self._on_save(self._rule())
        self.close()
