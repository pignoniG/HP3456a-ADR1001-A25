#!/bin/zsh
# run.sh deck.cir  -> runs Windows LTspice 26 (CrossOver bottle Tina) in batch
W=/Applications/CrossOver.app/Contents/SharedSupport/CrossOver/bin/wine
cd "$(dirname "$1")"; f="$(pwd)/$(basename "$1")"
"$W" --bottle Tina "C:/Program Files/ADI/LTspice/LTspice.exe" -b "Z:$f" >/dev/null 2>&1
tr -d '\r' < "${f%.cir}.log" | grep -v -i "empty pin\|^$"
