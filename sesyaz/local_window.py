"""Free local dictation with preview and explicit copying only."""
import os

from PySide6.QtCore import Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton

from sesyaz.audio.recorder import AudioRecorder
from sesyaz.transcription.local_stream import LocalWorker
from sesyaz.ui.local_settings import LocalSettings
from sesyaz.waveform_widget import WaveformWidget


class LocalWindow(QWidget):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.recording = False
        self.closing = False
        self.worker = None
        self.recorder = None
        self.settings_dialog = None
        self.setWindowTitle("Sesyaz · Ücretsiz Türkçe dikte")
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setStyleSheet("""
            QWidget { background: #171c26; color: #f2f4f8; font-family: Inter; font-size: 13px; }
            QPushButton { background: #303a4e; border: 0; border-radius: 8px; padding: 9px 14px; }
            QPushButton:hover { background: #42516a; }
            QTextEdit { background: #0e121a; border: 1px solid #37445b; border-radius: 8px; padding: 8px; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        header = QHBoxLayout()
        self.status = QLabel("Hazırlanıyor…")
        header.addWidget(self.status, 1)
        self.settings_button = QPushButton("Ayarlar")
        header.addWidget(self.settings_button)
        root.addLayout(header)
        self.wave = WaveformWidget(self)
        root.addWidget(self.wave)
        self.preview = QTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Konuşman burada yazıya dönüşecek.")
        root.addWidget(self.preview)
        controls = QHBoxLayout()
        self.pause = QPushButton("Duraklat")
        self.finish_button = QPushButton("Bitir")
        self.copy_button = QPushButton("Kopyala")
        self.close_button = QPushButton("Kapat")
        for button in (self.pause, self.finish_button, self.copy_button, self.close_button):
            controls.addWidget(button)
        root.addLayout(controls)
        note = QLabel("Türkçe · Ücretsiz · Ses bilgisayarında işlenir · Win+H")
        note.setStyleSheet("color: #a4b0c7; font-size: 11px;")
        root.addWidget(note)
        self.pause.clicked.connect(self.toggle_pause)
        self.finish_button.clicked.connect(self.toggle)
        self.copy_button.clicked.connect(self.copy_text)
        self.close_button.clicked.connect(self.close)
        self.settings_button.clicked.connect(self.open_settings)
        self.pause.setEnabled(False)
        self.finish_button.setEnabled(False)
        self.copy_button.setEnabled(False)
        self.resize(550, 300)

    def start(self):
        if self.worker and self.worker.isRunning():
            return
        if self.worker:
            self.worker.deleteLater()
            self.recorder.deleteLater()
        self.preview.clear()
        self.preview.setReadOnly(True)
        self.copy_button.setEnabled(False)
        self.pause.setEnabled(False)
        self.finish_button.setEnabled(False)
        self.finish_button.setText("Bitir")
        self.pause.setText("Duraklat")
        self.status.setText("Model hazırlanıyor…")
        self.recorder = AudioRecorder(self, keep_audio=False, device=self.config.get("microphone"))
        self.worker = LocalWorker(self.config.get("local_model_dir"), self, options={
            "silence_seconds": self.config.get("silence_seconds", 0.7),
            "voice_threshold": self.config.get("voice_threshold", 0.004),
            "live_insert": False,
            "preview_enabled": self.config.get("live_preview", True),
        })
        self.recorder.audio_level.connect(self.wave.push_level)
        self.recorder.audio_chunk.connect(self.worker.feed, Qt.ConnectionType.DirectConnection)
        self.worker.ready.connect(self.begin)
        self.worker.partial.connect(self.show_text)
        self.worker.done.connect(self.completed)
        self.worker.error.connect(self.failed)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()

    def begin(self):
        if self.closing:
            self.worker.cancel()
            return
        error = self.recorder.start()
        if error:
            self.failed(error)
            return
        self.recording = True
        self.status.setText("Dinliyorum…")
        self.pause.setEnabled(True)
        self.finish_button.setEnabled(True)
        if self.settings_dialog:
            self.recorder.pause()

    def show_text(self, text):
        self.preview.setPlainText(text)
        self.copy_button.setEnabled(bool(text.strip()))

    def toggle_pause(self):
        if self.recorder.is_paused():
            self.recorder.resume()
            self.pause.setText("Duraklat")
            self.status.setText("Dinliyorum…")
        else:
            self.recorder.pause()
            self.pause.setText("Devam et")
            self.status.setText("Duraklatıldı")

    def toggle(self):
        if self.recording:
            self.recorder.stop()
            self.recording = False
            self.pause.setEnabled(False)
            self.finish_button.setEnabled(False)
            self.status.setText("Metin tamamlanıyor…")
            self.worker.finish()
        elif not self.worker or not self.worker.isRunning():
            self.start()

    def completed(self, text):
        self.show_text(text)
        self.status.setText("Metin hazır" if text.strip() else "Konuşma algılanamadı")
        self.finish_button.setText("Yeniden başlat")
        self.finish_button.setEnabled(True)
        self.preview.setReadOnly(False)

    def copy_text(self):
        QApplication.clipboard().setText(self.preview.toPlainText())
        self.status.setText("Kopyalandı")

    def failed(self, message):
        self.recorder.stop()
        self.recording = False
        self.worker.cancel()
        self.status.setText("Dikte çalışamadı")
        self.preview.setPlainText(message)
        self.pause.setEnabled(False)

    def open_settings(self):
        if self.settings_dialog:
            self.settings_dialog.raise_()
            return
        if self.recording and not self.recorder.is_paused():
            self.toggle_pause()
        self.settings_dialog = LocalSettings(self.config)
        self.settings_dialog.finished.connect(self.settings_closed)
        self.settings_dialog.show()

    def settings_closed(self):
        self.settings_dialog = None

    def worker_finished(self):
        if self.closing:
            QApplication.instance().quit()

    def closeEvent(self, event):
        self.closing = True
        if self.settings_dialog:
            self.settings_dialog.close()
        if self.recorder:
            self.recorder.stop()
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1000)
        event.accept()
        QApplication.instance().quit()


def run_local(app, config):
    name = f"sesyaz-local-{os.getuid()}"
    client = QLocalSocket()
    client.connectToServer(name)
    if client.waitForConnected(300):
        client.write(b"toggle\n")
        client.waitForBytesWritten(500)
        return 0
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(name):
        raise RuntimeError("Sesyaz kısayolu açılamadı")
    window = LocalWindow(config)
    app.setQuitOnLastWindowClosed(True)

    def incoming():
        sock = server.nextPendingConnection()

        def received():
            if b"toggle" in bytes(sock.readAll()):
                window.toggle()
            sock.disconnectFromServer()

        sock.readyRead.connect(received)
        sock.disconnected.connect(sock.deleteLater)
        if sock.bytesAvailable():
            received()

    server.newConnection.connect(incoming)
    window.show()
    window.start()
    result = app.exec()
    server.close()
    return result
