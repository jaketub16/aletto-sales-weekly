#!/bin/bash
# usage: ./shoot.sh <date> [url]   -> /workspace/aletto-sales-weekly-notes/shots/<date>/slide_NN.png (1440x900 desktop) + mobile_02.png
d="$1"; u="${2:-file:///workspace/aletto-sales-weekly/$d/index.html}"; out=/workspace/aletto-sales-weekly-notes/shots/$d; mkdir -p "$out"
n=$(grep -o '<section class="slide' /workspace/aletto-sales-weekly/$d/index.html | wc -l)
for i in $(seq 1 $n); do timeout 60 google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1440,900 --virtual-time-budget=5000 --screenshot="$out/slide_$(printf %02d $i).png" "$u?static#$i" >/dev/null 2>&1; done
timeout 60 google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=390,844 --virtual-time-budget=5000 --screenshot="$out/mobile_02.png" "$u?static#2" >/dev/null 2>&1
ls "$out"
