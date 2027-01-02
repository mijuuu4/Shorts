# Every shot = function(u 0..1, t seconds since cut, g global time). Usage: see bottom.
import os,sys,time
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'scene.py')).read())
PATH=json.load(open(TEX+'/path.json'));DUR=47.1667;FPS=24
sm=lambda a,b,x:(lambda q:q*q*(3-2*q))(min(1,max(0,(x-a)/(b-a))))
mix=lambda a,b,f:V(a)*(1-f)+V(b)*f
KN=[0,.36,.72,45.96,46.38,46.78,47.1667]
def knock(g,off=0):   # 0 = fist back, 1 = contact
    return max([0]+[math.exp(-((g-k)/.035)**2) if g<k else math.exp(-((g-k)/.10)**2) for k in KN]) 
def tip(p):
    i=min(len(PATH)-1,max(0,int(p*len(PATH))));return V((PATH[i][1],.055,PATH[i][2]))
def pen(p,jit=0):  # wrist position so the tool tip lands on the door
    q=tip(p);return q+V((-.03,-.235,.02+jit))
def pen_pose(p,jit,**k):   # solve the wrist so the scriber tip really touches the door
    q=tip(p)+V((0,0,jit));w=pen(p)
    for _ in range(6):
        A.pose(rh=w,**k);t_=A.j['ha1'].matrix_world@V((0,-.03,-.02))+(A.j['ha1'].matrix_world.to_3x3()@(R('X',.2).to_3x3()@V((0,0,-.2))));w=w+(q-t_)
def base():
    for r in(A,VG):show(r.root,False)
    for o in HSall:hide(o,False)
    for s_ in(ext,room,door,rocks):show(s_,True)
    for o in(terrain,fine,earth):hide(o,False)
    door.location=(0,.1,0);lock(False);AF.outputs[0].default_value=.20;PN.outputs[0].default_value=0;particles()
    for o in LT.values():o.data.energy=0
    LT['sun'].data.color=(1,.96,.9);aim(LT['fill'],(0,0,0),(.3,.5,-.8),.10);aim(LT['lamp'],(0,-.17,2.53),(0,-.45,0),35);hide(lampface,False);hide(lampbox,False)
    LT['bcn'].location=(1.0,-.35,2.9);aim(LT['ceil'],(.7,2.1,2.84),(.7,2.1,0),45);aim(LT['mon'],(2.7,3.7,1.4),(2.6,2.5,1.35),14);LT['alarm'].location=(.2,2.6,2.6)
    earth.location=(-120,800,420);earth.scale=(105,)*3;A.vis.data.materials[0]=M['gold'];S.view_settings.exposure=0;show(HS.tool,False)
def lock(red):
    [hide(o,not red) for o in(LKR,TL)];[hide(o,red) for o in(LKG,TO)]
def sun(d,e):aim(LT['sun'],(0,0,0),d,e)
def pulse(g,r=1.0):return .5+.5*math.sin(g*2*pi*r-1)
def beacon(g,e=40):LT['bcn'].data.energy=e*pulse(g,1.1)**2
def on(r,o2=0):
    show(r.root,True)
    if r.suit:hide(r.o2,not o2)
def run(ph,amp=.3,lift=.16):   # returns lf, rf, bob
    f=lambda p:(-amp*math.sin(p),max(0,math.cos(p))*lift,-.5*math.sin(p)*(1 if math.cos(p)>0 else .3))
    a=f(ph);b=f(ph+pi);return (-.13,a[0],a[1],a[2]),(.13,b[0],b[1],b[2]),.05*abs(math.sin(ph))
def blink(t,*ts):return 1-max([0]+[math.exp(-((t-k)/.05)**2) for k in ts])
def fear_face(h,t,wide=.95,look=(0,0),mouth=.25):h.face(wide*blink(t,.9,2.6),look,1,mouth)
def facelight(e=1.5):
    M_=A.M['H'];LT['face'].location=M_@V((0,-.19,-.10));LT['face'].data.energy=e
