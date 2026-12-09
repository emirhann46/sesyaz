"""Bounded, microphone-to-text local decoding; no network or API key."""
import queue
import threading
import time
from collections import deque

import numpy as np
from PySide6.QtCore import QThread, Signal


class Utterances:
    def __init__(self, model, emit, sample_rate=16000, insert=None, silence_seconds=0.7, voice_threshold=0.004, live_insert=False, preview_enabled=True):
        self.model = model
        self.emit = emit
        self.rate = sample_rate
        self.committed = []
        self.frames = []
        self.samples = 0
        self.voiced = 0
        self.silence = 0
        self.preroll = deque(maxlen=5)
        self.last_preview = 0.0
        self.latest = ""
        self.insert = insert or (lambda text: None)
        self.previous_words = []
        self.published_words = []
        self.silence_seconds = silence_seconds
        self.voice_threshold = voice_threshold
        self.live_insert = live_insert
        self.preview_enabled = preview_enabled

    @staticmethod
    def clean(text):
        text = " ".join(text.split())
        return text if any(c.isalnum() for c in text) else ""

    def publish_stable(self, preview):
        words = preview.split()
        common = 0
        for old, new in zip(self.previous_words, words):
            if old.casefold() != new.casefold():
                break
            common += 1
        # Keep the last word provisional; append only stable, complete words.
        stable = words[:min(common, max(0, len(words) - 1))]
        if stable[:len(self.published_words)] == self.published_words:
            delta = stable[len(self.published_words):]
            if delta:
                self.insert(" ".join(delta) + " ")
                self.published_words = stable
        self.previous_words = words

    def text(self, pending=""):
        return " ".join(self.committed + ([pending] if pending else [])).strip()

    def accept(self, raw):
        audio = np.asarray(raw).reshape(-1).astype(np.float32) / 32768.0
        if not len(audio):
            return
        speaking = float(np.sqrt(np.mean(audio * audio))) >= self.voice_threshold
        if not self.frames:
            if not speaking:
                self.preroll.append(audio)
                return
            self.frames.extend(self.preroll)
            self.samples = sum(len(x) for x in self.frames)
            self.preroll.clear()
        self.frames.append(audio)
        self.samples += len(audio)
        self.voiced += len(audio) if speaking else 0
        self.silence = 0 if speaking else self.silence + len(audio)
        if self.silence >= int(self.rate * self.silence_seconds) or self.samples >= self.rate * 20:
            self.commit()
        elif self.preview_enabled and self.voiced >= self.rate * 0.3 and time.monotonic() - self.last_preview >= 0.65:
            preview = self.clean(self.model.transcribe(np.concatenate(self.frames), mode="ctc", lang="tr"))
            if self.live_insert:
                self.publish_stable(preview)
            self.last_preview = time.monotonic()
            text = self.text(preview)
            if text != self.latest:
                self.latest = text
                self.emit(text)

    def commit(self):
        if self.frames and self.voiced >= self.rate * 0.2:
            final = self.clean(self.model.transcribe(np.concatenate(self.frames), lang="tr", beam=3))
            words = final.split()
            # Published words are immutable: never erase text in another application.
            remaining = words[len(self.published_words):]
            if remaining:
                self.insert(" ".join(remaining) + " ")
            actual = self.published_words + remaining
            if actual:
                self.committed.append(" ".join(actual))
        self.previous_words = []
        self.published_words = []
        self.frames = []
        self.samples = self.voiced = self.silence = 0
        self.latest = self.text()
        self.emit(self.latest)

    def finish(self):
        self.commit()
        return self.text()


class LocalWorker(QThread):
    _model_cache = None
    _model_path = None
    ready = Signal()
    partial = Signal(str)
    insert = Signal(str)
    done = Signal(str)
    error = Signal(str)

    def __init__(self, model_dir, parent=None, options=None):
        super().__init__(parent)
        self.model_dir = model_dir
        self.options = options or {}
        self.blocks = queue.Queue(maxsize=64)
        self.finishing = threading.Event()
        self.cancelled = threading.Event()
        self.overflow = threading.Event()

    def feed(self, block):
        if self.cancelled.is_set() or self.finishing.is_set():
            return
        try:
            self.blocks.put_nowait(block)
        except queue.Full:
            self.overflow.set()

    def finish(self):
        self.finishing.set()

    def cancel(self):
        self.cancelled.set()

    def run(self):
        try:
            from duyu_small import DuyuSmall
            if LocalWorker._model_cache is None or LocalWorker._model_path != self.model_dir:
                LocalWorker._model_cache = DuyuSmall(self.model_dir, quant="int8", threads=4, lang="tr", beam=3)
                LocalWorker._model_path = self.model_dir
            model = LocalWorker._model_cache
            self.ready.emit()
            utterances = Utterances(model, self.partial.emit, insert=self.insert.emit, **self.options)
            while not self.cancelled.is_set():
                if self.overflow.is_set():
                    raise RuntimeError("Ses işleme yetişemedi. Kaydı durdurup tekrar deneyin.")
                try:
                    block = self.blocks.get(timeout=0.08)
                except queue.Empty:
                    if self.finishing.is_set():
                        self.done.emit(utterances.finish())
                        return
                    continue
                utterances.accept(block)
        except Exception as exc:
            if not self.cancelled.is_set():
                self.error.emit(str(exc))
