#!/usr/bin/env bash
# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:Copyright-Holder=Transcend Spectrum Inc.
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=genasis
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
report=${1:-"$repo/tmp/preflight-iso-branding"}
mkdir -p "$report"
report=$(realpath "$report")
python3 "$repo/scripts/check-webui-brand-locales.py" "$repo/sources/truenas_webui/src/assets/i18n"
python3 "$repo/scripts/scan-brand-provenance.py" "$repo/sources" --exclude-git --out "$report/sources.jsonl"
python3 "$repo/scripts/classify-brand-provenance.py" "$report/sources.jsonl" --rules "$repo/scripts/brand-provenance-rules.json" --out "$report/classified.jsonl"
sha256sum "$report"/*.jsonl > "$report/SHA256SUMS.txt"
