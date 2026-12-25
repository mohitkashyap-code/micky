#!/usr/bin/env python

from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.css.scalar import Scalar
from textual.widgets import Footer, Header, Static


class Micky(App):
    TITLE = "Micky"
    SUB_TITLE = "Personal Assistant"

    BINDINGS = [
        ("1", "select_panel('history')", "History"),
        ("2", "select_panel('chat')", "Chat"),
        ("3", "select_panel('context')", "Context"),
        ("ctrl+left", "resize_panel(-1)", "Narrow"),
        ("ctrl+right", "resize_panel(1)", "Widen"),
        ("ctrl+q", "quit", "Quit"),
    ]

    CSS = """
    #panels {
        height: 1fr;
    }

    .panel {
        height: 1fr;
        border: round $primary;
        padding: 1;
        overflow: auto;
    }

    #history {
        width: 1fr;
    }

    #chat {
        width: 2fr;
    }

    #context {
        width: 2fr;
    }

    .selected {
        border: round $accent;
    }
    """

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="panels"):
            yield Static(
                "History\n\nNo conversations yet.",
                id="history",
                classes="panel",
            )
            yield Static(
                "Chat\n\nYour conversation will appear here.",
                id="chat",
                classes="panel selected",
            )
            yield Static(
                "Output / Context\n\nOoutput and context will appear here.",
                id="context",
                classes="panel",
            )

        yield Footer()

    def on_mount(self) -> None:
        self.panel_ids = ["history", "chat", "context"]
        self.panel_weights = [1, 2, 2]
        self.selected_panel = "chat"

    def action_select_panel(self, panel_id: str) -> None:
        self.selected_panel = panel_id

        for panel in self.panel_ids:
            self.query_one(f"#{panel}").set_class(
                panel == self.selected_panel,
                "selected",
            )

    def action_resize_panel(self, amount: int) -> None:
        index = self.panel_ids.index(self.selected_panel)
        new_weight = self.panel_weights[index] + amount

        # Keep the selected panel from becoming too narrow.
        if new_weight < 1:
            return

        self.panel_weights[index] = new_weight

        for panel_id, weight in zip(self.panel_ids, self.panel_weights):
            self.query_one(f"#{panel_id}").styles.width = Scalar.parse(
                f"{weight}fr"
            )


if __name__ == '__main__':
    Micky().run()
