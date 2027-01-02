# Draws the hand-scratched door textures (own vector handwriting).
import random,math,json,sys
from PIL import Image,ImageDraw,ImageFilter
out=sys.argv[1];W,H=1300,2300;PX=1000
G={'D':[[(0,0),(0,1)],[(0,1),(.7,.75),(.75,.3),(0,0)]],'O':[[(.4,1),(.02,.7),(.05,.2),(.4,0),(.75,.25),(.72,.75),(.38,1)]],
'N':[[(0,0),(0,1)],[(0,1),(.65,0)],[(.65,0),(.68,1)]],"'":[[(.1,1.05),(.05,.75)]],'T':[[(0,1),(.75,1)],[(.37,1),(.35,0)]],
'C':[[(.7,.85),(.35,1),(.03,.6),(.1,.15),(.4,0),(.72,.15)]],'M':[[(0,0),(.05,1)],[(.05,1),(.4,.35)],[(.4,.35),(.75,1)],[(.75,1),(.8,0)]],
'E':[[(0,1),(0,0)],[(0,1),(.6,1)],[(0,.52),(.5,.52)],[(0,0),(.62,0)]],'U':[[(0,1),(.03,.2),(.35,0),(.65,.2),(.68,1)]]}
def strokes(txt,x,z,h,rng,j=.05,rot=0):
    r=[];cx=0
    for c in txt:
        if c==' ':cx+=.5;continue
        for s in G[c]:
            q=[]
            for(a,b)in s:
                a=(cx+a*.85+rng.uniform(-j,j))*h;b=(b+rng.uniform(-j,j))*h
                q.append((x+a*math.cos(rot)-b*math.sin(rot),z+a*math.sin(rot)+b*math.cos(rot)))
            r.append(q)
        cx+=.35 if c=="'" else 1.0
    return r,cx*h
px=lambda p:((p[0]+.65)*PX,(2.3-p[1])*PX)
rng=random.Random(7)
# the new message, with drawing order encoded in grey
A,_=strokes("DON'T",-.30,1.06,.145,rng);B,_=strokes("COME OUT",-.42,.86,.125,rng)
new=A+B;L=[sum(math.dist(a,b) for a,b in zip(s,s[1:])) for s in new];tot=sum(L)
order=Image.new('L',(W,H),255);al=Image.new('L',(W,H),0);do,da=ImageDraw.Draw(order),ImageDraw.Draw(al);path=[];acc=0
for s in new:
    for a,b in zip(s,s[1:]):
        d=math.dist(a,b);n=max(2,int(d/.004))
        for i in range(n):
            f=i/n;p=(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f);v=(acc+d*f)/tot;X,Y=px(p);r=5+rng.uniform(-1,1.5)
            do.ellipse([X-11,Y-11,X+11,Y+11],fill=int(v*250));da.ellipse([X-r,Y-r,X+r,Y+r],fill=255);path.append((v,*p))
        acc+=d
order.save(out+'/order.png');al.save(out+'/new.png');json.dump(path,open(out+'/path.json','w'))
# hundreds of earlier warnings, leaving a gap around the new one
full=Image.new('L',(W,H),0);d=ImageDraw.Draw(full);cnt=0
occ=set()
def put(h,x,z):
    rot=rng.uniform(-.13,.13);two=rng.random()<.35
    T=[("DON'T",0),("COME OUT",-1.25)] if two else [("DON'T COME OUT",0)]
    allp=[]
    for t,o in T:
        s,_=strokes(t,x,z+o*h,h,rng,.07,rot);allp+=s
    for s in allp:
        for p in s:
            if -.47<p[0]<.47 and .80<p[1]<1.26 or math.hypot(p[0],p[1]-1.64)<.31:return 0
    smp=[(int(px(p)[0])//9,int(px(p)[1])//9) for s in allp for p in s];hit=sum(q in occ for q in smp)/len(smp)
    if hit>.30:return 0
    for X,Y in smp:
        for a in(-1,0,1):
            for b in(-1,0,1):occ.add((X+a,Y+b))
    v=rng.randint(130,255)
    for s in allp:d.line([px(p) for p in s],fill=v,width=rng.choice([2,3,4,5]) if h>.04 else 2,joint='curve')
    return 1
for n,lo,hi in((40,.06,.085),(260,.034,.045),(12000,.012,.024)):
    for _ in range(n):cnt+=put(rng.uniform(lo,hi),rng.uniform(-.72,.4),rng.uniform(.03,2.25))
full.save(out+'/full.png');print('warnings on door:',cnt)
