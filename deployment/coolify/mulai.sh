#!/bin/sh
# Jalankan Ollama, lalu daftarkan E4 dari /gguf bila belum ada di volume.
set -eu
. /kita/model.env

ollama serve &
server=$!
trap 'kill "$server"' TERM INT

until ollama list >/dev/null 2>&1; do
  kill -0 "$server" 2>/dev/null || { echo "GAGAL: Ollama berhenti saat dimulai"; exit 1; }
  sleep 1
done

if ollama show "$ALIAS" >/dev/null 2>&1; then
  echo "OK: $ALIAS sudah terdaftar"
elif [ ! -f "$GGUF" ]; then
  echo "BELUM SIAP: $GGUF tidak ada. Salin GGUF ke /opt/kita-npc/gguf di VPS, lalu restart."
elif ! echo "${GGUF_SHA256:-$SHA}  $GGUF" | sha256sum -c -; then
  echo "GAGAL: SHA-256 GGUF tidak cocok. Salin ulang, atau isi GGUF_SHA256 bila GGUF dibuat ulang."
else
  ollama create "$ALIAS" -f /kita/Modelfile && echo "OK: $ALIAS terdaftar"
fi

# Muat model ke memori supaya pengunjung pertama tidak menunggu.
if ollama show "$ALIAS" >/dev/null 2>&1; then
  ollama run "$ALIAS" "" </dev/null >/dev/null 2>&1 && echo "OK: $ALIAS siap" || echo "PERINGATAN: $ALIAS gagal dimuat"
fi

wait "$server"
