# word-synced animated captions (ASS). usage: subs.py WORKDIR
import json,sys,re
W=sys.argv[1];d=json.load(open(W+'/tts/words.json'));w=d['words']
Y='&H0021D4FF&';RD='&H003A3AFF&';CY='&H00FFD94A&';WH='&H00FFFFFF&'
KEY={'knocking':RD,'alone':Y,'moon':CY,'astronaut':Y,'name':Y,'suit':Y,'hanging':RD,'scratching':Y,'oxygen':CY,'one':RD,'percent':RD,'opened':Y,'nobody':RD,'footprints':Y,'boot':Y,'perfectly':RD,'slammed':RD,'locked':RD,'inside':RD,'someone':Y,'me':RD,'warn':Y,"don't":RD,'come':RD,'out':RD,'light':Y,'hundreds':RD,'warning':Y,'handwriting':RD,'reached':Y,'knocked':RD}
ts=lambda t:f'{int(t//3600)}:{int(t//60)%60:02d}:{t%60:05.2f}'
G=[]
for x in w:
    c=G[-1] if G else None
    if c is None or c[-1][3]!=x[3] or re.search(r'[.,:!?]$',c[-1][0]) or len(c)>=3 or sum(len(q[0]) for q in c)+len(x[0])>15:G.append([x])
    else:c.append(x)
out=["[Script Info]","ScriptType: v4.00+","PlayResX: 1080","PlayResY: 1920","WrapStyle: 2","ScaledBorderAndShadow: yes","","[V4+ Styles]","Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
"Style: C,Inter Display ExtraBold,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,0,0,0,0,100,100,-1,0,1,9,5,5,60,60,0,1","Style: W,Inter Display SemiBold,34,&H50FFFFFF,&H00FFFFFF,&H90000000,&H00000000,0,0,0,0,100,100,1,0,1,2,0,5,60,60,0,1","Style: H,JetBrains Mono ExtraBold,40,&H20FFFFFF,&H00FFFFFF,&H60000000,&H00000000,0,0,0,0,100,100,2,0,1,2,0,7,0,0,0,1","","[Events]","Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text"]
ev=lambda a,b,st,t:out.append(f"Dialogue: 0,{ts(a)},{ts(b)},{st},,0,0,0,,{t}")
ev(0,d['dur'],'W',r'{\pos(540,150)}PlotPals')
ev(4.21,6.04,'H',r'{\pos(80,230)}CAM 04  AIRLOCK EXT');ev(4.21,6.04,'H',r'{\pos(80,284)\fs32}PLOT-4 STATION  03:07:41')
for i in range(2):ev(4.21+i*.9,4.21+i*.9+.55,'H',r'{\pos(900,230)\1c&H2020FF&}REC')
for i,g in enumerate(G):
    end=min(g[-1][2]+.35,G[i+1][0][1] if i+1<len(G) else d['dur'])
    for j,x in enumerate(g):
        a=x[1] if j else g[0][1]-.03;b=g[j+1][1] if j+1<len(g) else end;p=[]
        for k,q in enumerate(g):
            key=re.sub(r"[^a-z']",'',q[0].lower());col=KEY.get(key,WH);t=q[0].upper().rstrip('.,:')
            if k==j:p.append(r'{\1c%s\fscx86\fscy86\t(0,90,\fscx112\fscy112)\t(90,170,\fscx106\fscy106)}%s{\r}'%(col if col!=WH else Y,t))
            else:p.append(r'{\1c%s%s}%s{\r}'%(col if k<j else WH,r'\1a&H60&' if k>j else '',t))
        ev(max(0,a),b,'C',r'{\an5\pos(540,1330)}'+' '.join(p))
open(W+'/subs.ass','w').write('\n'.join(out)+'\n');print(len(G),'captions')
f=lambda t:f'{int(t//3600):02d}:{int(t//60)%60:02d}:{int(t%60):02d},{int(round(t%1*1000))%1000:03d}'
open(W+'/captions.srt','w').write('\n'.join(f"{i+1}\n{f(g[0][1])}\n".replace('\n'+f(g[0][1])+'\n',f"\n{f(g[0][1])} --> {f(g[-1][2])}\n")+' '.join(q[0] for q in g)+'\n' for i,g in enumerate(G)))
