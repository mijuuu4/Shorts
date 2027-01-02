# Builds the whole 3D set procedurally (Blender / bpy). No external assets.
import bpy,math,random,json,numpy as np,bmesh
from mathutils import Matrix,Vector,Euler,noise
pi=math.pi;V=Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene;COL=S.collection
def T(x,y,z):return Matrix.Translation((x,y,z))
def R(ax,a):return Matrix.Rotation(a,4,ax)
# ---------- materials
def mat(name,col,rough=.5,metal=0,emit=0,bump=0,bscale=40,var=0,coat=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;b.inputs['Coat Weight'].default_value=coat
    if emit:b.inputs['Emission Color'].default_value=(*col,1);b.inputs['Emission Strength'].default_value=emit
    if bump or var:
        tc=n.new('ShaderNodeTexCoord');t=n.new('ShaderNodeTexNoise');t.inputs['Scale'].default_value=bscale;t.inputs['Detail'].default_value=5;l.new(tc.outputs['Object'],t.inputs['Vector'])
        if bump:
            bp=n.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.02;l.new(t.outputs['Fac'],bp.inputs['Height']);l.new(bp.outputs['Normal'],b.inputs['Normal'])
        if var:
            t2=n.new('ShaderNodeTexNoise');t2.inputs['Scale'].default_value=3.5;t2.inputs['Detail'].default_value=6;l.new(tc.outputs['Object'],t2.inputs['Vector'])
            r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.65
            r.color_ramp.elements[0].color=(*[c*(1-var) for c in col],1);r.color_ramp.elements[1].color=(*[min(1,c*(1+var*.4)) for c in col],1)
            l.new(t2.outputs['Fac'],r.inputs['Fac']);l.new(r.outputs['Color'],b.inputs['Base Color'])
    return m
M=dict(
 suit=mat('suit',(.78,.78,.76),.75,bump=.25,bscale=60,var=.18),joint=mat('joint',(.16,.17,.19),.8),shell=mat('shell',(.85,.85,.84),.28,coat=.5),
 orange=mat('orange',(.95,.24,.03),.5),dark=mat('dark',(.035,.04,.05),.5),metal=mat('metal',(.55,.56,.58),.32,1),glove=mat('glove',(.22,.23,.25),.7),
 gold=mat('gold',(1,.58,.16),.06,1),paint=mat('paint',(.55,.57,.6),.45,bump=.1,bscale=12,var=.35),wall=mat('wall',(.4,.43,.47),.5,bump=.08,var=.25),
 floor=mat('floor',(.10,.11,.13),.35,.3,var=.3),skin=mat('skin',(.78,.44,.30),.5),hair=mat('hair',(.045,.018,.012),.38),white=mat('white',(.9,.9,.9),.12,coat=1),
 iris=mat('iris',(.12,.33,.28),.2),black=mat('black',(.004,.004,.005),.12,coat=1),lip=mat('lip',(.5,.16,.14),.45),mouth=mat('mouth',(.09,.01,.012),.6),under=mat('under',(.025,.06,.13),.7,bump=.1,bscale=80),
 cyan=mat('cyan',(.05,.65,1),.5,emit=3),red=mat('red',(1,.02,.01),.5,emit=3.5),green=mat('green',(.05,1,.25),.5,emit=3),warm=mat('warm',(1,.62,.3),.5,emit=7),lampw=mat('lampw',(.85,.93,1),.5,emit=14),
 solar=mat('solar',(.01,.02,.09),.12,.6),rock=mat('rock',(.2,.195,.19),.95,bump=.5,bscale=8,var=.3),foil=mat('foil',(.9,.5,.12),.25,1,bump=.7,bscale=14),plant=mat('plant',(.06,.3,.06),.6),spark=mat('spark',(1,.6,.2),.5,emit=60),grain=mat('grain',(.4,.39,.37),1))
def nodemat(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;return m,m.node_tree.nodes,m.node_tree.links
def glass(name,tint,refl):
    m,n,l=nodemat(name);n.clear();o=n.new('ShaderNodeOutputMaterial');a=n.new('ShaderNodeBsdfTransparent');a.inputs[0].default_value=(*tint,1);g=n.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.03
    f=n.new('ShaderNodeFresnel');f.inputs[0].default_value=refl;x=n.new('ShaderNodeMixShader');l.new(f.outputs[0],x.inputs[0]);l.new(a.outputs[0],x.inputs[1]);l.new(g.outputs[0],x.inputs[2]);l.new(x.outputs[0],o.inputs[0]);return m
M['glass']=glass('glass',(.93,.97,1),1.3);M['clear']=glass('clear',(.97,.97,.95),1.22)
# ---------- mesh helpers
def obj(name,verts,faces,m,parent=None,loc=(0,0,0),rot=(0,0,0),smooth=True):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(M[m] if isinstance(m,str) else m)
    if smooth:me.shade_smooth()
    o=bpy.data.objects.new(name,me);COL.objects.link(o);o.location=loc;o.rotation_euler=rot
    if parent:o.parent=parent
    return o
def lathe(prof,m,sx=1,sy=1,n=28,p=2,**k):
    vs=[];fs=[]
    for r,z in prof:
        for i in range(n):
            a=2*pi*i/n;c,s=math.cos(a),math.sin(a);q=(abs(c)**p+abs(s)**p)**(-1/p);vs.append((r*q*c*sx,r*q*s*sy,z))
    for j in range(len(prof)-1):
        for i in range(n):a=j*n+i;b=j*n+(i+1)%n;fs.append((a,b,b+n,a+n))
    fs+=[tuple(range(n))[::-1],tuple(range((len(prof)-1)*n,len(prof)*n))]
    return obj('lathe',vs,fs,m,**k)
def smoothp(pts,k=5):
    # catmull-rom through (r,z)
    P=[pts[0]]+list(pts)+[pts[-1]];o=[]
    for i in range(1,len(P)-2):
        for j in range(k):
            t=j/k;o.append(tuple(.5*((2*P[i][d])+(-P[i-1][d]+P[i+1][d])*t+(2*P[i-1][d]-5*P[i][d]+4*P[i+1][d]-P[i+2][d])*t*t+(-P[i-1][d]+3*P[i][d]-3*P[i+1][d]+P[i+2][d])*t**3) for d in(0,1)))
    return [(max(r,.001),z) for r,z in o+[pts[-1]]]
def capsule(r0,r1,L,m,**k): # from z=0 down to -L
    pr=[(r1*math.sin(a),-L-r1*math.cos(a)) for a in np.linspace(.02,pi/2,7)]+[(r0*math.cos(a),r0*math.sin(a)) for a in np.linspace(0,pi/2-.02,7)]
    return lathe(pr,m,n=k.pop('n',20),**k)
def ell(rx,ry,rz,m,n=24,**k):
    return lathe([(math.sin(a),-math.cos(a)*rz) for a in np.linspace(.01,pi-.01,n//2+1)],m,rx,ry,n=n,**k)
def box(sx,sy,sz,m,bev=.015,**k):
    x,y,z=sx/2,sy/2,sz/2;o=obj('box',[(a*x,b*y,c*z) for a in(-1,1) for b in(-1,1) for c in(-1,1)],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m,smooth=False,**k)
    if bev:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(bev,x*.9,y*.9,z*.9),segments=3,affect='EDGES',profile=.5);bm.to_mesh(o.data);bm.free();o.data.shade_smooth()
        o.data.set_sharp_from_angle(angle=.6)
    return o
def torus(R0,r,m,n=36,k=10,**kw):
    vs=[((R0+r*math.cos(b))*math.cos(a),(R0+r*math.cos(b))*math.sin(a),r*math.sin(b)) for a in np.linspace(0,2*pi,n,False) for b in np.linspace(0,2*pi,k,False)]
    return obj('tor',vs,[(i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+(j+1)%k,i*k+(j+1)%k) for i in range(n) for j in range(k)],m,**kw)
def tube(pts,r,m,parent=None,loc=(0,0,0)):
    c=bpy.data.curves.new('tube','CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;s=c.splines.new('NURBS');s.points.add(len(pts)-1);s.use_endpoint_u=True;s.order_u=3
    for q,w in zip(s.points,pts):q.co=(*w,1)
    c.materials.append(M[m]);c.use_fill_caps=True;o=bpy.data.objects.new('tube',c);COL.objects.link(o);o.parent=parent;o.location=loc;return o
FONT=None
import glob
for f in glob.glob('/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf')+glob.glob('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'):FONT=FONT or bpy.data.fonts.load(f)
def text(s,size,m,parent=None,loc=(0,0,0),rot=(pi/2,0,0)):
    c=bpy.data.curves.new('txt','FONT');c.body=s;c.size=size;c.font=FONT;c.align_x='CENTER';c.align_y='CENTER';c.extrude=.001;c.materials.append(M[m]);o=bpy.data.objects.new('txt',c);COL.objects.link(o);o.parent=parent;o.location=loc;o.rotation_euler=rot;return o
def empty(name='e',parent=None):
    o=bpy.data.objects.new(name,None);COL.objects.link(o);o.parent=parent;return o
def kids(o):
    r=[]
    for c in o.children:r+=[c]+kids(c)
    return r
VISQ={}
def hide(o,h):VISQ[o]=bool(h)
def hidden(o):return VISQ.get(o,o.hide_render)
def flush():
    for o,h in VISQ.items():
        if o.hide_render!=h:o.hide_render=h
    VISQ.clear()
KC={}
def show(o,v=True):
    if o not in KC:KC[o]=[o]+kids(o)
    for c in KC[o]:hide(c,not v)
# ---------- head (same face is used inside the room AND inside the helmet)
class Head:
    def __init__(s,parent):
        s.e=empty('head',parent);e=s.e
        me=ell(1,1,1,'skin',n=64,parent=e).data
        for v in me.vertices:
            x,y,z=v.co;f=max(0,-y)
            low=max(0,-z);w=1-.30*low**1.6
            X=x*.135*w;Y=y*.145*(1-.12*low);Z=z*.165
            ck=math.exp(-((abs(x)-.5)**2+(z+.3)**2)/.08)*f;Y-=.012*ck;X+=math.copysign(.006*ck,x)
            Y-=.014*math.exp(-(x**2/.05+(z+.88)**2/.05))*f       # chin
            es=math.exp(-((abs(x)-.40)**2/.05+(z-.02)**2/.05))*f;Y+=.016*es   # eye sockets
            v.co=(X,Y,Z)
        ell(.014,.02,.014,'skin',parent=e,loc=(0,-.150,-.035));tube([(0,-.139,.02),(0,-.149,-.005),(0,-.154,-.03)],.0075,'skin',e)
        for q in(-1,1):ell(.018,.03,.036,'skin',parent=e,loc=(q*.132,.005,-.01),rot=(0,0,q*.35))
        s.eyes=[];s.lids=[];s.brow=[]
        for q in(-1,1):
            g=empty('eye',e);g.location=(q*.055,-.100,.008);ell(.037,.037,.037,'white',n=32,parent=g)
            ell(.0185,.006,.0185,'iris',parent=g,loc=(0,-.0345,0));ell(.0095,.004,.0095,'black',parent=g,loc=(0,-.0395,0));ell(.0035,.002,.0035,'lampw',parent=g,loc=(.006,-.0425,.007),n=10)
            s.eyes.append(g)
            for up in(1,-1):
                n=24;vs=[];fs=[];r=.0395
                for j in range(9):
                    t=j/8*pi/2
                    for i in range(n+1):
                        a=pi*i/n;vs.append((r*math.cos(a)*1,-r*math.sin(a)*math.cos(t),up*r*math.sin(a)*math.sin(t)))
                for j in range(8):
                    for i in range(n):a=j*(n+1)+i;fs.append((a,a+1,a+n+2,a+n+1))
                l=obj('lid',vs,fs,'skin',e,g.location[:]);
                s.lids.append((l,up))
                if up==1:tube([(r*1.02*math.cos(a),-r*1.02*math.sin(a),0) for a in np.linspace(.25,pi-.25,9)],.0022,'hair',l)
            b=tube([(-.032,.004,-.004),(-.01,-.004,.006),(.014,-.004,.006),(.034,.006,-.003)],.0055,'hair',e);b.location=(q*.056,-.137,.068);s.brow.append((b,q))
        s.lip=tube([(-.03,.012,.002),(-.012,0,-.001),(.012,0,-.001),(.03,.012,.002)],.0055,'lip',e,(0,-.139,-.086))
        s.open=ell(.02,.008,.017,'mouth',parent=e,loc=(0,-.136,-.09));s.olip=torus(.021,.0045,'lip',parent=e,loc=(0,-.139,-.09),rot=(pi/2,0,0))
        # hair: cap with hairline, side strands and bun
        me=ell(1,1,1,'hair',n=180,parent=e).data;bm=bmesh.new();bm.from_mesh(me)
        bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.y<-.50+(.9-v.co.z)*.50-.1 and v.co.z<.93 and v.co.y<-.05-(v.co.z-.45)*1.1 or v.co.z<-.55],context='VERTS')
        for v in bm.verts:
            a=math.atan2(v.co.x,v.co.y+.9);w=1+.018*math.sin(a*34);v.co=(v.co.x*.150*w,v.co.y*.160*w+.006,v.co.z*.182*w+.004)
        bm.to_mesh(me);bm.free()
        for q in(-1,1):
            tube([(q*.02,-.10,.158),(q*.085,-.128,.115),(q*.130,-.085,.05),(q*.139,-.045,-.03),(q*.128,-.055,-.085)],.013,'hair',e)
            tube([(q*.01,-.06,.178),(q*.07,-.118,.142),(q*.125,-.075,.085),(q*.143,-.02,.03)],.018,'hair',e)
        s.bun=ell(.068,.06,.062,'hair',parent=e,loc=(0,.13,.13));s.bun2=torus(.042,.022,'hair',parent=e,loc=(0,.10,.11),rot=(.9,0,0))
    def face(s,wide=.8,look=(0,0),fear=.5,mouth=0):
        # wide: 0 closed .. 1 wide open; fear raises inner brows
        for g in s.eyes:g.rotation_euler=(look[1],0,look[0])
        for l,up in s.lids:l.rotation_euler=((-(.10+.75*wide) if up==1 else .25+.3*wide),0,0)
        for b,q in s.brow:b.location.z=.066+.016*fear;b.rotation_euler=(0,q*.38*fear,0)
        hide(s.open,mouth<.05);hide(s.olip,mouth<.05);hide(s.lip,mouth>=.05)
        k=.4+.8*mouth;s.open.scale=(.8,1,k);s.olip.scale=(.8,k,1)
# ---------- rig
def frame(o,d,pole):
    z=-(V(d).normalized());y=V(pole)-z*V(pole).dot(z);y.normalize();x=y.cross(z);m=Matrix((x,y,z)).transposed().to_4x4();m.translation=o;return m
def ik(a,t,l1,l2,pole):
    a=V(a);t=V(t);d=t-a;L=min(max(d.length,abs(l1-l2)+.02),(l1+l2)*.998);u=d.normalized();c=(l1*l1+L*L-l2*l2)/(2*l1*L);h=l1*math.sqrt(max(0,1-c*c));p=V(pole)-u*V(pole).dot(u);p.normalize()
    k=a+u*l1*c+p*h;e=a+u*L;return frame(a,k-a,p),frame(k,e-k,p),e
def hand(parent,m,fist,q,sc=1):
    h=empty('hand',parent);ell(.046*sc,.026*sc,.055*sc,m,parent=h,loc=(0,0,-.045*sc))
    for i in range(4):
        x=(-.034+.0225*i)*sc;L=(.05,.058,.055,.044)[i]*sc
        if fist:
            k=empty('f',h);k.location=(x,0,-.085*sc);k.rotation_euler=(1.5,0,0);capsule(.0135*sc,.0125*sc,.035*sc,m,n=12,parent=k)
            k2=empty('f',k);k2.location=(0,0,-.035*sc);k2.rotation_euler=(1.5,0,0);capsule(.0125*sc,.011*sc,.03*sc,m,n=12,parent=k2)
        else:
            k=empty('f',h);k.location=(x,0,-.085*sc);k.rotation_euler=(.25,(i-1.5)*.1,0);capsule(.0135*sc,.0125*sc,L*.55,m,n=12,parent=k)
            k2=empty('f',k);k2.location=(0,0,-L*.55);k2.rotation_euler=(.35,0,0);capsule(.0125*sc,.01*sc,L*.5,m,n=12,parent=k2)
    k=empty('th',h);k.location=(q*.04*sc,-.005,-.03*sc);k.rotation_euler=(.5 if fist else .2,-q*(.35 if fist else .75),0);capsule(.015*sc,.012*sc,.055*sc,m,n=12,parent=k)
    return h
class Rig:
    def __init__(s,suit=True,head=True):
        s.suit=suit;s.root=empty('rig');E=lambda n:empty(n,s.root);s.j={n:E(n) for n in('pel','che','hea','ua0','la0','ha0','ua1','la1','ha1','ul0','ll0','fo0','ul1','ll1','fo1')};j=s.j;s.sw=.27 if suit else .165;s.hands={}
        if suit:
            lathe(smoothp([(.02,-.17),(.13,-.15),(.19,-.05),(.195,.05),(.17,.12)]),'suit',1,.85,p=2.4,parent=j['pel'])
            for i in range(3):torus(.172,.022,'joint',parent=j['pel'],loc=(0,0,.10+.035*i)).scale=(1,.85,1)
            torus(.195,.016,'orange',parent=j['pel'],loc=(0,0,.03)).scale=(1,.87,1)
            lathe(smoothp([(.17,-.14),(.215,-.06),(.245,.08),(.235,.2),(.16,.29),(.12,.32)]),'suit',1.05,.82,p=2.6,parent=j['che'])
            box(.44,.2,.62,'shell',.05,parent=j['che'],loc=(0,.28,.1));box(.34,.05,.18,'paint',.02,parent=j['che'],loc=(0,.395,.2));box(.3,.04,.1,'orange',.015,parent=j['che'],loc=(0,.395,-.03))
            for q in(-1,1):
                lathe([(.05,-.2),(.062,-.18),(.062,.16),(.04,.2)],'metal',parent=j['che'],loc=(q*.27,.28,.08))
                tube([(q*.16,.24,.0),(q*.3,.1,-.04),(q*.25,-.16,-.02),(q*.11,-.24,.0)],.016,'joint',j['che'])
            box(.25,.09,.15,'dark',.02,parent=j['che'],loc=(0,-.235,-.0));s.scr=box(.13,.01,.085,'black',.004,parent=j['che'],loc=(-.045,-.283,.005))
            s.o2=text("1%",.07,'red',j['che'],(-.045,-.2895,.005));
            for i,m in enumerate(('red','warm','cyan')):ell(.011,.008,.011,m,n=12,parent=j['che'],loc=(.05+.028*i,-.283,.035))
            for i in range(2):lathe([(.016,0),(.016,.02),(.012,.024)],'orange',parent=j['che'],loc=(.055+.04*i,-.28,-.025),rot=(pi/2,0,0),n=14)
            box(.25,.016,.085,'dark',.008,parent=j['che'],loc=(0,-.198,.165),rot=(-.16,0,0));text("VEGA",.066,'lampw',j['che'],(0,-.2085,.166),(pi/2-.16,0,0))
            torus(.15,.025,'metal',parent=j['che'],loc=(0,0,.315))
            # helmet
            H=j['hea'];n=72;vs=[];shell=[];vis=[];r=.245
            for a in range(37):
                for b in range(n):
                    t=pi*a/36;f=2*pi*b/n;vs.append((r*math.sin(t)*math.cos(f),r*math.sin(t)*math.sin(f)*1.03,r*math.cos(t)*1.03))
            for a in range(36):
                for b in range(n):
                    f=(a*n+b,(a+1)*n+b,(a+1)*n+(b+1)%n,a*n+(b+1)%n);c=sum((V(vs[i]) for i in f),V())/4;c.normalize()
                    az=math.atan2(c.x,-c.y);el=math.asin(c.z);(vis if (abs(az)/1.13)**2.6+(abs(el-.0)/.74)**2.6<1 else shell).append(f)
            s.shell=obj('helmet',vs,shell,'shell',H,(0,0,.03));md=s.shell.modifiers.new('s','SOLIDIFY');md.thickness=.018;md.offset=1
            s.vis=obj('visor',vs,vis,'gold',H,(0,0,.03))
            # rim
            pts=[]
            for a in np.linspace(0,2*pi,64,False):
                ca,sa=math.cos(a),math.sin(a);az=1.13*math.copysign(abs(ca)**(2/2.6),ca);el=.74*math.copysign(abs(sa)**(2/2.6),sa);k=r+.012;pts.append((k*math.cos(el)*math.sin(az),-k*math.cos(el)*math.cos(az)*1.03,k*math.sin(el)*1.03))
            o=tube(pts,.016,'joint',H,(0,0,.03));o.data.splines[0].use_cyclic_u=True;o.data.splines[0].use_endpoint_u=False
            s.lamps=[]
            for q in(-1,1):
                box(.06,.13,.075,'joint',.015,parent=H,loc=(q*.262,-.03,.09));ell(.024,.008,.024,'lampw',parent=H,loc=(q*.262,-.097,.09))
            box(.05,.3,.03,'orange',.012,parent=H,loc=(0,.06,.285),rot=(.15,0,0))
            lw=dict(a0=.1,a1=.082,b0=.082,b1=.07,t0=.13,t1=.105,c0=.11,c1=.095)
        else:
            lathe(smoothp([(.03,-.15),(.12,-.12),(.148,-.03),(.13,.08),(.112,.16)]),'under',1,.78,parent=j['pel'])
            lathe(smoothp([(.11,-.15),(.125,-.02),(.15,.1),(.155,.19),(.10,.265),(.05,.29)]),'under',1.08,.72,parent=j['che'])
            lathe([(.056,.22),(.052,.27),(.05,.40)],'skin',parent=j['che']);torus(.066,.012,'cyan',parent=j['che'],loc=(0,0,.272)).scale=(1,.9,.6)
            for q in(-1,1):tube([(q*.04,-.085,.25),(q*.09,-.118,.12),(q*.085,-.1,-.05),(q*.07,-.095,-.14)],.005,'cyan',j['che'])
            text("VEGA",.035,'lampw',j['che'],(.062,-.1235,.12),(pi/2,0,.15))
            lw=dict(a0=.05,a1=.042,b0=.042,b1=.033,t0=.08,t1=.055,c0=.055,c1=.04)
        if head:s.head=Head(j['hea']);s.head.e.location=(0,.0,.03 if suit else .16);s.head.e.scale=(1.0,)*3 if suit else (1.12,)*3
        s.l=(.29,.27,.42,.42)
        cm='suit' if suit else 'under'
        for i,q in((0,-1),(1,1)):
            capsule(lw['a0'],lw['a1'],s.l[0],cm,parent=j[f'ua{i}']);capsule(lw['b0'],lw['b1'],s.l[1]-.02,cm,parent=j[f'la{i}'])
            capsule(lw['t0'],lw['t1'],s.l[2],cm,parent=j[f'ul{i}']);capsule(lw['c0'],lw['c1'],s.l[3]-.05,cm,parent=j[f'll{i}'])
            if suit:
                for z in(-.02,.0,.02):torus(.078,.016,'joint',parent=j[f'la{i}'],loc=(0,0,z));torus(.1,.02,'joint',parent=j[f'll{i}'],loc=(0,0,z*1.3))
                torus(.088,.012,'orange',parent=j[f'ua{i}'],loc=(0,0,-.15));torus(.112,.013,'orange',parent=j[f'ul{i}'],loc=(0,0,-.24));torus(.066,.018,'metal',parent=j[f'la{i}'],loc=(0,0,-.24))
                f=j[f'fo{i}'];sole(.02,f,'joint');lathe(smoothp([(.07,-.05),(.082,0),(.088,.05),(.1,.12)]),'suit',.95,1.1,parent=f,loc=(0,.02,0));ell(.078,.15,.075,'suit',parent=f,loc=(0,-.055,-.025));torus(.098,.018,'joint',parent=f,loc=(0,.02,.1))
            else:
                f=j[f'fo{i}'];ell(.045,.11,.045,'dark',parent=f,loc=(0,-.045,-.03));ell(.045,.05,.06,'dark',parent=f,loc=(0,.02,-.01))
            for fist in(0,1):s.hands[i,fist]=hand(j[f'ha{i}'],'glove' if suit else 'skin',fist,-q,1.25 if suit else .95)
        if suit:
            s.tool=empty('tool',j['ha1']);capsule(.014,.012,.1,'orange',parent=s.tool,loc=(0,-.03,-.06),rot=(.2,0,0));lathe([(.0015,-.2),(.009,-.14),(.009,-.1)],'metal',n=10,parent=s.tool,loc=(0,-.03,-.02),rot=(.2,0,0))
    def pose(s,pos=(0,0,0),yaw=0,lean=0,side=0,twist=0,crouch=0,head=(0,0,0),lh=None,rh=None,lf=(-.13,0,0,0),rf=(.13,0,0,0),fl=0,fr=0,tool=0,pel=.93,elb=None):
        # right = index 1 (local +x as the figure faces -y => viewer's right). pos is the ground point.
        j=s.j;W=T(*pos)@R('Z',yaw);P=W@T(0,0,pel-crouch)@R('X',lean*.35)@R('Y',side*.5);C=P@T(0,0,.3)@R('X',lean*.65)@R('Y',side*.5)@R('Z',twist);H=C@T(0,0,.53 if s.suit else .25)@Euler((head[0],head[2],head[1]),'XYZ').to_matrix().to_4x4()
        j['pel'].matrix_world=P;j['che'].matrix_world=C;j['hea'].matrix_world=H;s.M=dict(P=P,C=C,H=H,W=W)
        for i,q,t in((0,-1,lh),(1,1,rh)):
            a=C@V((q*s.sw,0,.2));t=V(t) if t is not None else C@V((q*(s.sw+.09),-.10,-.28));po=C.to_3x3()@V(elb or (q*.7,.6,-.5))
            A,B,e=ik(a,t,s.l[0],s.l[1],po);j[f'ua{i}'].matrix_world=A;j[f'la{i}'].matrix_world=B;B=B.copy();B.translation=e;j[f'ha{i}'].matrix_world=B@R('Z',pi if 1 else 0)
            f=(lf,rf)[i];hp=P@V((q*.105,0,-.06));F=W@T(f[0],f[1],f[2]+.11)@R('X',f[3]);ank=F@V((0,.02,.03))
            A,B,e=ik(hp,ank,s.l[2],s.l[3],W.to_3x3()@V((q*.12,-1,0)));j[f'ul{i}'].matrix_world=A;j[f'll{i}'].matrix_world=B;j[f'fo{i}'].matrix_world=F
        for(i,k),h in s.hands.items():show(h,bool((fl,fr)[i])==bool(k) and not hidden(s.root))
        if s.suit:show(s.tool,bool(tool))
    def vis_all(s,v):
        show(s.root,v)
SOLE=[(0,-.19),(.045,-.18),(.07,-.14),(.075,-.08),(.066,0),(.062,.06),(.06,.11),(.035,.145),(0,.15)]
def sole_w(y):return float(np.interp(y,[b for a,b in SOLE],[a for a,b in SOLE]))
def sole(z,parent,m):
    ys=np.linspace(-.1895,.1497,70);vs=[];
    for zz in(-.11,-.06):
        vs+=[(sole_w(y)*1.12,y,zz) for y in ys]+[(-sole_w(y)*1.12,y,zz) for y in ys[::-1]]
    n=140;obj('sole',vs,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,parent,smooth=False)
# ---------- terrain
rng=random.Random(3);CR=[(rng.uniform(-60,60),rng.uniform(-75,-5),rng.uniform(1.0,6)) for _ in range(70)];CR=[c for c in CR if math.hypot(c[0],c[1]+1)>c[2]*2+4.5]
CR+=[(-5.2,-6.2,1.1),(5.6,-4.4,.8),(3.9,-9.5,1.6),(-3.4,-11.5,.9)]
# trail of footprints: x,y,heading (direction of travel -y = heading 0)
def trail(s):  # s in metres from the door
    return V((.9*math.sin(s*.33)*min(1,s/4),-.55-s,0))
STEP=.52;PR=[]
for i in range(44):
    a=trail(i*STEP);b=trail(i*STEP+.1);d=(b-a).normalized();h=math.atan2(d.x,-d.y);q=-1 if i%2 else 1;PR.append((a.x+q*.125*math.cos(h),a.y+q*.125*math.sin(h),h))
def height(X,Y,prints,fine=False):
    r=np.hypot(X-.7,Y+1);flat=np.clip((r-7)/26,0,1)**1.3
    Z=flat*(1.5*np.sin(X*.11+1)*np.cos(Y*.09)+.8*np.sin(X*.23+Y*.19))+.018*np.sin(X*1.7+np.sin(Y*1.3))*np.cos(Y*1.9)
    far=np.clip((r-45)/70,0,1)**1.5;Z+=far*(13*np.abs(np.sin(X*.021+.6)*np.cos(Y*.017+.4))+7*np.abs(np.sin(X*.05+Y*.033)))
    for cx,cy,cr in CR:
        d=np.hypot(X-cx,Y-cy)/cr;Z+=cr*.2*np.where(d<1,d**2-1+.35,.35*np.exp(-((d-1)/.35)**2)*(d<2.4))*(d<2.4)
    for px,py,h in prints:
        m=(np.abs(X-px)<.35)&(np.abs(Y-py)<.35)
        if not m.any():continue
        x=X[m]-px;y=Y[m]-py;lx=x*math.cos(h)+y*math.sin(h);ly=-x*math.sin(h)+y*math.cos(h)
        w=np.interp(ly,[b for a,b in SOLE],[a for a,b in SOLE],0,0)*1.1;yd=np.maximum(np.abs(ly+.02)-.17,0);d=np.hypot(np.maximum(np.abs(lx)-w,0),yd)
        ins=1/(1+np.exp((d-.008)/.0035));rim=.012*np.exp(-((d-.03)/.016)**2)
        tread=.007*(np.sin(ly*2*pi/.036)>.15) if fine else .003*np.sin(ly*2*pi/.036)
        Z[m]+=-.034*ins+rim*(1-ins)+tread*ins
    return Z
def grid(xs,ys,z,m,name):
    nx,ny=len(xs),len(ys);X,Y=np.meshgrid(xs,ys);co=np.stack([X,Y,z],-1).reshape(-1,3).astype(np.float32);i=np.arange(nx*ny).reshape(ny,nx);f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4).astype(np.int32)
    me=bpy.data.meshes.new(name);me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel());me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,4,dtype=np.int32));me.update(calc_edges=True);me.shade_smooth();me.materials.append(m);o=bpy.data.objects.new(name,me);COL.objects.link(o);return o
