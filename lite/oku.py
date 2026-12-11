"""SesYaz Oku • Türkçe metni yerel Piper ile dinle veya WAV olarak kaydet."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib

ROOT = Path(__file__).resolve().parent


class Reader(Gtk.Window):
    def __init__(self):
        super().__init__(title="SesYaz Oku")
        self.set_default_size(600, 370)
        self.set_border_width(20)
        self.set_icon_from_file(str(ROOT / "logo.png"))
        self.connect("destroy", self.close_window)
        self.proc = None
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.add(box)
        title = Gtk.Label(xalign=0)
        title.set_markup("<big><b>Metni seslendir</b></big>    Türkçe  ·  Çevrimdışı")
        box.pack_start(title, False, False, 0)
        self.text = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.text.set_left_margin(12)
        self.text.set_right_margin(12)
        self.text.set_top_margin(12)
        scroll = Gtk.ScrolledWindow()
        scroll.set_shadow_type(Gtk.ShadowType.IN)
        scroll.add(self.text)
        box.pack_start(scroll, True, True, 0)
        self.status = Gtk.Label(label="Metni yazın veya yapıştırın.", xalign=0)
        box.pack_start(self.status, False, False, 0)
        row = Gtk.Box(spacing=10)
        box.pack_start(row, False, False, 0)
        self.listen = Gtk.Button.new_from_icon_name("media-playback-start", Gtk.IconSize.BUTTON)
        self.listen.set_label("Dinle")
        self.listen.get_style_context().add_class("suggested-action")
        self.save = Gtk.Button(label="WAV kaydet…")
        self.stop = Gtk.Button(label="Durdur")
        self.stop.set_sensitive(False)
        for widget in [self.listen, self.stop, self.save]:
            row.pack_start(widget, False, False, 0)
        self.listen.connect("clicked", self.start)
        self.save.connect("clicked", self.start)
        self.stop.connect("clicked", self.cancel)

    def start(self, button):
        buf = self.text.get_buffer()
        text = buf.get_text(*buf.get_bounds(), False).strip()
        if not text:
            self.status.set_text("Önce bir metin girin.")
            return
        self.target = None
        if button == self.save:
            dialog = Gtk.FileChooserNative.new("Ses dosyasını kaydet", self,
                                               Gtk.FileChooserAction.SAVE, "Kaydet", "İptal")
            dialog.set_current_name("SesYaz.wav")
            dialog.set_do_overwrite_confirmation(True)
            if dialog.run() == Gtk.ResponseType.ACCEPT:
                self.target = dialog.get_filename()
            dialog.destroy()
            if not self.target:
                return
        self.temp = tempfile.TemporaryDirectory()
        self.wav = Path(self.temp.name) / "oku.wav"
        self.playing = self.cancelled = False
        self.listen.set_sensitive(False)
        self.save.set_sensitive(False)
        self.stop.set_sensitive(True)
        self.status.set_text("Ses hazırlanıyor…")
        try:
            with tempfile.TemporaryFile() as source:
                source.write((" ".join(text.splitlines()) + "\n").encode())
                source.seek(0)
                self.proc = subprocess.Popen([ROOT / "piper/piper", "-m",
                                              ROOT / "tr_TR-dfki-medium.onnx", "-f", self.wav],
                                             stdin=source)
            GLib.timeout_add(100, self.check)
        except OSError as exc:
            self.finish(str(exc))

    def check(self):
        if self.proc.poll() is None:
            return True
        if self.cancelled:
            return self.finish("Durduruldu.")
        if self.proc.returncode:
            return self.finish("Ses işlemi başarısız oldu. Ses çıkışını ve kurulumu kontrol edin.")
        if self.playing:
            return self.finish("Dinleme tamamlandı.")
        try:
            if self.target:
                shutil.copyfile(self.wav, self.target)
                return self.finish("WAV kaydedildi.")
            self.proc = subprocess.Popen(["paplay", self.wav])
            self.playing = True
            self.status.set_text("Seslendiriliyor…")
            return True
        except OSError as exc:
            return self.finish(str(exc))

    def finish(self, message):
        self.proc = None
        self.temp.cleanup()
        self.status.set_text(message)
        self.listen.set_sensitive(True)
        self.save.set_sensitive(True)
        self.stop.set_sensitive(False)
        return False

    def cancel(self, *_):
        self.cancelled = True
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()

    def close_window(self, *_):
        self.cancel()
        if self.proc:
            self.proc.wait()
            self.temp.cleanup()
        Gtk.main_quit()


if __name__ == "__main__":
    Reader().show_all()
    Gtk.main()
