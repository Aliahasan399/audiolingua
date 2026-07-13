"""Thread-safe singleton task manager for pipeline orchestration."""

import uuid
import threading
from datetime import datetime


class _TaskManager:
    """Manages lifecycle and status of all translation pipeline tasks.

    This class is not meant to be instantiated directly; use the module-level
    ``TaskManager`` singleton instead.
    """

    def __init__(self):
        self._tasks: dict[str, dict] = {}
        self._lock = threading.Lock()

    def create_task(
        self, file_path: str, source_lang: str, target_lang: str,
        voice: str = "default", emotion: str = "neutral",
    ) -> str:
        """Register a new pipeline task and return its unique identifier.

        Parameters
        ----------
        file_path : str
            Absolute path to the uploaded audio file.
        source_lang : str
            Source language code or ``"auto"``.
        target_lang : str
            Target language code.
        voice : str
            Voice profile key (default ``"default"``).

        Returns
        -------
        str
            12-character hex task id.
        """
        task_id = uuid.uuid4().hex[:12]
        with self._lock:
            self._tasks[task_id] = {
                "task_id": task_id,
                "status": "queued",
                "progress": 0.0,
                "stage": "queued",
                "file_path": file_path,
                "source_lang": source_lang,
                "target_lang": target_lang,
                "voice": voice,
                "emotion": emotion,
                "created_at": datetime.now().isoformat(),
                "error": None,
            }
        return task_id

    def update_status(self, task_id: str, **kwargs):
        """Update arbitrary fields on a task's status record.

        Parameters
        ----------
        task_id : str
            Target task identifier.
        **kwargs
            Key-value pairs to merge into the task dict.
        """
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id].update(kwargs)

    def get_status(self, task_id: str) -> dict | None:
        """Return the full status dict for *task_id*, or ``None``."""
        with self._lock:
            return self._tasks.get(task_id)

    def start_pipeline(self, task_id: str):
        """Launch the full audio-translation pipeline in a background daemon thread.

        Parameters
        ----------
        task_id : str
            Identifier of the task to process.
        """
        from backend.pipeline.orchestrator import run_pipeline

        threading.Thread(target=run_pipeline, args=(task_id,), daemon=True).start()

    def start_tts(self, task_id: str):
        """Launch the text-to-speech pipeline in a background daemon thread.

        Parameters
        ----------
        task_id : str
            Identifier of the task to process.
        """
        from backend.pipeline.orchestrator import run_tts_pipeline

        threading.Thread(target=run_tts_pipeline, args=(task_id,), daemon=True).start()

    def start_cloned_tts(self, task_id: str):
        """Launch the voice-cloned text-to-speech pipeline.

        Parameters
        ----------
        task_id : str
            Identifier of the task to process.
        """
        from backend.pipeline.orchestrator import run_cloned_tts_pipeline

        threading.Thread(target=run_cloned_tts_pipeline, args=(task_id,), daemon=True).start()

    def start_podcast(self, task_id: str):
        """Launch the podcast generation pipeline."""
        from backend.pipeline.orchestrator import run_podcast_pipeline

        threading.Thread(target=run_podcast_pipeline, args=(task_id,), daemon=True).start()

    def start_dub(self, task_id: str):
        """Launch the video dubbing pipeline."""
        from backend.pipeline.orchestrator import run_dub_pipeline

        threading.Thread(target=run_dub_pipeline, args=(task_id,), daemon=True).start()

    def start_emotion_stt(self, task_id: str):
        """Launch the emotion-aware STT pipeline."""
        from backend.pipeline.orchestrator import run_emotion_stt_pipeline

        threading.Thread(target=run_emotion_stt_pipeline, args=(task_id,), daemon=True).start()

    def start_face_swap(self, task_id: str):
        """Launch the audio face swap pipeline."""
        from backend.pipeline.orchestrator import run_face_swap_pipeline

        threading.Thread(target=run_face_swap_pipeline, args=(task_id,), daemon=True).start()


# Module-level singleton -- importers use ``TaskManager`` directly.
TaskManager = _TaskManager()