mr,n,l=nodemat('regolith');b=n['Principled BSDF'];b.inputs['Roughness'].default_value=1;b.inputs['Specular IOR Level'].default_value=.1
g=n.new('ShaderNodeNewGeometry');t1=n.new('ShaderNodeTexNoise');t1.inputs['Scale'].default_value=1.3;t1.inputs['Detail'].default_value=8;l.new(g.outputs['Position'],t1.inputs[0]);rp=n.new('ShaderNodeValToRGB');rp.color_ramp.elements[0].color=(.13,.13,.135,1);rp.color_ramp.elements[1].color=(.33,.32,.31,1);rp.color_ramp.elements[0].position=.3;rp.color_ramp.elements[1].position=.7;l.new(t1.outputs['Fac'],rp.inputs[0]);l.new(rp.outputs[0],b.inputs['Base Color'])
t2=n.new('ShaderNodeTexNoise');t2.inputs['Scale'].default_value=34;t2.inputs['Detail'].default_value=7;t2.inputs['Roughness'].default_value=.7;l.new(g.outputs['Position'],t2.inputs[0]);bp=n.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.014;bp.inputs['Strength'].default_value=.8;l.new(t2.outputs['Fac'],bp.inputs['Height']);l.new(bp.outputs[0],b.inputs['Normal'])
N=760;u=np.linspace(-1,1,N);ax=1.9*np.sinh(u*5.0)
FP=PR[6];fx=np.linspace(FP[0]-.55,FP[0]+.55,300);fy=np.linspace(FP[1]-.55,FP[1]+.55,300)
X,Y=np.meshgrid(ax+.4,ax-2.6);Z=height(X,Y,PR);hole=np.maximum(np.abs(X-FP[0]),np.abs(Y-FP[1]))
terrain=grid(ax+.4,ax-2.6,np.where(hole<.5,Z-.08,Z),mr,'terrain')
X,Y=np.meshgrid(fx,fy);fine=grid(fx,fy,height(X,Y,PR,True)+.0005,mr,'fine')
rocks=empty('rocks');base=[]
for i in range(5):
    me=ell(1,1,1,'rock',n=26).data;o=[q for q in COL.objects if q.data==me][0]
    for v in me.vertices:v.co=v.co*(1+.45*noise.noise(v.co*1.3+V((i*9,0,0)))+.15*noise.noise(v.co*4))
    COL.objects.unlink(o);base.append(me)
