"""SesYaz Lite • KDE Plasma 6, Ubuntu 24.04 amd64."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
from subprocess import run
import tempfile

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: F401

SRC = Path(__file__).resolve().parent
ROOT = Path.home() / ".local/opt/sesyaz-lite"
APPS = Path.home() / ".local/share/applications"
VOICE = "tr_TR-dfki-medium.onnx"
HF = "https://huggingface.co/"
VOICE_URL = HF + "rhasspy/piper-voices/resolve/main/tr/tr_TR/dfki/medium/" + VOICE
LAYER = "libgtk-layer-shell0_0.8.2-1build2_amd64.deb"
FILES = {
    "handy.deb": ("https://github.com/cjpais/Handy/releases/download/v0.10.3/Handy_0.10.3_amd64.deb",
                  "13e50de3a4dd43b91742659d332f3797bf365169444826bc7c0e7fc192c3550e"),
    LAYER: ("https://archive.ubuntu.com/ubuntu/pool/universe/g/gtk-layer-shell/" + LAYER,
            "7e3010154387c4e84a3197210495e4a19ec5f166872e25f57b3354d2e7ab48da"),
    "turbo.bin": (HF + "ggerganov/whisper.cpp/resolve/main/ggml-large-v3-turbo-q5_0.bin",
                  "394221709cd5ad1f40c46e6031ca61bce88931e6e088c188294c6d5a55ffa7e2"),
    "piper.tar.gz": ("https://github.com/rhasspy/piper/releases/download/2023.11.14-2/piper_linux_x86_64.tar.gz",
                     "a50cb45f355b7af1f6d758c1b360717877ba0a398cc8cbe6d2a7a3a26e225992"),
    VOICE: (VOICE_URL, "2844717f524ab965d3fe86e60562cbb601d3e456836efcc2196cc3a14112a8fb"),
    VOICE + ".json": (VOICE_URL + ".json", "13ebd7810f1b61b5027583cf3131a0a233b6ea81c38f2200ebc4ff41c3cca039"),
}


def fetch(folder, name):
    url, expected = FILES[name]
    dest = folder / name
    cache = os.getenv("SESYAZ_DOWNLOADS")
    print("Doğrulanıyor →", name, flush=True)
    if cache and (Path(cache) / name).is_file():
        shutil.copyfile(Path(cache) / name, dest)
    else:
        run(["curl", "-fL", "--retry", "3", "--proto", "=https", "-o", dest, url], check=True)
    with dest.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise SystemExit("SHA-256 uyuşmadı → " + name)
    return dest


def prepare(tmp, choose_model):
    app = tmp / "app"
    app.mkdir(mode=0o700)
    for name in ["handy.deb", LAYER]:
        run(["dpkg-deb", "-x", fetch(tmp, name), app / "hd"], check=True)
    run(["tar", "-xzf", fetch(tmp, "piper.tar.gz"), "-C", app], check=True)
    for name in [VOICE, VOICE + ".json"]:
        fetch(tmp, name).rename(app / name)
    shutil.copy2(SRC.parent / "logo.png", app)
    for name in ["handy", "oku.py", "test.sh"]:
        shutil.copy2(SRC / name, app)
    binary = app / "hd/usr/bin"
    (binary / "portable").write_text("Handy Portable Mode\n")
    data = binary / "Data"
    (data / "models").mkdir(parents=True)
    model = "whisper-tr-turbo-q5"
    if not choose_model:
        fetch(tmp, "turbo.bin").rename(data / "models" / (model + ".bin"))
    result = run([app / "handy", "--list-models", "--json"], check=True, stdout=-1)
    if not choose_model and model.encode() not in result.stdout:
        raise SystemExit("Handy modeli göremedi.")
    path = data / "settings_store.json"
    settings = json.loads(path.read_text())
    settings["settings"].update(
        selected_model="" if choose_model else model, selected_language="tr", spoken_languages=["tr"],
        onboarding_completed=True, app_language="tr", paste_method="none",
        clipboard_handling="copy_to_clipboard", shortcut_activation="toggle",
        audio_feedback=True, overlay_style="live" if choose_model else "minimal", log_level="warn",
        recording_retention_period="never", update_checks_enabled=False,
    )
    path.write_text(json.dumps(settings, ensure_ascii=False, indent=2))
    run([app / "piper/piper", "-m", app / VOICE, "-f", tmp / "test.wav"],
        input="Deneme.\n", text=True, check=True)
    if (tmp / "test.wav").stat().st_size < 1000:
        raise SystemExit("Piper ses üretemedi.")
    return app


def launchers():
    APPS.mkdir(parents=True, exist_ok=True)
    link = Path.home() / ".local/bin/handy"
    link.parent.mkdir(parents=True, exist_ok=True)
    if not link.exists() and not link.is_symlink():
        link.symlink_to(ROOT / "handy")
    commands = {
        "sesyaz": ("Handy Dikte", f'"{ROOT}/handy" --start-hidden --toggle-transcription'),
        "sesyaz-oku": ("SesYaz Oku", f'/usr/bin/python3 "{ROOT}/oku.py"'),
        "Handy": ("Handy", f'"{ROOT}/handy"'),
    }
    for key, (name, command) in commands.items():
        dest = APPS / (key + ".desktop")
        if dest.exists():
            backup = ROOT / (key + ".desktop.bak")
            if not backup.exists():
                shutil.copy2(dest, backup)
        icon = ROOT / ("logo.png" if key == "sesyaz-oku" else "hd/usr/share/icons/hicolor/128x128/apps/handy.png")
        entry = (f"[Desktop Entry]\nType=Application\nName={name}\nExec={command}\n"
                 f"Icon={icon}\nTerminal=false\nCategories=Utility;\nStartupNotify=false\n")
        if key == "sesyaz":
            entry += "X-KDE-Shortcuts=Meta+H\nKeywords=SesYaz;Dikte;\n"
        if key == "Handy":
            entry += "StartupWMClass=handy\n"
        with tempfile.NamedTemporaryFile(mode="w", dir=APPS, delete=False) as f:
            f.write(entry)
        os.replace(f.name, dest)
    if shutil.which("kbuildsycoca6"):
        run(["kbuildsycoca6"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--choose-model", action="store_true", help="Modeli kurulumdan sonra Handy içinden seç")
    args = parser.parse_args()
    if os.geteuid() == 0 or platform.machine() != "x86_64":
        raise SystemExit("x86_64 Linux üzerinde normal kullanıcı olarak çalıştırın.")
    for tool in ["curl", "dpkg-deb", "tar", "paplay"]:
        if not shutil.which(tool):
            raise SystemExit("Eksik komut → " + tool)
    ROOT.parent.mkdir(parents=True, exist_ok=True)
    if ROOT.exists():
        raise SystemExit(f"Mevcut kurulumu korumak için duruldu. Önce {ROOT} dizinini taşıyın.")
    with tempfile.TemporaryDirectory(dir=ROOT.parent) as tmp:
        prepare(Path(tmp), args.choose_model).rename(ROOT)
    launchers()
    if args.choose_model:
        print("Önce Handy uygulamasında Türkçeyi destekleyen bir model seçip indirin.")
    print("SesYaz kuruldu. Win+H ile başlatıp bitirin. Ctrl+V ile yapıştırın.")
