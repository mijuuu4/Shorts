#!/bin/bash
# preview.sh OUT "frames" WIDTH SPP  -> contact sheet, split over 2 processes
S=/tmp/claude-0/s/222260377340/scratchpad;export TEX=$S/tex THR=2;cd $(dirname $0);o=$S/$1;rm -rf "$o";mkdir -p $o
a=$(echo $2|tr , '\n'|awk 'NR%2'|paste -sd,);b=$(echo $2|tr , '\n'|awk 'NR%2==0'|paste -sd,)
for x in $a $b;do $S/bl/bin/python shots.py frames $o $x $3 $4 2>&1|grep -E "^FR|Error|error|line" & done;wait
ffmpeg -v error -y -pattern_type glob -i "$o/*.jpg" -vf "tile=${5:-7}x${6:-4}:padding=4" -frames:v 1 $o/sheet.png