for i in range(170):
    a=rng.uniform(0,2*pi);d=3.2+rng.random()**1.7*45;x=.5+d*math.cos(a);y=-3.5-abs(d*math.sin(a))*.95
    if abs(x-trail(max(0,-.55-y)).x)<.7 or (y>-2.2 and -1<x<3.8):continue
    s=rng.choice([.05,.07,.1,.16,.3])*(1+d/22);z=float(height(np.array([[x]]),np.array([[y]]),[])[0,0]);o=bpy.data.objects.new('rock',base[i%5]);COL.objects.link(o);o.parent=rocks;o.location=(x,y,z+s*.1);o.scale=(s,s*.85,s*.65);o.rotation_euler=(0,0,a*5)
# ---------- station
ext=empty('ext');room=empty('room')
def B(x0,x1,y0,y1,z0,z1,m,par=ext,bev=.02):return box(x1-x0,y1-y0,z1-z0,m,bev,parent=par,loc=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2))
DW,DH=.65,2.3;FZ=.0
B(-3.4,-DW,0,.2,-.3,3.3,'paint');B(-DW,DW,0,.2,DH,3.3,'paint');B(DW,1.5,0,.2,-.3,3.3,'paint');B(1.5,3.5,0,.2,-.3,.95,'paint');B(1.5,3.5,0,.2,2.1,3.3,'paint');B(3.5,4.8,0,.2,-.3,3.3,'paint')
lathe([(math.cos(a),math.sin(a)*1.7) for a in np.linspace(0,pi/2-.01,16)],'paint',4.1,2.4,n=64,parent=ext,loc=(.7,2.3,3.1));torus(.5,.07,'metal',parent=ext,loc=(.7,.45,4.15),rot=(1.1,0,0))
for x in(-3.35,-2.1,4.72):B(x-.07,x+.07,-.1,0,-.3,3.3,'metal')
B(-3.4,4.8,-.14,0,3.02,3.18,'orange');B(-3.4,4.8,-.05,0,2.62,2.68,'metal')
for a,b_,c,d in((-.77,-.65,-.1,DH+.12),(.65,.77,-.1,DH+.12)):B(a,b_,-.09,.2,c,d,'orange')
B(-.77,.77,-.09,.2,DH,DH+.12,'orange');B(-.9,.9,-.75,.0,-.12,.0,'metal')
for a,b_,c,d in((1.42,1.52,.87,2.18),(3.48,3.58,.87,2.18),(1.42,3.58,.87,.97),(1.42,3.58,2.08,2.18)):B(a,b_,-.06,.2,c,d,'metal')
gl=B(1.5,3.5,.09,.11,.95,2.1,'glass',bev=0)
text("PLOT-4",.34,'dark',ext,(2.5,-.006,2.42));text("01",.3,'dark',ext,(-1.5,-.006,1.9))
for x in(-2.9,-2.6):lathe([(.13,0),(.15,.05),(.15,1.2),(.1,1.3)],'metal',parent=ext,loc=(x,-.28,.0))
tube([(-2.6,-.28,1.3),(-2.4,-.3,1.7),(-2.1,-.1,1.9),(-2.1,.05,2.0)],.035,'joint',ext)
B(1.0,1.2,-.05,0,1.15,1.5,'dark',bev=.01)   # door lock panel
LKG=ell(.05,.015,.05,'green',parent=ext,loc=(1.1,-.055,1.4));LKR=ell(.05,.015,.05,'red',parent=ext,loc=(1.1,-.055,1.4));TL=text("LOCKED",.042,'red',ext,(1.1,-.053,1.29));TO=text("OPEN",.042,'green',ext,(1.1,-.053,1.29))
for i in range(3):B(1.04+.045*i,1.07+.045*i,-.06,-.04,1.19,1.22,'metal',bev=.004)
lampbox=B(-.3,.3,-.3,-.02,2.56,2.64,'joint');lampface=B(-.26,.26,-.28,-.04,2.545,2.56,'warm',bev=0)
bcn=lathe([(.07,0),(.07,.02),(.055,.1),(.02,.13)],'red',parent=ext,loc=(1.0,-.1,2.75));camb=box(.1,.22,.1,'shell',parent=ext,loc=(-1.1,-.2,2.72),rot=(-.5,0,-.6))
for x in(-7.5,7.6):
    for k in range(2):
        q=box(2.6,.05,1.3,'solar',.01,parent=ext,loc=(x,1+k*2.6,2.3),rot=(.9,0,0));box(2.7,.03,1.4,'metal',.01,parent=ext,loc=(x,1.03+k*2.6,2.28),rot=(.9,0,0));lathe([(.05,0),(.05,2.2)],'metal',parent=ext,loc=(x,1.1+k*2.6,0))