# ------------------------------------------------------------------ shots
def door_inside(u,t,g,push):
    show(terrain,True);hide(earth,True);on(A);k=knock(g)
    A.pose((.03,-.66,0),pi,.10+.03*k,head=(.05+.05*k,.06*math.sin(g*2),.05),rh=(-.10,-.20+.155*k,1.60),fr=1,elb=(.6,.5,-.9))
    sun((.5,.8,-.35),1.2);LT['lamp'].data.energy=60;LT['bcn'].data.energy=25;LT['ceil'].data.energy=7;LT['alarm'].data.energy=110*pulse(g,1.27)**1.5+14;LT['alarm'].location=(-1.0,1.5,2.5);aim(LT['rim'],(-.5,-1.6,2.4),(0,-.6,1.6),40,(.6,.8,1))
    aim(LT['key'],(1.1,1.3,2.4),(0,.1,1.3),30,(.4,.65,1));setcam(mix((.10,1.55,1.50),(0,.86,1.62),push),(0,-.3,1.63),30,.02*math.sin(g),1+5*k,g)
def s1(u,t,g):door_inside(u,t,g,sm(-.3,2.6,t+.0)*.9+.1)
def s1pre(u,t,g):g2=g-DUR;door_inside(u,t,g2+0 if 0 else g,sm(-.3,2.6,g2)*.9+.1)
def s2(u,t,g):
    on(A);A.pose((0,-.62,0),pi,.1,rh=(-.1,-.18+.1*pulse(g,2),1.6),fr=1);show(room,True);sun((-.75,-.38,-.27),3.4);LT['fill'].data.energy=.22;beacon(g,120);LT['lamp'].data.energy=160
    setcam(mix((1.6,-8.5,1.1),(4.2,-19,4.6),sm(-.4,2.5,t)),mix((.3,0,2.3),(.2,0,5.0),sm(0,2.1,t)),30,.03-.05*u,.5,g)
def s3(u,t,g):
    on(A);A.pose((0,-.60,0),pi,.1+.04*math.sin(t*6),rh=(-.1,-.2+.13*pulse(g,2.2)**3,1.6),fr=1,head=(0,.5*sm(.9,1.4,t),0),twist=.2*sm(.9,1.4,t));beacon(g,15);sun((.6,.6,-.5),1.0);LT['lamp'].data.energy=55
    setcam((-1.75,-2.9,3.05),(.05,-.5,1.15),29+5*sm(.5,.8,t),-.05,0,g)
def s4(u,t,g):
    on(A);A.pose((0,-1.0,0),pi,.02,head=(.12-.10*u,-.12*u,0),lh=(.33,-.95,.95),rh=(-.33,-.95,.95));sun((.9,-.1,-.35),2.6);LT['lamp'].data.energy=25;beacon(g,14);aim(LT['rim'],(.9,-2.2,2.2),(0,-1,1.5),60,(.5,.7,1));aim(LT['key'],(-.7,.0,2.0),(0,-.9,1.4),9,(1,.8,.6))
    f=sm(.9,1.9,t);setcam(mix((.22,-.18,1.34),(.05,-.12,1.66),f),mix((.02,-.8,1.385),(0,-.9,1.74),f),30,.04*(1-f),1,g,4,(0,-.8,1.5))
def s5(u,t,g):
    show(terrain,True);on(VG);f=sm(.95,1.45,t);VG.pose((2.62,2.62,0),pi+.35*f,.12-.08*f,twist=.35*f,head=(-.02,.75*f,0),lh=(2.82,3.25,.92),rh=(2.40,3.2-.2*f,.92))
    VG.head.face(.85+.15*f,(.25*f,0) if t>.9 else (-.1,.12),.5+.5*f,.35*f);LT['ceil'].data.energy=16;LT['mon'].data.energy=9+1*math.sin(g*23);LT['alarm'].data.energy=10*pulse(g,1.27);aim(LT['rim'],(2.3,1.2,2.7),(1.1,.4,1.3),45,(1,.75,.5))
    setcam(mix((2.72,3.66,1.47),(2.45,3.64,1.50),sm(0,2.5,t)),mix((2.32,2.3,1.40),(2.16,2.0,1.38),sm(.6,2,t)),22,.0,1,g,3.2,mix((2.75,2.6,1.5),(1.1,.5,1.3),sm(1.3,1.8,t)))
