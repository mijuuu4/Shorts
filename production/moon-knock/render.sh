#!/bin/bash
# Final render, two workers; safe to re-run (skips finished frames)
S=${WORK:-/tmp/claude-0/s/222260377340/scratchpad};export TEX=$S/tex THR=2;cd $(dirname $0)
for k in 0 1;do $S/bl/bin/python shots.py final $S/fr 720 5 $k 2 >$S/r$k.log 2>&1 & done;wait