lathe([(.05,0),(.04,2.6)],'metal',parent=ext,loc=(3.4,1.6,4.0),n=12);dish=lathe([(.02,0),(.35,.06),(.62,.2),(.8,.4),(.78,.41),(.6,.22),(.33,.08),(.01,.02)],'shell',parent=ext,loc=(3.4,1.5,6.3),rot=(.8,0,.5))
ell(.05,.05,.05,'red',parent=ext,loc=(3.4,1.6,6.75))
# door
door=empty('door');me=box(1.3,.08,2.3,'paint',.01,parent=door,loc=(0,0,1.15));ct=lathe([(.26,-.2),(.26,.2)],'dark',n=48,loc=(0,0,1.64),rot=(pi/2,0,0))
ct.parent=door;md=me.modifiers.new('b','BOOLEAN');md.object=ct;md.operation='DIFFERENCE';md.solver='EXACT';bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();nm=bpy.data.meshes.new_from_object(me.evaluated_get(dg));me.modifiers.clear();me.data=nm;bpy.data.objects.remove(ct);doorp=me
torus(.272,.028,'metal',parent=door,loc=(0,-.045,1.64),rot=(pi/2,0,0),n=48);torus(.272,.028,'metal',parent=door,loc=(0,.045,1.64),rot=(pi/2,0,0),n=48);lathe([(.262,-.008),(.262,.008)],'glass',parent=door,loc=(0,0,1.64),rot=(pi/2,0,0),n=48)
for i in range(10):a=i*pi/5+.3;ell(.012,.01,.012,'metal',n=10,parent=door,loc=(.272*math.cos(a),-.075,1.64+.272*math.sin(a)))
import os
TEX=os.environ['TEX']
md,n,l=nodemat('doormat');b=n['Principled BSDF'];b.inputs['Roughness'].default_value=.5;tc=n.new('ShaderNodeTexCoord');sep=n.new('ShaderNodeSeparateXYZ');l.new(tc.outputs['Object'],sep.inputs[0])
def nmath(op,a,bv,c=None):
    q=n.new('ShaderNodeMath');q.operation=op
    for i,x in enumerate((a,bv,c)):
        if x is None:continue
        if isinstance(x,(int,float)):q.inputs[i].default_value=x
        else:l.new(x,q.inputs[i])
    return q.outputs[0]
