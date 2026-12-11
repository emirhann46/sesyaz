#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
tmp="$(mktemp -d)"
trap 'rm -f -- "$tmp/test.wav" "$tmp/tr.wav"; rmdir -- "$tmp"' EXIT
echo "Merhaba. Bugün İstanbul'da hava çok güzel. Toplantımız saat üçte başlayacak." |
  ./piper/piper -m tr_TR-dfki-medium.onnx -f "$tmp/test.wav"
ffmpeg -nostdin -loglevel error -i "$tmp/test.wav" -ar 16000 -ac 1 "$tmp/tr.wav"
./handy --transcribe-file "$tmp/tr.wav" --repeat 2 --json
