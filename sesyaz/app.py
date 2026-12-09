import importlib.util
import sys

from PySide6.QtWidgets import QApplication

from sesyaz.config.config_manager import ConfigManager
from sesyaz.config.keyring_manager import KeyringManager
from sesyaz.main_window import VoiceBarWindow
from sesyaz.ui.setup_dialog import SetupDialog


def main() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    config = ConfigManager()

    if config.get("provider") == "duyu-local":
        if importlib.util.find_spec("duyu_small") is not None:
            from sesyaz.local_window import run_local
            return run_local(app, config)
        print(
            "Sesyaz: yerel model (duyu-small) kurulu değil, OpenAI moduna geçiliyor. "
            "Kurulum için README'ye bakın.",
            file=sys.stderr,
        )

    # First run or missing API key → show setup dialog
    if not KeyringManager.has_key() or config.get("first_run", True):
        dialog = SetupDialog()
        if dialog.exec() != SetupDialog.DialogCode.Accepted:
            return 0
        config.set("first_run", False)

    if not KeyringManager.has_key():
        return 1

    app.setQuitOnLastWindowClosed(False)

    window = VoiceBarWindow(config)
    window.show()
    window.start_recording()

    return app.exec()