cb=n.new('ShaderNodeCombineXYZ');l.new(nmath('ADD',nmath('DIVIDE',sep.outputs[0],1.3),.5),cb.inputs[0]);l.new(nmath('ADD',nmath('DIVIDE',sep.outputs[2],2.3),.5),cb.inputs[1])
def im(f,i='Linear'):
    q=n.new('ShaderNodeTexImage');q.image=bpy.data.images.load(f'{TEX}/{f}');q.image.colorspace_settings.name='Non-Color';q.interpolation=i;l.new(cb.outputs[0],q.inputs[0]);return q.outputs[0]
AF=n.new('ShaderNodeValue');PN=n.new('ShaderNodeValue');AF.outputs[0].default_value=0;PN.outputs[0].default_value=0
mk=nmath('MAXIMUM',nmath('MULTIPLY',im('full.png'),AF.outputs[0]),nmath('MULTIPLY',im('new.png'),nmath('LESS_THAN',im('order.png','Closest'),PN.outputs[0])))
mk=nmath('MULTIPLY',mk,nmath('LESS_THAN',sep.outputs[1],0))
nz=n.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=5;nz.inputs['Detail'].default_value=7;l.new(tc.outputs['Object'],nz.inputs[0]);cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.07,.10,.13,1);cr.color_ramp.elements[1].color=(.15,.2,.25,1);l.new(nz.outputs['Fac'],cr.inputs[0])
mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(mk,mx.inputs[0]);l.new(cr.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(.95,.93,.88,1);l.new(mx.outputs[2],b.inputs['Base Color']);bp=n.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.006;bp.inputs['Strength'].default_value=.6;bp.invert=True;l.new(mk,bp.inputs['Height']);l.new(bp.outputs[0],b.inputs['Normal'])
doorp.data.materials.clear();doorp.data.materials.append(md)
# room interior
B(-3.2,4.6,.2,4.2,-.1,0,'floor',room);B(-3.2,4.6,.2,4.2,2.9,3.0,'wall',room);B(-3.3,-3.2,.2,4.2,0,2.9,'wall',room);B(4.6,4.7,.2,4.2,0,2.9,'wall',room);B(-3.2,4.6,4.1,4.2,0,2.9,'wall',room)
for x in np.arange(-2.6,4.6,1.2):B(x-.05,x+.05,4.0,4.1,0,2.9,'metal',room)
for x in(-1.6,1.0,3.4):B(x-.5,x+.5,2.0,2.12,2.86,2.9,'lampw',room,0)
for x in(-.5,.5,1.0,3.9):B(x-.03,x+.03,.2,.24,2.4,2.9,'metal',room)
B(1.3,4.3,3.4,4.0,.74,.80,'shell',room)
for x in(1.4,4.2):B(x-.04,x+.04,3.5,3.9,0,.74,'metal',room)
B(2.05,3.35,3.78,3.84,1.02,1.80,'dark',room)
mc,n,l=nodemat('screen');n.clear();o=n.new('ShaderNodeOutputMaterial');em=n.new('ShaderNodeEmission');em.inputs[1].default_value=1.6;ti=n.new('ShaderNodeTexImage');tc=n.new('ShaderNodeTexCoord');l.new(tc.outputs['UV'],ti.inputs[0]);l.new(ti.outputs[0],em.inputs[0]);l.new(em.outputs[0],o.inputs[0]);ti.extension='EXTEND'
if os.path.exists(TEX+'/cam4.png'):ti.image=bpy.data.images.load(TEX+'/cam4.png')
sc=obj('scr',[(2.1,3.775,1.07),(3.3,3.775,1.07),(3.3,3.775,1.75),(2.1,3.775,1.75)],[(0,1,2,3)],mc,room,smooth=False);uv=sc.data.uv_layers.new()
for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))):uv.data[i].uv=c
for x,c in((1.62,'cyan'),(3.82,'green')):
    B(x-.28,x+.28,3.74,3.78,1.0,1.45,'dark',room)
    for i in range(7):w=rng.uniform(.08,.4);B(x-.22,x-.22+w,3.73,3.74,1.06+i*.05,1.075+i*.05,c,room,0)