def s6(u,t,g):
    on(A);p=.02+.16*u;AF.outputs[0].default_value=.12;PN.outputs[0].default_value=p;pen_pose(p,.004*math.sin(t*50),pos=(.12,-.70,0),yaw=pi,lean=.16,head=(.25,.1,0),fr=1,tool=1,elb=(.9,.3,-.6));q=tip(p)
    LT['lamp'].data.energy=14;aim(LT['key'],(.9,-.25,1.7),q,10,(1,.75,.5));aim(LT['rim'],(-.9,-.5,.7),q,12,(.4,.6,1));sun((.5,.8,-.3),.6);beacon(g,10)
    particles('stream',t,q,70,sp=.9,size=.0035,m='spark',life=.45,d=(.1,-.9,.2),cone=.7);setcam(mix((.42,-.40,1.33),(.30,-.33,1.27),u),q,35,.18,1.5,g,3,q)
def s7(u,t,g):
    on(A);A.pose((0,-.85,0),pi,.05+.015*math.sin(t*5),lh=(.18,-.33,1.10),rh=(-.34,-.8,.95));b=(t*2.4)%1<.62;hide(A.o2,not b);q=A.M['C']@V((-.03,-.28,.02))
    sun((.8,-.3,-.35),1.2);LT['lamp'].data.energy=10;aim(LT['key'],q+V((.1,.16,.1)),q,.5 if b else .08,(1,.05,.03));LT['alarm'].location=q+V((.0,.2,.0));LT['alarm'].data.energy=.9 if b else .1;aim(LT['rim'],(-.9,-.4,1.9),q,10,(.4,.65,1))
    setcam(q+mix((.18,.42,.07),(.05,.27,.02),sm(0,2.2,t)),q,32,.10*(1-u),1.5,g,4,q)
def s8(u,t,g):
    on(A);f=sm(.55,1.25,t);door.location.x=-1.36*f;lf,rf,bob=run(max(0,t-1.0)*5,.2,.1);y=.95-.62*sm(1.0,2.2,t);A.pose((0,y,0),0,.05,lf=lf,rf=rf,head=(.05,.1*math.sin(t),0))
    LT['ceil'].data.energy=150;aim(LT['rim'],(0,2.6,2.3),(0,0,1.0),260,(.75,.88,1));LT['lamp'].data.energy=22;sun((.5,.8,-.3),.35);beacon(g,35);aim(LT['key'],(.9,-2.2,.5),(0,.5,1.5),14,(.5,.7,1))
    setcam(mix((.7,-4.2,.55),(.25,-2.75,.85),sm(0,2.3,t)),(0,.3,1.30),27,-.03,1,g)
def s9(u,t,g):
    on(A);lf,rf,bob=run(t*4,.22,.1);y=-1.75-.55*t;A.pose((.0,y,0),0,.04,lf=lf,rf=rf,head=(.06,.5*math.sin(t*2.2),0));sun((.80,.5,-.20),4.2);LT['lamp'].data.energy=60;earth.location=(-95,-800,175);earth.scale=(70,)*3;hide(lampbox,True)
    setcam(mix((.45,-.22,2.0),(.7,-.5,2.3),sm(0,2.1,t)),mix((.05,-6,.8),(.1,-6,.55),u),27,.02,1,g)
def s10(u,t,g):
    on(A);c=trail(6*STEP);h=FP[2];f=sm(.55,1.5,t);z=.25*(1-f)**1.1-.030*f;A.pose((c.x,c.y,0),h,.12,rf=(.125,.06*(1-f),z,-.15*(1-f)),lf=(-.15,.40,0,.25),crouch=.06,head=(.5,0,0))
    sun((-.75,.30,-.33),4.4);LT['fill'].data.energy=.25;LT['lamp'].data.energy=0;particles('burst',t-1.42,(FP[0],FP[1],.0),140,sp=.55,size=.0075,life=2.5)
    setcam(mix((FP[0]+.86,FP[1]-.62,.66),(FP[0]+.74,FP[1]-.58,.20),sm(0,1.7,t)),(FP[0],FP[1]-.0,.06+.06*f),29,-.06,1+7*math.exp(-abs(t-1.5)*9)*(t>1.45),g,5.6,(FP[0],FP[1]-.1,.04))
