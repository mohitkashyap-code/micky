from datetime import datetime
import json
from pathlib import Path
from typing import Any


class SessionStore:
    def __init__(self, chat_file: Path | None = None) -> None:
        data_dir = Path.home() / ".local" / "share" / "micky"
        self.chat_file = chat_file or data_dir / "micky_chats.json"

    def create_session(self) -> dict[str, Any]:
        return {
            "created": datetime.now().isoformat(timespec="seconds"),
            "title": "New chat",
            "messages": [],
        }

    def load_sessions(self) -> list[dict[str, Any]]:
        try:
            data = json.loads(self.chat_file.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return []

        if not isinstance(data, list):
            return []

        sessions = []

        for session in data:
            if not isinstance(session, dict):
                continue

            raw_messages = session.get("messages", [])
            if not isinstance(raw_messages, list):
                raw_messages = []

            messages = [
                self._normalize_message(message, index)
                for index, message in enumerate(raw_messages)
            ]
            messages = [message for message in messages if message is not None]

            title = session.get("title")
            if not isinstance(title, str) or not title.strip():
                title = next(
                    (
                        message["text"].strip()
                        for message in messages
                        if message["type"] == "ques"
                        and message["text"].strip()
                    ),
                    "New chat",
                )

            sessions.append({
                **session,
                "title": title,
                "messages": messages,
            })

        return sessions

    def _normalize_message(
        self,
        message: Any,
        index: int,
    ) -> dict[str, str] | None:
        """Convert legacy and tagged message forms to the current format."""

        if isinstance(message, str):
            text = message
            message_type = None

        elif isinstance(message, dict):
            value = message.get("text", message.get("content", ""))
            if not isinstance(value, str):
                value = str(value)

            text = value
            message_type = message.get(
                "type",
                message.get("role"),
            )

        else:
            return None

        # Accept either the requested tags or common role names.
        if message_type in ("ques", "question", "user"):
            normalized_type = "ques"
        elif message_type in ("ans", "answer", "assistant"):
            normalized_type = "ans"
        else:
            # Legacy untagged data: zero-based even indexes are questions,
            # odd indexes are answers.
            normalized_type = "ques" if index % 2 == 0 else "ans"

        return {
            "type": normalized_type,
            "text": text,
        }

    def save_sessions(self, sessions: list[dict[str, Any]]) -> None:
        self.chat_file.parent.mkdir(parents=True, exist_ok=True)
        self.chat_file.write_text(
            json.dumps(sessions, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
