from __future__ import annotations

import tempfile
from pathlib import Path
from typing import BinaryIO, Protocol

from .config import get_settings


class TranscriptionEngine(Protocol):
    def transcribe_upload(
        self, filename: str, file_obj: BinaryIO, language: str | None = None
    ) -> dict: ...


class WhisperEngine:
    def __init__(self) -> None:
        from faster_whisper import WhisperModel

        settings = get_settings()
        self.model = WhisperModel(
            settings.whisper_model_size,
            device=settings.device,
            compute_type=settings.compute_type,
        )
        self.beam_size = settings.beam_size

    def transcribe_upload(self, filename: str, file_obj: BinaryIO, language: str | None = None) -> dict:
        suffix = Path(filename).suffix or '.tmp'
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(file_obj.read())
            temp_path = Path(temp_file.name)

        try:
            segments, info = self.model.transcribe(
                str(temp_path),
                beam_size=self.beam_size,
                language=language or None,
                vad_filter=True,
                condition_on_previous_text=False,
            )
            text = ' '.join(segment.text.strip() for segment in segments if segment.text.strip())
            return {
                'text': text,
                'language': info.language,
                'duration_seconds': info.duration,
            }
        finally:
            temp_path.unlink(missing_ok=True)


class OpenAIEngine:
    def __init__(self) -> None:
        from openai import OpenAI

        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError(
                'OPENAI_API_KEY is not configured but TRANSCRIBER_BACKEND=openai.'
            )
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.primary_model = settings.openai_transcribe_model
        self.fallback_model = settings.openai_transcribe_fallback_model

    def transcribe_upload(self, filename: str, file_obj: BinaryIO, language: str | None = None) -> dict:
        suffix = Path(filename).suffix or '.tmp'
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(file_obj.read())
            temp_path = Path(temp_file.name)

        try:
            try:
                return self._call_openai(self.primary_model, temp_path, language)
            except Exception:
                if not self.fallback_model or self.fallback_model == self.primary_model:
                    raise
                return self._call_openai(self.fallback_model, temp_path, language)
        finally:
            temp_path.unlink(missing_ok=True)

    def _call_openai(self, model: str, path: Path, language: str | None) -> dict:
        kwargs: dict = {
            'model': model,
            'response_format': 'verbose_json' if model == 'whisper-1' else 'json',
        }
        if language:
            kwargs['language'] = language

        with path.open('rb') as audio:
            kwargs['file'] = audio
            result = self.client.audio.transcriptions.create(**kwargs)

        text = getattr(result, 'text', '') or ''
        language_out = getattr(result, 'language', None)
        duration = getattr(result, 'duration', None)
        return {
            'text': text,
            'language': language_out,
            'duration_seconds': float(duration) if duration is not None else None,
        }


def build_engine() -> TranscriptionEngine:
    backend = get_settings().backend
    if backend == 'openai':
        return OpenAIEngine()
    if backend != 'local':
        raise RuntimeError(
            f'Unknown TRANSCRIBER_BACKEND={backend!r}. Use "local" or "openai".'
        )
    return WhisperEngine()
