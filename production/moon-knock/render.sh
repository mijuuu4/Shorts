#!/bin/bash
# Final render; safe to re-run (skips finished frames)
S=${WORK:-/tmp/claude-0/s/222260377340/scratchpad};export TEX=$S/tex THR=4;cd $(dirname $0)
find $S/fr -name '*.jpg' -size -15k -delete 2>/dev/null
$S/bl/bin/python shots.py final $S/fr 720 5 0 1 >$S/r.log 2>&1
echo "frames: $(ls $S/fr|wc -l)"
