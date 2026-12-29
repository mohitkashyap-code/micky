#!/usr/bin/env python

from textual.app import App
from textual.binding import Binding
from textual.css.scalar import Scalar
from textual.containers import VerticalScroll
from textual.widgets import Button, TextArea

from scripts.dialogs import ConfirmDelete, EditText
from scripts.session_store import SessionStore
from scripts.ui import APP_CSS, compose_ui


class Micky(App):
    TITLE = "Micky"
    SUB_TITLE = "Personal Assistant"
    AUTO_FOCUS = False
    CSS = APP_CSS

    BINDINGS = [
        Binding("ctrl+h", "move_panel(-1)", "Left", priority=True),
        Binding("ctrl+left", "move_panel(-1)", "Left", priority=True),
        Binding("ctrl+l", "move_panel(1)", "Right", priority=True),
        Binding("ctrl+right", "move_panel(1)", "Right", priority=True),
        Binding("ctrl+j", "move_message(1)", "Next", priority=True),
        Binding("ctrl+down", "move_message(1)", "Next", priority=True),
        Binding("ctrl+k", "move_message(-1)", "Previous", priority=True),
        Binding("ctrl+up", "move_message(-1)", "Previous", priority=True),
        Binding("alt+h", "resize_panel(-1)", "Narrow", priority=True),
        Binding("alt+left", "resize_panel(-1)", "Narrow", priority=True),
        Binding("alt+l", "resize_panel(1)", "Widen", priority=True),
        Binding("alt+right", "resize_panel(1)", "Widen", priority=True),
        Binding("ctrl+e", "edit_selected", "Edit", priority=True),
        Binding("ctrl+d", "delete_selected", "Delete", priority=True),
        Binding("escape", "cancel_editing", "Cancel edit", priority=True),
        Binding("shift+enter", "send_message", "Send", priority=True),
        Binding("ctrl+enter", "new_chat", "New chat", priority=True),
        Binding("ctrl+q", "quit", "Quit", priority=True),
    ]

    def compose(self):
        yield from compose_ui()

    def on_mount(self) -> None:
        self.panel_ids = ["history", "chat", "artifact"]
        self.panel_weights = [1, 2, 2]
        self.selected_panel = "chat"
        self.message_cursor = -1
        self.history_cursor = -1
        self.response_count = 0
        self.editing_message_index = None

        self.store = SessionStore()
        self.sessions = self.store.load_sessions()

        if self.sessions:
            self.history_cursor = len(self.sessions) - 1
            self.current_session = self.sessions[self.history_cursor]
        else:
            self.current_session = self.store.create_session()
            self.sessions.append(self.current_session)
            self.history_cursor = 0
            self.store.save_sessions(self.sessions)

        self.refresh_history()
        self.restore_messages()
        self.query_one("#prompt", TextArea).focus()

    def action_select_panel(self, panel_id: str) -> None:
        self.selected_panel = panel_id

        for panel in self.panel_ids:
            self.query_one(f"#{panel}").set_class(
                panel == self.selected_panel,
                "selected",
            )

    def action_move_panel(self, direction: int) -> None:
        index = self.panel_ids.index(self.selected_panel)
        new_index = max(0, min(len(self.panel_ids) - 1, index + direction))
        self.action_select_panel(self.panel_ids[new_index])

    def action_resize_panel(self, amount: int) -> None:
        index = self.panel_ids.index(self.selected_panel)
        new_weight = self.panel_weights[index] + amount

        if new_weight < 1:
            return

        self.panel_weights[index] = new_weight

        for panel_id, weight in zip(self.panel_ids, self.panel_weights):
            self.query_one(f"#{panel_id}").styles.width = Scalar.parse(
                f"{weight}fr"
            )

    def action_new_chat(self) -> None:
        self.start_new_chat()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "new-chat":
            self.start_new_chat()

    def start_new_chat(self) -> None:
        self.current_session = self.store.create_session()
        self.sessions.append(self.current_session)
        self.history_cursor = len(self.sessions) - 1
        self.message_cursor = -1

        self.store.save_sessions(self.sessions)
        self.refresh_history()
        self.restore_messages()
        self.query_one("#prompt", TextArea).clear()
        self.action_select_panel("chat")
        self.query_one("#prompt", TextArea).focus()

    def action_send_message(self) -> None:
        prompt = self.query_one("#prompt", TextArea)
        message = prompt.text.strip()

        if self.editing_message_index is not None:
            index = self.editing_message_index
            self.current_session["messages"][index]["text"] = message
            self.editing_message_index = None
            self.store.save_sessions(self.sessions)
            self.restore_messages()
            prompt.clear()
            return

        if not message:
            return

        self.response_count += 1
        reply = f"Sample response {self.response_count}"
        saved_messages = self.current_session["messages"]

        if not saved_messages and self.current_session.get("title") == \
                "New chat":
            self.current_session["title"] = self.make_chat_title(message)

        saved_messages.append({"type": "ques", "text": message})
        saved_messages.append({"type": "ans", "text": reply})

        self.add_message_row(saved_messages[-2])
        self.add_message_row(saved_messages[-1])

        self.store.save_sessions(self.sessions)
        self.refresh_history()
        prompt.clear()

        messages_widget = self.query_one("#messages", VerticalScroll)
        self.call_after_refresh(messages_widget.scroll_end)
        self.call_after_refresh(self.action_select_latest_message)

    def action_cancel_editing(self) -> None:
        if self.editing_message_index is None:
            return

        self.editing_message_index = None
        prompt = self.query_one("#prompt", TextArea)
        prompt.clear()
        prompt.focus()

    def add_message_row(self, message: dict) -> None:
        from textual.containers import Horizontal
        from textual.widgets import Static

        is_question = message["type"] == "ques"
        text = message["text"]
        messages = self.query_one("#messages", VerticalScroll)

        if is_question:
            row = Horizontal(
                Static("", classes="message-spacer"),
                Static(
                    text,
                    classes="chat-message right-message",
                    markup=False,
                ),
                classes="message-row",
            )
        else:
            row = Horizontal(
                Static(
                    text,
                    classes="chat-message left-message",
                    markup=False,
                ),
                Static("", classes="message-spacer"),
                classes="message-row",
            )

        messages.mount(row)

    def _highlight_selected_pair(self) -> None:
        rows = list(self.query("#messages .message-row"))

        for row in rows:
            row.remove_class("selected-message")

        question_row = self.message_cursor * 2

        for index in (question_row, question_row + 1):
            if 0 <= index < len(rows):
                rows[index].add_class("selected-message")

    def action_move_message(self, direction: int) -> None:
        if self.selected_panel == "history":
            self.move_history_cursor(direction)
            return

        if self.selected_panel != "chat":
            return

        messages = self.current_session["messages"]
        pair_count = (len(messages) + 1) // 2

        if pair_count == 0:
            self.message_cursor = -1
            return

        self.message_cursor = max(
            0,
            min(pair_count - 1, self.message_cursor + direction),
        )
        self._highlight_selected_pair()

    def action_select_latest_message(self) -> None:
        messages = self.current_session["messages"]
        pair_count = (len(messages) + 1) // 2

        if pair_count == 0:
            self.message_cursor = -1
            self._highlight_selected_pair()
            return

        self.message_cursor = pair_count - 1
        self._highlight_selected_pair()

    def restore_messages(self) -> None:
        messages_widget = self.query_one("#messages", VerticalScroll)
        messages_widget.remove_children()

        for message in self.current_session["messages"]:
            self.add_message_row(message)

        self.message_cursor = -1
        self.call_after_refresh(messages_widget.scroll_end)
        self.call_after_refresh(self.action_select_latest_message)

    def refresh_history(self) -> None:
        from textual.widgets import Static

        history_list = self.query_one("#history-list", VerticalScroll)
        history_list.remove_children()

        if not self.sessions:
            history_list.mount(Static("No conversations yet."))
            return

        selected_row = None

        for index, session in enumerate(self.sessions):
            title = session.get("title") or "New chat"
            row = Static(
                title,
                classes="history-row",
                markup=False,
            )

            if index == self.history_cursor:
                row.add_class("selected-history")
                selected_row = row

            history_list.mount(row)

        if selected_row is not None:
            self.call_after_refresh(selected_row.scroll_visible)

    def move_history_cursor(self, direction: int) -> None:
        if not self.sessions:
            return

        new_cursor = max(
            0,
            min(len(self.sessions) - 1, self.history_cursor + direction),
        )

        if new_cursor == self.history_cursor:
            return

        self.history_cursor = new_cursor
        self.current_session = self.sessions[self.history_cursor]
        self.refresh_history()
        self.restore_messages()

    def action_delete_selected(self) -> None:
        if self.selected_panel == "history":
            if not 0 <= self.history_cursor < len(self.sessions):
                return

            self.push_screen(
                ConfirmDelete("Delete the selected conversation?"),
                self._confirm_delete_history,
            )
            return

        if self.selected_panel == "chat":
            messages = self.current_session["messages"]
            question_index = self.message_cursor * 2

            if not 0 <= question_index < len(messages):
                return

            self.push_screen(
                ConfirmDelete("Delete the selected question and response?"),
                self._confirm_delete_message,
            )

    def _confirm_delete_history(self, confirmed: bool | None) -> None:
        if not confirmed:
            return

        del self.sessions[self.history_cursor]

        if not self.sessions:
            self.current_session = self.store.create_session()
            self.sessions.append(self.current_session)
            self.history_cursor = 0
        else:
            self.history_cursor = min(
                self.history_cursor,
                len(self.sessions) - 1,
            )
            self.current_session = self.sessions[self.history_cursor]

        self.store.save_sessions(self.sessions)
        self.refresh_history()
        self.restore_messages()

    def _confirm_delete_message(self, confirmed: bool | None) -> None:
        if not confirmed:
            return

        messages = self.current_session["messages"]
        question_index = self.message_cursor * 2

        if not 0 <= question_index < len(messages):
            return

        del messages[question_index:question_index + 2]

        self.store.save_sessions(self.sessions)
        self.refresh_history()
        self.restore_messages()

    def make_chat_title(self, text: str, limit: int = 40) -> str:
        title = " ".join(text.split())

        if len(title) > limit:
            return title[: limit - 3].rstrip() + "..."

        return title or "New chat"

    def action_edit_selected(self) -> None:
        if self.selected_panel == "history":
            if not 0 <= self.history_cursor < len(self.sessions):
                return

            session = self.sessions[self.history_cursor]
            self.push_screen(
                EditText(session.get("title", "New chat")),
                self._save_chat_title,
            )
            return

        if self.selected_panel == "chat":
            messages = self.current_session["messages"]
            question_index = self.message_cursor * 2

            if not 0 <= question_index < len(messages):
                return

            self.editing_message_index = question_index
            prompt = self.query_one("#prompt", TextArea)
            prompt.load_text(messages[question_index]["text"])
            prompt.focus()

    def _save_chat_title(self, title: str | None) -> None:
        if title is None:
            return

        title = self.make_chat_title(title)
        self.sessions[self.history_cursor]["title"] = title
        self.store.save_sessions(self.sessions)
        self.refresh_history()


if __name__ == "__main__":
    Micky().run()
