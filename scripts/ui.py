from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Footer, Header, Static, TextArea


APP_CSS = """
#panels {
    height: 1fr;
}

.panel {
    height: 1fr;
    border: round $primary;
    padding: 0 1;
    overflow: auto;
}

.pane-title {
    height: 2;
    content-align: center middle;
    text-style: bold;
    border-bottom: solid $primary;
    margin-bottom: 1;
}

#prompt {
    height: 5;
    dock: bottom;
}

#history {
    width: 1fr;
    layout: vertical;
}

#history-list {
    height: 1fr;
    min-height: 0;
    overflow-y: auto;
}

#chat {
    width: 2fr;
}

#artifact {
    width: 2fr;
}

.selected {
    border: round $accent;
}

#new-chat-container {
    height: 3;
    align: center middle;
    margin-bottom: 1;
}

#new-chat {
    width: auto;
    min-width: 16;
    color: $text;
    background: $surface;
    border: round $primary;
}

#new-chat:hover {
    background: $boost;
}

.history-row {
    height: auto;
    width: 1fr;
    padding: 0 1;
}

.history-row.selected-history,
.message-row.selected-message {
    background: $accent;
    color: $text;
    text-style: bold;
}

.message-row {
    height: auto;
    width: 1fr;
}

.message-spacer {
    width: 1fr;
}

.chat-message {
    width: 2fr;
    height: auto;
    margin-bottom: 1;
}

.right-message {
    text-align: right;
}

.left-message {
    text-align: left;
}
"""


def compose_ui() -> ComposeResult:
    yield Header()

    with Horizontal(id="panels"):
        with Vertical(id="history", classes="panel"):
            yield Static("HISTORY", classes="pane-title")
            with Horizontal(id="new-chat-container"):
                yield Button("+ New Chat (Ctrl+Enter)", id="new-chat")
            yield VerticalScroll(id="history-list")

        with Vertical(id="chat", classes="panel selected"):
            yield Static("CHAT", classes="pane-title")
            yield VerticalScroll(id="messages")
            yield TextArea(
                placeholder="Type your message...\nSend with Shift+Enter",
                id="prompt",
            )

        with Vertical(id="artifact", classes="panel"):
            yield Static("ARTIFACT", classes="pane-title")
            yield Static("Artifact will appear here.")

    yield Footer()