B(2.3,3.1,3.42,3.62,.80,.825,'dark',room,.008);lathe([(.035,0),(.04,.1),(.036,.1),(.03,.01)],'orange',parent=room,loc=(3.6,3.5,.80),n=18)
for i,(x,y,s) in enumerate(((-2.7,.8,.55),(-2.6,.75,.35),(4.1,.7,.6),(-1.9,3.6,.7))):box(s,s,s,('paint','orange','shell','paint')[i],.03,parent=room,loc=(x,y,s/2+(.55 if i==1 else 0)))
for z in(.9,1.5):B(-3.2,-2.7,1.6,3.4,z,z+.04,'metal',room)
for i in range(6):
    lathe([(.07,0),(.09,.14)],'orange',parent=room,loc=(-2.95,1.8+i*.28,.94+(.6 if i%2 else 0)),n=14)
    for k in range(6):ell(.02,.05,.11,'plant',n=10,parent=room,loc=(-2.95+.04*math.cos(k),1.8+i*.28+.04*math.sin(k),1.15+(.6 if i%2 else 0)),rot=(.5*math.sin(k*2),.5*math.cos(k*2),k))
tube([(-3.1,4,2.6),(0,3.95,2.62),(2,3.97,2.55),(4.5,3.95,2.6)],.05,'foil',room);tube([(-3.1,3.9,2.45),(0,3.9,2.45),(4.5,3.9,2.45)],.03,'metal',room)
B(.8,1.35,.2,.26,.3,2.45,'dark',room);B(1.03,1.12,.26,.5,2.14,2.2,'metal',room)   # suit rack
# ---------- Earth, stars
me_,n,l=nodemat('earth');b=n['Principled BSDF'];tc=n.new('ShaderNodeTexCoord')
def no(s,d,dis=0):q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=d;q.inputs['Distortion'].default_value=dis;l.new(tc.outputs['Generated'],q.inputs[0]);return q.outputs['Fac']
def ramp(f,*e):
    q=n.new('ShaderNodeValToRGB');r=q.color_ramp
    while len(r.elements)<len(e):r.elements.new(.5)
    for a,(p,c) in zip(r.elements,e):a.position=p;a.color=(*c,1)
    l.new(f,q.inputs[0]);return q.outputs[0]
