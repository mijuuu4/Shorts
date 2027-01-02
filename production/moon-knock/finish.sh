#!/bin/bash
# finish.sh OUT.mp4 : grade + bloom + captions + audio
S=${WORK:-/tmp/claude-0/s/222260377340/scratchpad};C="between(t,4.20,6.03)"
L=$(ffmpeg -hide_banner -i $S/mix.wav -af loudnorm=I=-14:TP=-1.2:LRA=9:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
g(){ echo "$L"|python3 -c "import json,sys;print(json.load(sys.stdin)['$1'])";}
ffmpeg -hide_banner -v error -stats -y -framerate 24 -i $S/fr/%05d.jpg -i $S/mix.wav -filter_complex "
[0:v]scale=1080:1920:flags=lanczos,format=gbrp,split[a][b];
[b]scale=270:480,lutrgb=r='max(val-165,0)*2.2':g='max(val-165,0)*2.2':b='max(val-165,0)*2.2',gblur=sigma=9,scale=1080:1920:flags=bicubic[bl];
[a][bl]blend=all_mode=screen:all_opacity=0.55,unsharp=5:5:0.45,eq=contrast=1.05:saturation=1.10,vignette=angle=PI/5.5,
hue=s=0.25:enable='$C',colorbalance=gm=0.10:gh=0.05:enable='$C',drawgrid=w=0:h=6:t=2:c=black@0.22:enable='$C',
noise=alls=3:allf=t,noise=alls=14:allf=t:enable='$C',ass=$S/subs.ass,format=yuv420p[v]" -map "[v]" -map 1:a \
-af "loudnorm=I=-14:TP=-1.2:LRA=9:linear=true:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh),aresample=192000,alimiter=limit=0.80:level=false:attack=2:release=60,aresample=48000" \
-c:v libx264 -preset medium -crf 19 -maxrate 14M -bufsize 20M -profile:v high -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 192k -movflags +faststart -shortest "$1"
