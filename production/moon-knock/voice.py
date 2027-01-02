import onnx,json,numpy as np,soundfile as sf,os,sys
from onnx import helper,TensorProto
if not os.path.exists('k2.onnx'):
    m=onnx.load('kokoro-v1.0.onnx');m.graph.output.append(helper.make_tensor_value_info('/encoder/Clip_output_0',TensorProto.FLOAT,None));onnx.save(m,'k2.onnx')
import onnxruntime as ort
from kokoro_onnx import Kokoro
k=Kokoro('kokoro-v1.0.onnx','voices-v1.0.bin');s=ort.InferenceSession('k2.onnx',providers=['CPUExecutionProvider'])
# (text, speed, pause after)
L=[("Someone is knocking on my door.",.98,.45),
("I live alone. On the Moon.",.9,.45),
("Camera four showed an astronaut.",1.06,.12),
("My suit. My name on her chest.",.98,.3),
("But my suit was still hanging right behind me.",1.06,.35),
("She was scratching something into the door.",1.08,.2),
("And her oxygen was at one percent.",1.03,.3),
("So I suited up, and opened it.",1.08,.55),
("Nobody. Just footprints.",.95,.25),
("I put my boot in one. It fit perfectly.",1.06,.4),
("Then the door slammed shut behind me.",1.08,.15),
("Locked. From the inside.",.95,.35),
("I ran to the window. Someone was in there, staring at camera four.",1.1,.35),
("It was me.",.85,.8),
("I had to warn her. So I started scratching: don't come out.",1.08,.35),
("Then my light hit the rest of the door.",1.04,.35),
("The same warning. Hundreds of times.",1.0,.2),
("All in my handwriting.",.9,.55),
("Inside, she reached for the suit.",1.06,.2),
("I had one percent left. So I did the only thing I could.",1.08,.3),
("I knocked.",.85,.55)]
voice=sys.argv[1] if len(sys.argv)>1 else 'af_heart'
V=k.get_voice_style(voice);t=.12;out=[];words=[]
for i,(txt,sp,pa) in enumerate(L):
    ph=k.tokenizer.phonemize(txt,'en-us');tok=k.tokenizer.tokenize(ph)
    a,d=s.run(None,{'tokens':[[0,*tok,0]],'style':V[len(tok)],'speed':np.array([sp],np.float32)})
    a=np.ravel(a);d=np.ravel(d);e=np.cumsum(d)*len(a)/d.sum()/24000
    ok=[c for c in ph if c in k.tokenizer.vocab];assert len(ok)==len(tok)
    # trim leading/trailing silence
    nz=np.where(np.abs(a)>.012)[0];s0=max(0,nz[0]-240);s1=min(len(a),nz[-1]+1200);b=a[s0:s1].copy();b[-480:]*=np.linspace(1,0,480)
    W=txt.split();g=[];cur=None
    JOIN={'on the','from the','had to','of the','for the'}
    for j,c in enumerate(ok):
        if c==' ':cur=None;continue
        if cur is None:cur=[e[j],e[j+1]];g.append(cur)
        elif c not in '.,:!?':cur[1]=e[j+1]
    if len(g)!=len(W):  # espeak merges pairs like "on the": split them again
        h=[];n=0
        for w0,w1 in zip(W,W[1:]+['']):
            if n=='skip':n=0;continue
            x,y=g.pop(0)
            if (w0+' '+w1).lower() in JOIN:h+=[[x,(x+y)/2],[(x+y)/2,y]];n='skip'
            else:h.append([x,y])
        g=h;assert len(g)==len(W),(txt,ph)
    off=t-s0/24000
    for w,(x,y) in zip(W,g):words.append([w,round(max(t,off+x),3),round(off+y,3),i])
    out.append((t,b));print(f'{i:2d} {t:6.2f}-{t+len(b)/24000:6.2f} {txt}');t+=len(b)/24000+pa
x=np.zeros(int(t*24000)+10)
for t0,b in out:x[int(t0*24000):int(t0*24000)+len(b)]+=b
sf.write('vo.wav',x,24000);json.dump({'dur':t,'words':words,'lines':[[a,a+len(b)/24000] for a,b in out]},open('words.json','w'));print('TOTAL',t)