land=ramp(no(2.6,9),(.50,(.008,.05,.19)),(.53,(.05,.15,.05)),(.60,(.16,.14,.06)),(.72,(.3,.26,.17)));cl=ramp(no(3.4,10,1.2),(.5,(0,0,0)),(.68,(1,1,1)))
mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(cl,mx.inputs[0]);l.new(land,mx.inputs[6]);mx.inputs[7].default_value=(.85,.88,.92,1)
lw_=n.new('ShaderNodeLayerWeight');lw_.inputs[0].default_value=.35;m2=n.new('ShaderNodeMix');m2.data_type='RGBA';l.new(lw_.outputs['Facing'],m2.inputs[0]);l.new(mx.outputs[2],m2.inputs[6]);m2.inputs[7].default_value=(.15,.42,1,1);l.new(m2.outputs[2],b.inputs['Base Color']);l.new(m2.outputs[2],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.35;b.inputs['Roughness'].default_value=.6
earth=ell(1,1,1,me_,n=96);earth.scale=(62,)*3
w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;bg=n['Background'];tc=n.new('ShaderNodeTexCoord');vo=n.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=110;l.new(tc.outputs['Generated'],vo.inputs[0]);mr_=n.new('ShaderNodeMapRange');mr_.inputs[1].default_value=.0;mr_.inputs[2].default_value=.13;mr_.inputs[3].default_value=1;mr_.inputs[4].default_value=0;l.new(vo.outputs['Distance'],mr_.inputs[0])
sx=n.new('ShaderNodeSeparateColor');l.new(vo.outputs['Color'],sx.inputs[0]);pw=n.new('ShaderNodeMath');pw.operation='POWER';l.new(sx.outputs[0],pw.inputs[0]);pw.inputs[1].default_value=6;mu=n.new('ShaderNodeMath');mu.operation='MULTIPLY';l.new(mr_.outputs[0],mu.inputs[0]);l.new(pw.outputs[0],mu.inputs[1]);m3=n.new('ShaderNodeMath');m3.operation='MULTIPLY';l.new(mu.outputs[0],m3.inputs[0]);lp=n.new('ShaderNodeLightPath');l.new(lp.outputs['Is Camera Ray'],m3.inputs[1]);m4=n.new('ShaderNodeMath');m4.operation='MULTIPLY';m4.inputs[1].default_value=9;l.new(m3.outputs[0],m4.inputs[0]);l.new(m4.outputs[0],bg.inputs['Strength']);bg.inputs['Color'].default_value=(.9,.95,1,1)
# ---------- lights
def light(kind,**k):
    d=bpy.data.lights.new('L',kind);o=bpy.data.objects.new('L',d);COL.objects.link(o)
    for a,v in k.items():setattr(d,a,v)
    return o
LT=dict(sun=light('SUN',angle=.01),fill=light('SUN',angle=.6,color=(.45,.65,1)),lamp=light('AREA',size=.5,color=(1,.68,.38)),bcn=light('POINT',shadow_soft_size=.08,color=(1,.04,.02)),
 ceil=light('AREA',shape='RECTANGLE',size=5,size_y=1.5,color=(.7,.85,1)),mon=light('AREA',size=.9,color=(.35,.75,1)),alarm=light('POINT',shadow_soft_size=.15,color=(1,.03,.02)),key=light('AREA',size=.6),rim=light('AREA',size=.6),spot=light('SPOT',spot_size=.6,spot_blend=.5,shadow_soft_size=.03,color=(.9,.95,1)),face=light('POINT',shadow_soft_size=.06,color=(.75,.9,1)))
def aim(o,p,t,e=None,col=None):
    o.location=p;o.rotation_euler=(V(t)-V(p)).to_track_quat('-Z','Y').to_euler()
    if e is not None:o.data.energy=e
    if col:o.data.color=col
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));COL.objects.link(cam);S.camera=cam;cam.data.clip_end=3000;cam.data.clip_start=.02;cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
def setcam(p,t,lens=35,roll=0,shake=1,tm=0,f=None,fo=None):
    nx=lambda k,a:sum(math.sin(tm*w*a+k*7.3+w) for w in(1.1,2.3,3.7))/3
    p=V(p)+V((nx(1,1.3),nx(2,1.1),nx(3,1.5)))*.008*shake;t=V(t)+V((nx(4,1),nx(5,1.2),nx(6,.9)))*.010*shake
    cam.location=p;cam.rotation_euler=((t-p).to_track_quat('-Z','Y')@Euler((0,0,roll)).to_quaternion()).to_euler();cam.data.lens=lens;cam.data.dof.use_dof=f is not None
    if f:cam.data.dof.aperture_fstop=f;cam.data.dof.focus_distance=(V(fo if fo is not None else t)-p).length
