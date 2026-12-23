import sys,math,wave,subprocess,numpy as np,cairocffi as cairo,sherpa_onnx
d="voice/vits-piper-en_US-ljspeech-high/"  # Stimmmodell hier entpacken
tts=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=sherpa_onnx.OfflineTtsVitsModelConfig(model=d+"en_US-ljspeech-high.onnx",tokens=d+"tokens.txt",data_dir=d+"espeak-ng-data"),num_threads=2)))
T=[("Never press button zero.","Never press button zero."),("Tom pressed it anyway.","Tom pressed it anyway."),("The doors opened into his own bedroom.","The doors opened into his own bedroom."),("And he was still asleep in bed.","And he was still asleep in bed.")]
V=[np.array(tts.generate(s).samples) for s,_ in T]
D=[round((len(v)/22050+e)*30)/30 for v,e in zip(V,[.7,.7,.8,1.6])]
W,H=1080,1920
def R(c,x,y,w,h,col): c.set_source_rgb(*col);c.rectangle(x,y,w,h);c.fill()
def E(c,x,y,rx,ry,col):
    c.save();c.translate(x,y);c.scale(rx,ry);c.arc(0,0,1,0,7);c.restore();c.set_source_rgb(*col);c.fill()
def tom(c,x,y,scared):
    R(c,x-90,y+80,180,300,(.2,.55,.65));R(c,x-70,y+380,55,170,(.15,.15,.25));R(c,x+15,y+380,55,170,(.15,.15,.25))
    E(c,x,y,110,115,(.2,.1,.08));E(c,x,y+20,90,90,(.96,.77,.62))
    for s in(-1,1):E(c,x+s*32,y+15,12,17 if scared else 12,(.08,.05,.1))
    E(c,x,y+65,13 if scared else 22,18 if scared else 7,(.5,.2,.2))
def text(c,s,size,y,col):
    c.select_font_face("Poppins",0,1);c.set_font_size(size);L=[""]
    for w in s.split():
        n=(L[-1]+" "+w).strip()
        if c.text_extents(n)[2]>860 and L[-1]:L.append(w)
        else:L[-1]=n
    for i,l in enumerate(L):
        c.move_to(540-c.text_extents(l)[2]/2,y+i*size*1.35);c.set_source_rgb(*col);c.show_text(l)
def frame(i,p,t):
    s=cairo.ImageSurface(cairo.FORMAT_ARGB32,W,H);c=cairo.Context(s)
    R(c,0,0,W,H,(.07,.07,.12))
    c.save();z=1+.1*p;c.translate(540,1100);c.scale(z,z);c.translate(-540,-1100)
    R(c,90,560,900,1100,(.45,.47,.54));R(c,90,1540,900,120,(.22,.2,.24))
    R(c,420,590,240,110,(.02,.02,.03));text(c,"0" if i else "7",85,677,(1,.2,.15))
    if i<2:
        R(c,200,740,330,800,(.6,.62,.68));R(c,540,740,330,800,(.58,.6,.66))
        R(c,890,950,80,260,(.3,.3,.36))
        for k in range(3):E(c,930,990+k*75,26,26,(1,.25,.2) if k==2 and (i==1 or math.sin(t*7)>0) else (.85,.85,.9))
        tom(c,720+(60*min(1,p*3) if i==1 else 0),990,i==1)
    else:
        o=min(1,p*3) if i==2 else 1
        R(c,200,740,670,800,(.08,.09,.24));E(c,720,860,55,55,(1,.95,.75));E(c,745,845,50,50,(.08,.09,.24))
        R(c,230,1340,610,90,(.85,.85,.93));R(c,230,1430,610,70,(.35,.2,.18))
        E(c,330,1320,100,45,(.95,.95,1));E(c,340,1280,75,70,(.2,.1,.08));E(c,350,1295,58,55,(.96,.77,.62))
        for q in(325,375):R(c,q-14,1292,28,7,(.1,.05,.1))
        R(c,400,1300,440,110,(.5,.3,.65))
        if i==3 and p>.55: 
            for q in(325,375):E(c,q,1295,13,15,(1,.1,.1))
        R(c,200,740,335*(1-o),800,(.6,.62,.68));R(c,870-335*(1-o),740,335*(1-o),800,(.58,.6,.66))
    c.restore()
    text(c,T[i][1],72,300,(1,.93,.75));s.flush();return s
p=subprocess.Popen("ffmpeg -v error -y -f rawvideo -pix_fmt bgra -s 1080x1920 -r 30 -i - -c:v libx264 -preset veryfast -crf 21 -pix_fmt yuv420p demo/v.mp4".split(),stdin=subprocess.PIPE)
for i,dur in enumerate(D):
    n=round(dur*30)
    for k in range(n):p.stdin.write(bytes(frame(i,k/n,k/30).get_data()))
p.stdin.close();p.wait()
sr=44100;tot=sum(D);t=np.arange(int(sr*tot))/sr
a=sum(.02*np.sin(2*np.pi*f*t) for f in(98,116.5,146.8));at=0
for v,dur in zip(V,D):
    x=np.interp(np.arange(len(v)*2)/2,np.arange(len(v)),v);x=x/np.abs(x).max()*.85;j=int((at+.25)*sr);a[j:j+len(x)]+=x[:len(a)-j];at+=dur
with wave.open("demo/a.wav","wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(a,-1,1)*32000).astype(np.int16).tobytes())
subprocess.run(["ffmpeg","-v","error","-y","-i","demo/v.mp4","-i","demo/a.wav","-c:v","copy","-c:a","aac","-shortest","demo/Button Zero.mp4"],check=True)
at=0
for i,dur in enumerate(D):
    frame(i,.8,1).write_to_png(f"demo/s{i}.png");at+=dur
subprocess.run("cd demo && ffmpeg -v error -y -i s0.png -i s1.png -i s2.png -i s3.png -filter_complex '[0]scale=360:-1[a];[1]scale=360:-1[b];[2]scale=360:-1[c];[3]scale=360:-1[d];[a][b][c][d]hstack=4' sheet.png",shell=True,check=True)
print(tot)
