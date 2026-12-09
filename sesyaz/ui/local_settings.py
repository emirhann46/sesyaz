"""Settings for free local dictation, independent of the legacy cloud UI."""
import sounddevice as sd
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QComboBox, QDoubleSpinBox,
    QCheckBox, QLabel, QDialogButtonBox,
)


class LocalSettings(QDialog):
    def __init__(self, config):
        # Separate focusable window: the microphone bar never takes input focus.
        super().__init__()
        self.config = config
        self.setWindowTitle("Sesyaz · Ayarlar")
        self.setMinimumWidth(400)
        self.setStyleSheet("""
            QWidget { background: #171c26; color: #f2f4f8; font-family: Inter; font-size: 13px; }
            QComboBox, QDoubleSpinBox { background: #263144; padding: 6px; border: 1px solid #42516a; border-radius: 5px; }
            QPushButton { background: #303a4e; padding: 8px 14px; border-radius: 6px; }
        """)
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)
        title = QLabel("Sesyaz ayarları")
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        root.addWidget(title)
        form = QFormLayout()
        self.microphone = QComboBox()
        self.microphone.addItem("Sistem varsayılanı", None)
        current = config.get("microphone")
        try:
            for device in sd.query_devices():
                if device["max_input_channels"] > 0:
                    name = device["name"]
                    self.microphone.addItem(name, name)
        except sd.PortAudioError:
            pass
        if current and self.microphone.findData(current) == -1:
            self.microphone.addItem(f"{current} (bağlı değil)", current)
        self.microphone.setCurrentIndex(max(0, self.microphone.findData(current)))
        form.addRow("Mikrofon", self.microphone)
        self.silence = QDoubleSpinBox()
        self.silence.setRange(0.4, 2.0)
        self.silence.setSingleStep(0.1)
        self.silence.setSuffix(" sn")
        self.silence.setValue(float(config.get("silence_seconds", 0.7)))
        self.silence.setToolTip("Konuşmadaki duraklama bu süreye ulaşınca cümle tamamlanır.")
        form.addRow("Cümle bekleme süresi", self.silence)
        self.sensitivity = QComboBox()
        for name, threshold in [("Hassas · sessiz ortam", 0.002), ("Normal", 0.004), ("Daha az hassas · gürültülü ortam", 0.008)]:
            self.sensitivity.addItem(name, threshold)
        self.sensitivity.setCurrentIndex(max(0, self.sensitivity.findData(config.get("voice_threshold", 0.004))))
        form.addRow("Ses algılama", self.sensitivity)
        root.addLayout(form)
        self.live = QCheckBox("Konuşurken metni göster")
        self.live.setChecked(bool(config.get("live_preview", True)))
        root.addWidget(self.live)
        hint = QLabel("Kapalıysa metin cümle bitince görünür.\nAyarlar bir sonraki diktede uygulanır.\n\nWin+H: başlat / bitir · Türkçe · Ücretsiz, yerel")
        hint.setStyleSheet("color: #a4b0c7;")
        hint.setWordWrap(True)
        root.addWidget(hint)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet("color: #ff9e9e;")
        root.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Kaydet")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Vazgeç")
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

    def save(self):
        try:
            self.config.update({
                "microphone": self.microphone.currentData(),
                "silence_seconds": self.silence.value(),
                "voice_threshold": self.sensitivity.currentData(),
                "live_preview": self.live.isChecked(),
            })
        except OSError as exc:
            self.error.setText(f"Ayarlar kaydedilemedi: {exc}")
            return
        self.accept()
