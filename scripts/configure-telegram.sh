#!/usr/bin/env bash
set -euo pipefail

if [[ $(id -u) != 0 ]]; then
  echo "Ejecuta este script como root en el VPS." >&2
  exit 1
fi

cd "$(dirname "$0")/.."
umask 077
mkdir -p secrets

read -r -p "Client ID numérico: " client_id
[[ "$client_id" =~ ^[0-9]+$ ]] || { echo "Client ID inválido" >&2; exit 1; }
read -r -s -p "Client Secret (no se mostrará): " client_secret
echo
[[ -n "$client_secret" ]] || { echo "Falta Client Secret" >&2; exit 1; }
read -r -s -p "Token nuevo del bot (no se mostrará): " bot_token
echo
[[ "$bot_token" =~ ^[0-9]+:[A-Za-z0-9_-]+$ ]] || { echo "Token de bot inválido" >&2; exit 1; }

printf '%s' "$client_secret" > secrets/telegram_client_secret
printf '%s' "$bot_token" > secrets/telegram_bot_token
chown 10001:10001 secrets/telegram_client_secret secrets/telegram_bot_token
chmod 0400 secrets/telegram_client_secret secrets/telegram_bot_token
printf 'TELEGRAM_CLIENT_ID=%s\n' "$client_id" > .env
chmod 0600 .env
unset client_secret bot_token
echo "Datos guardados solo en este VPS. Añade el bot como administrador del grupo y ejecuta: python3 scripts/list_groups.py"
