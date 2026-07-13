"""
AudioLingua — Voice Dialogue Manager

Manages multi‑turn voice dialogue sessions between two speakers.
Sessions are stored in a thread‑safe in‑memory dict with automatic
TTL cleanup (1 hour).

Each session tracks two voice profiles (``voice1_id``, ``voice2_id``)
and an ordered message history with speaker labels.

Typical usage::

    mgr = DialogueManager()
    sid = mgr.create_session("voice_123", "voice_456")
    mgr.add_message(sid, "Hello, how are you?", "voice1")
    mgr.add_message(sid, "I'm doing great!", "voice2")
    context = mgr.get_context(sid)
"""

from __future__ import annotations

import time
import threading
import uuid
from typing import Any


class DialogueSession:
    """Represents a single dialogue session between two voices.

    Attributes
    ----------
    session_id : str
        Unique identifier.
    voice1_id : str
        Identifier of the first speaker's voice profile.
    voice2_id : str
        Identifier of the second speaker's voice profile.
    history : list[dict]
        Ordered list of messages; each has ``speaker`` and ``text`` keys.
    created_at : float
        Unix timestamp of creation.
    """

    def __init__(self, session_id: str, voice1_id: str, voice2_id: str) -> None:
        self.session_id = session_id
        self.voice1_id = voice1_id
        self.voice2_id = voice2_id
        self.history: list[dict[str, Any]] = []
        self.created_at: float = time.time()
        self.last_active: float = time.time()

    def add_message(self, text: str, speaker: str) -> None:
        """Append a message to the dialogue history.

        Parameters
        ----------
        text : str
            The message content.
        speaker : str
            Speaker identifier (``"voice1"`` or ``"voice2"``).
        """
        self.history.append({
            "speaker": speaker,
            "text": text,
            "timestamp": time.time(),
        })
        self.last_active = time.time()

    def to_string(self) -> str:
        """Format history as a conversation string."""
        speaker_map = {"voice1": "Speaker 1", "voice2": "Speaker 2"}
        lines: list[str] = []
        for msg in self.history:
            label = speaker_map.get(msg["speaker"], msg["speaker"])
            lines.append(f"{label}: {msg['text']}")
        return "\n".join(lines)

    def is_expired(self, ttl: float = 3600.0) -> bool:
        """Check if this session has exceeded the TTL (default 1 hour)."""
        return (time.time() - self.last_active) > ttl


class DialogueManager:
    """Manages in‑memory dialogue sessions with TTL cleanup.

    Thread‑safe: all mutations are protected by a ``threading.Lock``.
    A background cleanup thread (daemon) evicts expired sessions every 5
    minutes.
    """

    def __init__(self, ttl: float = 3600.0) -> None:
        self._ttl = ttl
        self._sessions: dict[str, DialogueSession] = {}
        self._lock = threading.Lock()
        self._cleanup_interval = 300.0  # 5 minutes

        # Start background cleanup thread
        self._cleanup_thread = threading.Thread(
            target=self._cleanup_loop,
            daemon=True,
            name="dialogue-cleanup",
        )
        self._cleanup_thread.start()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def create_session(
        self, voice1_id: str, voice2_id: str
    ) -> str:
        """Create a new dialogue session between two voices.

        Parameters
        ----------
        voice1_id : str
            Identifier for the first voice profile.
        voice2_id : str
            Identifier for the second voice profile.

        Returns
        -------
        str
            Unique session ID.
        """
        session_id = uuid.uuid4().hex[:12]
        session = DialogueSession(session_id, voice1_id, voice2_id)
        with self._lock:
            self._sessions[session_id] = session
        return session_id

    def add_message(
        self, session_id: str, text: str, speaker: str
    ) -> None:
        """Add a message to an existing session.

        Parameters
        ----------
        session_id : str
            Target session ID.
        text : str
            Message content.
        speaker : str
            Speaker label (``"voice1"`` or ``"voice2"``).

        Raises
        ------
        KeyError
            If *session_id* does not exist or has expired.
        """
        session = self._get_session(session_id)
        session.add_message(text, speaker)
        # Touch the session in the dict so the TTL is reset
        with self._lock:
            self._sessions[session_id] = session

    def get_context(self, session_id: str) -> str:
        """Return the full conversation history as a formatted string.

        Parameters
        ----------
        session_id : str
            Target session ID.

        Returns
        -------
        str
            Multi‑line conversation history, or an empty string if the
            session does not exist.
        """
        session = self._get_session(session_id)
        return session.to_string()

    def get_session(self, session_id: str) -> DialogueSession | None:
        """Retrieve a session object if it exists and is not expired."""
        try:
            return self._get_session(session_id)
        except KeyError:
            return None

    def delete_session(self, session_id: str) -> bool:
        """Remove a session. Returns True if it existed."""
        with self._lock:
            if session_id in self._sessions:
                del self._sessions[session_id]
                return True
        return False

    def list_sessions(self) -> list[dict[str, Any]]:
        """Return metadata for all active sessions."""
        with self._lock:
            now = time.time()
            active = []
            for sid, sess in self._sessions.items():
                if (now - sess.last_active) < self._ttl:
                    active.append({
                        "session_id": sid,
                        "voice1_id": sess.voice1_id,
                        "voice2_id": sess.voice2_id,
                        "message_count": len(sess.history),
                        "created_at": sess.created_at,
                        "last_active": sess.last_active,
                    })
        return sorted(active, key=lambda x: x["created_at"])

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_session(self, session_id: str) -> DialogueSession:
        """Look up a session, raising KeyError if missing or expired."""
        with self._lock:
            session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"Dialogue session not found: {session_id}")
        if session.is_expired(self._ttl):
            self.delete_session(session_id)
            raise KeyError(f"Dialogue session expired: {session_id}")
        return session

    def _cleanup_loop(self) -> None:
        """Background thread: evict expired sessions periodically."""
        while True:
            time.sleep(self._cleanup_interval)
            self._cleanup()

    def _cleanup(self) -> None:
        """Remove all sessions that have exceeded the TTL."""
        now = time.time()
        with self._lock:
            expired = [
                sid for sid, sess in self._sessions.items()
                if (now - sess.last_active) > self._ttl
            ]
            for sid in expired:
                del self._sessions[sid]


# Singleton for ease of use across the application
_default_manager = DialogueManager()


def create_session(voice1_id: str, voice2_id: str) -> str:
    """Convenience: create session on the default manager."""
    return _default_manager.create_session(voice1_id, voice2_id)


def add_message(session_id: str, text: str, speaker: str) -> None:
    """Convenience: add message on the default manager."""
    return _default_manager.add_message(session_id, text, speaker)


def get_context(session_id: str) -> str:
    """Convenience: get context on the default manager."""
    return _default_manager.get_context(session_id)
