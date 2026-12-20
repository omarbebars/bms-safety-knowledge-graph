#!/usr/bin/env bash
# Download the cleaned NASA PCoE battery dataset (public Kaggle mirror) into data/raw/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/data/raw/nasa_kaggle"
mkdir -p "$DEST"
if [ ! -f "$DEST/cleaned_dataset/metadata.csv" ]; then
  curl -L -o "$DEST/d.zip" "https://www.kaggle.com/api/v1/datasets/download/patrickfleith/nasa-battery-dataset"
  unzip -q -o "$DEST/d.zip" 'cleaned_dataset/*' -d "$DEST"
fi
echo "data in $DEST/cleaned_dataset"
