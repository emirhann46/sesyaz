<div align="center">
  <img src="logo.png" width="106" alt="SesYaz" />
  <h1>SesYaz Lite</h1>
  <p><b>KDE Plasma'da çevrimdışı Türkçe dikte ve seslendirme</b></p>
  <p><kbd>Win</kbd> + <kbd>H</kbd> ile konuşmaya başla, tekrar basıp bitir, <kbd>Ctrl</kbd> + <kbd>V</kbd> ile yapıştır.</p>
</div>

SesYaz, [Handy](https://github.com/cjpais/Handy) ve [Piper](https://github.com/rhasspy/piper) uygulamalarını Türkçe modellerle kurar. KDE kısayolunu ayarlar ve Türkçe bir okuma penceresi ekler. İlk kurulum için internet gerekir. Dikte ve seslendirme bilgisayarda çalışır, API anahtarı gerekmez.

| İşlem | Bileşen | Kullanım |
| --- | --- | --- |
| Konuşmayı metne çevirme | [Whisper Large v3 Turbo Q5_0](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-large-v3-turbo-q5_0.bin) | Handy Dikte veya Win+H |
| Mikrofon, dil ve model ayarı | Handy 0.10.3 | Handy |
| Yazıyı dinleme ve WAV kaydı | [Piper tr_TR-dfki-medium](https://huggingface.co/rhasspy/piper-voices/tree/main/tr/tr_TR/dfki/medium) | SesYaz Oku |

## Kurulum

Hedef sistem KDE neon / Ubuntu 24.04 x86_64, Plasma 6 ve Python 3.12. Test kurulumunda modeller dahil yaklaşık **748 MiB** disk alanı kullanıldı. Kurulum sırasında geçici dosyalar için ek alan gerekir. RAM ve ekran kartı belleği kullanımı donanıma ve kayıt süresine bağlıdır.

Sistemde eksik olan bağımlılıkları paket yöneticinizle yükleyin.

```bash
sudo apt install git curl python3-gi gir1.2-gtk-3.0 libwebkit2gtk-4.1-0 libayatana-appindicator3-1 pulseaudio-utils ffmpeg
```

Kurucuyu normal kullanıcı olarak çalıştırın.

```bash
git clone https://github.com/emirhann46/sesyaz.git
cd sesyaz
./install.sh
```

Modeli kendiniz seçmek istiyorsanız kurulum komutu olarak `./install.sh --choose-model` kullanın. Bu seçenek Whisper'ı indirmez. Menüden **Handy** uygulamasını açın, Modeller bölümünden Türkçe destekli bir model indirin ve seçin. Canlı dikte için Nemotron Streaming 3.5 kullanılabilir. Dil listesinden Türkçe seçin. Model seçimi disk kullanımını değiştirir.

Kurucu indirdiği dosyaların SHA-256 özetini denetler ve programları `~/.local/opt/sesyaz-lite` altına kurar. İndirme adresleri ve beklenen özetler [kurulum betiğinde](lite/install.py) bulunur. Modeller depoda tutulmaz. Önceki Sesyaz menü girdileri kurulum dizininde `.desktop.bak` uzantısıyla saklanır. Kurucu mevcut Lite dizininin üzerine yazmaz.

## Kullanım ve gizlilik

- İlk açılışta model yüklenirken bekleyin. Dikte, kaydı bitirince metni panoya kopyalar. Canlı önizleme yoktur. Kısayol çalışmazsa Sistem Ayarları → Klavye → Kısayollar bölümünde **Handy Dikte** için Meta+H atayın.
- Ses kaydı saklama ayarı kapalıdır. Dikte metni pano geçmişinde kalabilir. Hassas metinler için KDE pano geçmişi ayarlarını kontrol edin.
- **SesYaz Oku** penceresine metni yapıştırın. **Dinle**, **Durdur** ve **WAV kaydet** düğmelerini kullanın. Tek hazır ses kullanılır. Ses klonlama veya duygu seçimi yoktur.
- Sabitlenmiş Handy sürümünde otomatik güncelleme denetimi kapalıdır. Güncellemeden önce Handy'yi tamamen kapatıp mevcut Lite dizinini yedekleyin.

## Mikrofonsuz deneme

```bash
~/.local/opt/sesyaz-lite/test.sh
```

Varsayılan Whisper kurulumuyla denenmiştir. Piper kısa bir Türkçe cümle üretir. FFmpeg sesi 16 kHz mono biçimine çevirir. Handy iki kez çözümler ve JSON çıktısında metni, model yükleme süresini ve iki işlem süresini gösterir. Bu test bileşenlerin birlikte çalıştığını sınar. İnsan sesiyle doğruluk kıyaslaması için ayrıca etiketli kayıt gerekir.

## Önceki sürüm ve geri dönüş

Önceki Duyu-small sürümünün kaynakları ve [kurulum belgesi](LEGACY.md) korunur. Bu sürüm için `./install-legacy.sh` kullanılabilir. Eski kurulum hâlâ duruyorsa Handy'yi kapatıp eski menü girdisini aşağıdaki gibi geri alabilirsiniz.

```bash
cd ~/.local/opt/sesyaz-lite
test -f sesyaz.desktop.bak && cp sesyaz.desktop.bak ~/.local/share/applications/sesyaz.desktop
kbuildsycoca6
```

## Kaynaklar ve kullanım koşulları

SesYaz, üçüncü taraf yazılım ve modellerini bir araya getirir. Her bileşen kendi lisansına tabidir. [Türkçe DFKI model kartı](https://huggingface.co/rhasspy/piper-voices/blob/main/tr/tr_TR/dfki/medium/MODEL_CARD) veri kümesi için CC BY-NC-SA 4.0 belirtir. Özellikle ticari kullanım ve yeniden dağıtım öncesinde koşulları inceleyin.
