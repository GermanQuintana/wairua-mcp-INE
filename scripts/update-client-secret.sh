#!/usr/bin/env bash
set -euo pipefail

if [[ $(id -u) != 0 ]]; then
  echo "Ejecuta este script como root en el VPS." >&2
  exit 1
fi

cd "$(dirname "$0")/.."
umask 077
read -r -s -p "Pega el Client Secret de Login Widget (no se mostrará): " client_secret
echo
[[ -n "$client_secret" ]] || { echo "No se cambió el secreto." >&2; exit 1; }
tmp_file=$(mktemp secrets/.telegram_client_secret.XXXXXX)
trap 'rm -f "$tmp_file"' EXIT
printf '%s' "$client_secret" > "$tmp_file"
unset client_secret
chown 10001:10001 "$tmp_file"
chmod 0400 "$tmp_file"
mv -f "$tmp_file" secrets/telegram_client_secret
echo "Client Secret actualizado solo en este VPS."