SL=.72
def s11(u,t,g):
    on(A);f=sm(SL-.20,SL,t);door.location.x=-1.36*(1-f);r=sm(SL+.12,SL+.62,t);A.pose((.05,-2.1,0),pi*r,.03+.08*r*(1-r)*4,crouch=.07*r,head=(.05,.5*r*(1-r)*4,0),lh=None,rh=None,twist=.5*r*(1-r)*4)
    LT['ceil'].data.energy=120;aim(LT['rim'],(0,2.4,2.2),(0,-1,.9),240*(1-f)+.01,(.75,.88,1));sun((.75,.55,-.33),2.6);beacon(g,30);LT['lamp'].data.energy=45*(1-.7*(SL<t<SL+.1))
    sh=math.exp(-max(0,t-SL)*6)*(t>SL);particles('burst',t-SL,(0,-.1,.02),90,sp=.8,size=.008,life=2.5);setcam(mix((.85,-4.5,.9),(.55,-4.05,1.1),u),(.0,-.4,1.33),26,.05*sh*math.sin(t*50),1+11*sh,g)
def s12(u,t,g):
    on(A);red=t>.28;lock(red);k=.5+.5*math.sin(t*9);A.pose((1.0,-.78,0),pi,.12,rh=(1.06,-.27+.04*k,1.20),elb=(-.4,.5,-.9),head=(.1,0,0));LT['lamp'].data.energy=8;sun((.5,.8,-.3),.5)
    LT['alarm'].location=(1.1,-.22,1.42);LT['alarm'].data.color=(1,.03,.02) if red else (.05,1,.2);LT['alarm'].data.energy=(1.8 if red else 1.0)*(1 if not red or (t*3)%1<.7 else .3);aim(LT['rim'],(.3,-.6,2.0),(1.1,0,1.3),8,(.5,.7,1))
    setcam(mix((1.34,-.62,1.44),(1.20,-.38,1.40),sm(0,1.6,t)),(1.10,0,1.335),34,.05,1.5+6*(.28<t<.42),g,5,(1.1,-.05,1.35))
def s13a(u,t,g):
    on(A);x=-.3+1.9*t;lf,rf,bob=run(t*8.5,.42,.26);lw=lambda q:None;A.pose((x,-1.35,.06+.14*abs(math.sin(t*8.5))),pi/2,.28,lf=lf,rf=rf,lh=(x+.35*math.sin(t*8.5),-1.0,1.15),rh=(x-.35*math.sin(t*8.5),-1.7,1.15),fl=1,fr=1)
    sun((-.35,.8,-.42),3.0);LT['ceil'].data.energy=110;beacon(g,40);aim(LT['rim'],(2.5,1.5,1.9),(2.0,-1.2,1),120,(.6,.85,1));particles('stream',t,(x-.3,-1.35,.02),60,sp=.9,size=.008,life=.9,d=(-.5,0,.2),cone=.7)
    setcam((x+1.2,-4.5,.85),(x+.45,-.9,1.2),27,.03*math.sin(t*8.5),3,g)
def glasslook(g):
    LT['ceil'].data.energy=75;LT['mon'].data.energy=26;LT['lamp'].data.energy=25
def s13b(u,t,g):
    on(A);on(VG);glasslook(g);A.pose((1.98,-.72,0),pi,.08,lh=(2.28,-.16,1.42),rh=(1.70,-.16,1.36),head=(.03,-.12,0));VG.pose((2.72,2.8,0),pi,.10,head=(.05,0,0),lh=(2.95,3.35,.9),rh=(2.5,3.35,.9));sun((.5,.75,-.4),1.1);beacon(g,20)
    aim(LT['rim'],(3.1,1.9,2.6),(2.7,2.8,1.4),40,(.7,.9,1));setcam(mix((2.95,-2.5,1.78),(2.72,-.75,1.66),sm(-.2,2.4,t)),mix((2.45,0,1.5),(2.70,2.8,1.45),sm(0,1.8,t)),30,.0,1,g)
