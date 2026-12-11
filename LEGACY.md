<div align="center">
  <img src="logo.png" width="140" alt="Sesyaz logo" />
  <h1>Sesyaz</h1>
  <p><strong>Sesle yaz — Linux için sesli dikte</strong></p>
  <p>
    Windows'taki <kbd>Win</kbd>+<kbd>H</kbd> gibi: bir kısayola bas → konuş → metin hazır.<br/>
    Varsayılan olarak <b>ücretsiz ve çevrimdışı</b> çalışır; isteğe bağlı OpenAI Whisper API desteği de var.
  </p>
</div>

---

## İki çalışma modu

| | **Yerel (varsayılan)** | **OpenAI** |
|---|---|---|
| Maliyet | Ücretsiz | API anahtarı gerekir |
| Gizlilik | Ses bilgisayardan çıkmaz | Ses OpenAI'a gönderilir |
| İnternet | Gerekmez | Gerekir |
| Dil | Türkçe | Otomatik / seçilebilir |
| Canlı önizleme | Var (konuşurken yazar) | Yok (bitince yazar) |
| Model | [Duyu-small](https://huggingface.co/KaanAydinli/Duyu-small) (ONNX, int8, CPU) | `gpt-4o-mini-transcribe` |

## Özellikler

**Yerel mod**
- Konuşurken canlı metin önizlemesi; cümle bitince (duraklamayla) kesinleşir
- Duraklat / Devam et, Bitir, Kopyala butonları; metin ancak sen "Kopyala"ya basınca panoya gider
- Ayarlar paneli: mikrofon seçimi, cümle bekleme süresi, ses algılama hassasiyeti, canlı önizleme aç/kapat
- Tek kısayolla başlat / bitir (ikinci basış çalışan pencereyi tetikler)

**OpenAI modu**
- Minimal yüzen overlay bar, canlı ses dalgası, Duraklat / Devam et
- Transkripsiyon sonrası panoya kopyalama, isteğe bağlı otomatik yapıştırma (xdotool)
- API anahtarı sistem keyring / KWallet'ta saklanır

## Gereksinimler

- Linux + KDE Plasma + X11
- Python 3.11+
- Yerel mod için ~60 MB model dosyası ([aşağıda](#yerel-model-kurulumu))
- OpenAI modu için OpenAI API anahtarı; otomatik yapıştırma için `xdotool` (`sudo apt install xdotool`)

## Kurulum

```bash
git clone https://github.com/emirhann46/sesyaz.git
cd sesyaz
bash install-legacy.sh
```

### Yerel model kurulumu

Model bu repoya dahil değildir (Apache-2.0, Hugging Face'ten indirilir). Gerekli kısım yaklaşık 60 MB'dır:

```bash
.venv/bin/pip install huggingface_hub
.venv/bin/python -c "from huggingface_hub import snapshot_download; snapshot_download('KaanAydinli/Duyu-small', local_dir='$HOME/.local/share/sesyaz/models/Duyu-small', allow_patterns=['int8/*','duyu_small/*','*.json','*.npz','spm.model','pyproject.toml','LEGACY.md','LICENSE'])"
.venv/bin/pip install -e ~/.local/share/sesyaz/models/Duyu-small
```

Model kurulu değilse Sesyaz otomatik olarak OpenAI moduna geçer ve terminale bir uyarı yazar.

### Kısayol (Win+H)

`install-legacy.sh`, `sesyaz.desktop` dosyasını `~/.local/share/applications/` altına kurar; dosyada `Meta+H` kısayolu tanımlıdır.
Çalışmazsa elle tanımla:

> Sistem Ayarları → Kısayollar → Özel Kısayollar → Yeni → Komut/URL
> **Komut:** `/path/to/sesyaz/.venv/bin/python -m sesyaz` · **Tetikleyici:** <kbd>Meta</kbd>+<kbd>H</kbd>

## Manuel kurulum

**Herhangi bir shell:**
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m sesyaz
```

**Fish shell:**
```fish
python3 -m venv .venv
source .venv/bin/activate.fish
pip install -r requirements.txt
python3 -m sesyaz
```

## Kullanım

**Yerel mod**

| İşlem | Nasıl |
|-------|-------|
| Başlat / bitir | Kısayol (Win+H) veya **Bitir** butonu |
| Duraklat / devam et | **Duraklat** butonu |
| Metni al | **Kopyala** (düzenlemek istersen bitirdikten sonra metin kutusunda düzenleyebilirsin) |
| Ayarlar | **Ayarlar** butonu |

**OpenAI modu**

| İşlem | Nasıl |
|-------|-------|
| Kaydı başlat | KDE kısayoluyla başlat |
| Kaydı duraklat / devam et | ⏸ / ▶ butonu veya **Space** |
| Onayla ve transkribe et | ✔ butonuna tıkla |
| İptal et | ✕ butonuna tıkla veya **Esc** |
| Ayarları aç | ⚙ butonuna tıkla |

## Ayarlar

Ayarlar paneli dışında `~/.config/sesyaz/config.json` dosyasını da elle düzenleyebilirsin:

```json
{
  "provider": "duyu-local",
  "silence_seconds": 0.7,
  "voice_threshold": 0.004,
  "live_preview": true
}
```

| Anahtar | Varsayılan | Açıklama |
|---------|-----------|----------|
| `provider` | `duyu-local` | `duyu-local` (ücretsiz, yerel) veya `openai` |
| `local_model_dir` | `~/.local/share/sesyaz/models/Duyu-small` | Yerel model klasörü |
| `microphone` | *(sistem varsayılanı)* | Mikrofon adı |
| `silence_seconds` | `0.7` | Cümleyi bitirmek için gereken sessizlik süresi (0.4–2.0 sn) |
| `voice_threshold` | `0.004` | Ses algılama eşiği: `0.002` hassas, `0.008` gürültülü ortam |
| `live_preview` | `true` | Konuşurken metni göster |
| `model` | `gpt-4o-mini-transcribe` | OpenAI modu: `gpt-4o-transcribe` |
| `output_mode` | `clipboard` | OpenAI modu: `paste`, `clipboard+paste` |
| `language` | *(otomatik)* | OpenAI modu: `tr`, `en`, `de`, `fr` … |
| `stay_open` | `false` | OpenAI modu: `true` — transkripsiyon sonrası metin düzenlenebilir |

OpenAI moduna geçmek için `"provider": "openai"` yaz.

## API Anahtarını Sıfırla (OpenAI modu)

```bash
.venv/bin/python -c "from sesyaz.config.keyring_manager import KeyringManager; KeyringManager.delete_key()"
```

## Teşekkür

Yerel dikte, [KaanAydinli/Duyu-small](https://huggingface.co/KaanAydinli/Duyu-small) Türkçe/İngilizce konuşma tanıma modeli ile çalışır (Apache-2.0).

## Lisans

MIT
