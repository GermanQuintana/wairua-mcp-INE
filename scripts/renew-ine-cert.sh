#!/usr/bin/env bash
set -euo pipefail

case "${RENEWED_LINEAGE:-}" in
  */wairua-ine) ;;
  *) exit 0 ;;
esac

cert_dir=/root/kit-agente/components/edc/edc-hybrid/proxy-nginx/certs
install -m 0644 "$RENEWED_LINEAGE/fullchain.pem" "$cert_dir/ine.cvamarosa.cloud.crt"
install -m 0600 "$RENEWED_LINEAGE/privkey.pem" "$cert_dir/ine.cvamarosa.cloud.key"
docker exec proxy-nginx-hybrid nginx -t
docker exec proxy-nginx-hybrid nginx -s reload