def s14a(u,t,g):
    on(VG);f=sm(-.05,.42,t);LT['ceil'].data.energy=30;LT['mon'].data.energy=30;VG.pose((2.72,2.8,0),pi-1.4*f,.05,twist=-.6*f,head=(0,-1.05*f,0));VG.head.face(.95*blink(t,.12),(-.1*f,0),.9,.25*f)
    aim(LT['key'],(1.7,1.7,1.9),(2.65,2.75,1.55),22,(1,.72,.5));aim(LT['rim'],(3.5,3.4,2.0),(2.7,2.8,1.5),30,(.3,.75,1));setcam(mix((2.36,1.55,1.60),(2.44,1.85,1.60),sm(0,.9,t)),(2.68,2.75,1.56),38,0,1,g,3,(2.68,2.66,1.56))
def s14b(u,t,g):
    on(A,1);A.vis.data.materials[0]=M['clear'];A.pose((2.4,-.75,0),pi,.06,lh=(2.68,-.17,1.30),rh=(2.12,-.17,1.30),head=(.02,.03,0));fear_face(A.head,t-.5,1,(0,0),.45);facelight(1.7);earth.location=(100,-800,330);earth.scale=(80,)*3
    LT['ceil'].data.energy=14;sun((.7,.25,-.4),2.2);aim(LT['key'],(2.0,.25,1.9),(2.4,-.7,1.72),9,(.6,.85,1));setcam(mix((2.42,.20,1.74),(2.40,-.02,1.74),sm(0,.9,t)),(2.40,-.75,1.74),30,0,1,g)
def scratchlight(q,e=70):aim(LT['spot'],A.M['H']@V((.26,-.14,.12)),q,e)
def s15(u,t,g):
    on(A,1);p=sm(-.5,3.5,t)*1.02 if 0 else min(1.02,.02+t/3.05);AF.outputs[0].default_value=.03;PN.outputs[0].default_value=p;q=tip(p);pen_pose(min(p,.999),.004*math.sin(t*45),pos=(.23,-.70,0),yaw=pi,lean=.14,head=(.30,.2,0),lh=(.50,-.12,1.45),fr=1,tool=1,elb=(.9,.2,-.7))
    LT['lamp'].data.energy=10;scratchlight((0,.06,1.05),34);aim(LT['rim'],(-.9,-.9,1.0),(0,0,1.1),9,(.4,.65,1));beacon(g,12);sun((.6,.7,-.3),.35)
    if p<1:particles('stream',t,q,70,sp=.9,size=.0035,m='spark',life=.45,d=(.1,-.9,.2),cone=.7)
    f=sm(.3,2.9,t);setcam(mix((-.55,-.75,1.32),(-.32,-1.20,1.16),f),mix(q,(0,.06,1.06),sm(.2,1.6,t)),30,-.10*(1-f),1.5,g)
def s16(u,t,g):
    on(A,1);PN.outputs[0].default_value=2;AF.outputs[0].default_value=1;A.pose((.55,-1.25,0),pi,.05,head=(.1-.25*u,.15,0));LT['lamp'].data.energy=.8;LT['fill'].data.energy=.03
    a=mix((0,.06,1.05),(-.28,.06,.62),sm(.1,.7,t));a=mix(a,(.33,.06,1.95),sm(.8,1.9,t));scratchlight(a,75);LT['spot'].data.spot_size=.30;setcam(mix((-.30,-1.20,1.16),(-.22,-1.30,1.35),sm(0,2,t)),mix((0,.06,1.06),(.05,.06,1.35),sm(.3,1.9,t)),27,.0,1.5,g)
def s17(u,t,g):
    on(A,1);PN.outputs[0].default_value=2;AF.outputs[0].default_value=1;fl=1 if t>.55 or (.12<t<.2) or (.33<t<.4) else .06;LT['lamp'].data.energy=130*fl;hide(lampface,fl<1)
    aim(LT['key'],(-.9,-1.6,2.3),(0,0,1.0),42*fl,(1,.86,.68));A.pose((.64,-1.2-.05*sm(.3,2.0,t),0),pi,-.03,head=(-.12,.1,0),lh=(.95,-1.1,1.05));beacon(g,20);sun((.6,.7,-.3),.5);S.view_settings.exposure=.1
    setcam(mix((-.30,-1.9,1.15),(-.62,-4.3,1.05),sm(.2,2.5,t)),mix((-.02,0,1.2),(.06,0,1.22),u),29,.02,1,g)
