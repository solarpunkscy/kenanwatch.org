#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FILE="$ROOT/.export/uploads/2024/06/kenan.mp4"
BUCKET="${R2_BUCKET:-kenanwatch-media}"
KEY="wp-content/uploads/2024/06/kenan.mp4"

if [[ ! -f "$FILE" ]]; then
  echo "Missing $FILE" >&2
  exit 1
fi

npx wrangler r2 bucket create "$BUCKET" --location=weur || true
npx wrangler r2 object put "$BUCKET/$KEY" --file "$FILE" --content-type video/mp4 --remote
ZONE_ID="${CLOUDFLARE_ZONE_ID:-de196ccc20677715b585d58155215adf}"
npx wrangler r2 bucket domain add "$BUCKET" \
  --domain media.kenanwatch.org \
  --zone-id "$ZONE_ID" \
  --force || true
echo "Uploaded $KEY to R2 bucket $BUCKET"
echo "Public URL: https://media.kenanwatch.org/$KEY"