A=Rig(True);HS=Rig(True,False);VG=Rig(False)
HS.pose((1.08,.47,.18),pi,0,head=(.35,0,0));show(HS.tool,False)
show(HS.hands[0,1],False);show(HS.hands[1,1],False)
HSall=[o for o in [HS.root]+kids(HS.root) if not hidden(o)]
parts=empty('parts');PA=[ell(1,1,1,'grain',n=8,parent=parts) for _ in range(140)]
def particles(mode=None,t=0,o=(0,0,0),n=140,g=1.62,sp=1,size=.006,m='grain',life=3,d=(0,0,0),cone=1):
    for i,p in enumerate(PA):
        hide(p,True)
        if not mode or i>=n:continue
        q=random.Random(i*31+5);a=q.uniform(0,2*pi);e=q.uniform(.15,1.2);v=sp*q.uniform(.3,1);age=t if mode=='burst' else (t+q.uniform(0,life))%life
        if age<0 or age>life:continue
        vel=V((math.cos(a)*math.cos(e)*cone,math.sin(a)*math.cos(e)*cone,math.sin(e)))*v+V(d)*v
        pos=V(o)+vel*age-V((0,0,.5*g*age*age))
        if mode=='burst' and pos.z<o[2]-.02:continue
        k=size*q.uniform(.4,1.3)*(1 if mode=='burst' else 1-age/life);p.location=pos;p.scale=(k,)*3;hide(p,False)
        if p.data.materials[0]!=M[m]:p.data.materials[0]=M[m]

hide(HS.o2,True);HSall=[o for o in HSall if o!=HS.o2];KC.clear()