def s18(u,t,g):
    on(A,1);PN.outputs[0].default_value=2;AF.outputs[0].default_value=1;x=mix((-.42,0,.52),(.25,0,.72),u);A.pose((x.x+.25,-.75,0),pi,.3,crouch=.35,rh=(x.x+.02,-.17,x.z-.07),elb=(.8,.3,-.7),lh=(x.x+.6,-.5,.7),head=(.4,0,0))
    LT['lamp'].data.energy=6;aim(LT['key'],(x.x+.75,-.16,x.z+.5),(x.x,.06,x.z),9,(1,.8,.6));aim(LT['rim'],(x.x-.7,-.4,x.z-.1),(x.x,.06,x.z),7,(.35,.6,1));setcam((x.x-.28,-.55,x.z+.16),(x.x+.0,.06,x.z+.03),31,.12-.1*u,1,g,4,(x.x,.06,x.z))
def s19(u,t,g):
    on(A,1);on(VG);f=sm(.1,1.5,t);k=pulse(g,2.6)**3;A.pose((2.42,-.62,0),pi,.12,lh=(2.66,-.20+.12*k,1.62),rh=(2.18,-.20+.12*(1-k),1.62),fl=1,fr=1,head=(.05,.1*math.sin(t*9),0));A.vis.data.materials[0]=M['clear'];fear_face(A.head,t,1,(.1,0),1);facelight(1.6)
    VG.pose(mix((2.25,1.55,0),(1.95,1.30,0),f),-1.15,.06+.10*f,head=(0,-.1,0),rh=None,lh=mix((1.95,1.0,1.0),(1.24,1.02,1.40),f),elb=(-.3,.5,-.8));VG.head.face(.8,(-.1,0),.6,.0);LT['ceil'].data.energy=42;LT['alarm'].data.energy=30*pulse(g,1.27)
    aim(LT['key'],(.2,2.2,2.2),(1.2,.6,1.3),30,(1,.75,.5));sun((.5,.7,-.4),1.5);aim(LT['rim'],(2.4,-.05,2.5),(2.4,-.6,1.6),22,(.6,.8,1));setcam(mix((2.95,3.35,1.62),(2.80,2.85,1.58),u),(1.66,.3,1.40),26,.03,1.5,g)
def s20a(u,t,g):
    on(A);A.vis.data.materials[0]=M['clear'];A.pose((0,-1.0,0),pi,.04+.02*math.sin(t*6),head=(.10-.1*u,0,.04));b=(t*3.2)%1<.6;hide(A.o2,not b);fear_face(A.head,t-.3,.9,(0,.0),.35+.2*math.sin(t*6));facelight(1.3);LT['alarm'].location=(0,-.45,1.32);LT['alarm'].data.energy=1.6 if b else .15
    sun((.8,-.2,-.35),1.8);LT['lamp'].data.energy=14;aim(LT['rim'],(-.8,-1.9,2.1),(0,-1,1.6),50,(.5,.7,1));f=sm(.35,1.0,t);setcam(mix((.12,-.26,1.28),(.06,-.16,1.66),f),mix((.03,-.72,1.24),(0,-.9,1.74),f),29,.05*(1-f),1.5,g)
def s20b(u,t,g):
    on(A,1);PN.outputs[0].default_value=2;AF.outputs[0].default_value=1;f=sm(.2,1.8,t);A.pose((.1,-.9+.2*sm(0,1,t),0),pi,.02+.08*f,head=(.0,0,0),rh=mix((-.28,-.75,.95),(-.16,-.30,1.62),f),fr=1,elb=(.7,.4,-.8));LT['lamp'].data.energy=85;beacon(g,45);sun((.6,.7,-.3),.9)
    aim(LT['key'],(-1.0,-1.7,1.9),(0,0,1.2),20,(1,.85,.7));setcam(mix((-.75,-3.1,.55),(-.58,-1.95,1.05),sm(-.3,2.1,t)),mix((.0,0,1.35),(-.02,0,1.52),u),28,-.04,1,g)
