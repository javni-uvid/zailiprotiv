#!/bin/sh
# Tesseract's more accurate models (tessdata_best, release 4.1.0) for reading scanned bills (zailiprotiv.citac): Serbian
# in both scripts, and English for the English words in a Cyrillic page. Into the folder given (made if missing), each
# checked by its fingerprint; prints the folder, for ZAILIPROTIV_TESSDATA. Without them the reader uses the models
# Tesseract came with, which are faster and read worse.
set -eu
dir=${1:?folder}
mkdir -p "$dir"
while read -r sum name; do
  [ -f "$dir/$name" ] || curl -fsSL --retry 3 -o "$dir/$name" "https://github.com/tesseract-ocr/tessdata_best/raw/4.1.0/$name"
  echo "$sum  $dir/$name" | sha256sum -c --quiet -
done <<SUMS
b090f9bb22366d9b4b0cb6baa2136c4f75e992ddba01ecb78240896e359e4072 srp.traineddata
9bc6caa2ad9daf1706bf4c21741992dd5a334e9ff64cfc1ecd32aa43dd7a150c srp_latn.traineddata
8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba eng.traineddata
SUMS
echo "$dir"