def s21(u,t,g):
    on(A,1);PN.outputs[0].default_value=2;AF.outputs[0].default_value=1;k=knock(g);A.pose((.05,-.70,0),pi,.12,head=(.05+.04*k,0,0),rh=(-.10,-.20+.155*k,1.60),fr=1,elb=(.7,.5,-.9));LT['lamp'].data.energy=55;LT['ceil'].data.energy=30;LT['alarm'].data.energy=40;beacon(g,20)
    aim(LT['key'],(-.9,-.9,1.9),(0,0,1.6),8,(1,.8,.6));particles('burst',(g-45.96)%.42 if g>45.96 else -1,(-.1,.03,1.6),40,sp=.35,size=.0035,life=.5);setcam(mix((-.72,-.62,1.60),(-.55,-.50,1.62),u),(0,-.10,1.63),29,-.05,1.5+9*k,g)
CUT=[(0,s1),(2.08,s2),(4.21,s3),(6.04,s4),(8.21,s5),(10.75,s6),(12.71,s7),(14.96,s8),(17.1,s9),(19.04,s10),(21.71,s11),(23.71,s12),(25.42,s13a),(26.71,s13b),(29.17,s14a),(30.04,s14b),(30.83,s15),(34.21,s16),(36.29,s17),(38.71,s18),(40.5,s19),(42.25,s20a),(43.75,s20b),(45.71,s21),(46.54,s1pre)]
def setframe(fr):
    g=fr/FPS;i=max(k for k,c in enumerate(CUT) if c[0]<=g+.02);a=CUT[i][0];b=CUT[i+1][0] if i+1<len(CUT) else DUR
    base();lock(g>24);LT['spot'].data.spot_size=.6;LT['alarm'].data.color=(1,.03,.02);CUT[i][1]((g-a)/(b-a),max(0,g-a),g);flush();S.cycles.seed=fr
def setup(w,h,spp):
    r=S.render;r.engine='CYCLES';r.resolution_x,r.resolution_y=w,h;r.image_settings.file_format='JPEG';r.image_settings.quality=96;c=S.cycles;c.device='CPU';c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoising_quality='BALANCED';c.max_bounces=4;c.diffuse_bounces=2;c.glossy_bounces=3;c.transmission_bounces=2;c.transparent_max_bounces=8;c.caustics_reflective=c.caustics_refractive=False;c.sample_clamp_indirect=3;r.use_persistent_data=True
    c.use_light_tree=False   # few lights: plain sampling is ~25% faster here
    for m in bpy.data.materials:
        for q in (m.node_tree.nodes if m.node_tree else ()):
            if q.type=='TEX_NOISE' and m.name!='earth':q.inputs['Detail'].default_value=min(3,q.inputs['Detail'].default_value)
    S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';r.threads_mode='FIXED';r.threads=int(os.environ.get('THR','4'))
if __name__=='__main__':
    mode,out=sys.argv[1],sys.argv[2];os.makedirs(out,exist_ok=True)
    if mode=='cam4':
        setup(960,544,24);setframe(112);cam.data.sensor_fit='HORIZONTAL';cam.data.lens=30;S.render.image_settings.file_format='PNG';S.render.filepath=out+'/cam4.png';bpy.ops.render.render(write_still=True)
    elif mode=='frames':   # comma list
        setup(int(sys.argv[4]),int(sys.argv[4])*16//9,int(sys.argv[5]))
        for f in map(int,sys.argv[3].split(',')):setframe(f);S.render.filepath=f'{out}/{f:05d}.jpg';t=time.time();bpy.ops.render.render(write_still=True);print('FR',f,round(time.time()-t,2),flush=True)
    else:                  # final: every n-th frame starting at k, resumable
        setup(int(sys.argv[3]),int(sys.argv[3])*16//9,int(sys.argv[4]));k,n=int(sys.argv[5]),int(sys.argv[6])
        for f in range(k,int(round(DUR*FPS)),n):
            p=f'{out}/{f:05d}.jpg'
            if os.path.exists(p):continue
            setframe(f);S.render.filepath=p;bpy.ops.render.render(write_still=True);print('FR',f,flush=True)
