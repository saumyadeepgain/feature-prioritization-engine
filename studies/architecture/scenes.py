"""Generate original interpretive massing and lighting studies. Blender 4.3+.
blender -b --factory-startup -t 5 -P scenes.py -- forest steel school urban concourse
"""
import bpy, sys, random, os, math
from math import pi, sin, cos, atan2
from mathutils import Vector as V
from pathlib import Path
dest=Path(__file__).resolve().parents[2]/'web'/'architecture'/'assets'
dest.mkdir(exist_ok=True,parents=True)
clay='e3dccd';white='f6f3ea';dark='2d3a41';glass='497078';rust='b94b26';orange='ed6032';wood='ab6b3b';sand='d5b389';teal='699890'
mats={}
def rgb(s):return [pow(int(s[i:i+2],16)/255,2.2) for i in (0,2,4)]
def block(c,pts,faces):
    p,f=mats.setdefault(c,([],[]))
    n=len(p);p.extend(pts); f.extend([tuple(n+i for i in a) for a in faces])
def box(x,y,z,w,d,h,c,angle=0):
    # bottom elevation z
    pts=[(x+a*w/2*cos(angle)-b*d/2*sin(angle),y+a*w/2*sin(angle)+b*d/2*cos(angle),z+v*h) for v in (0,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    block(c,pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
def bar(a,b,r,c,sides=8,r2=None):
    u=(V(b)-V(a)).normalized()
    n=u.orthogonal().normalized();v=u.cross(n)
    pts=[V(origin)+(n*cos(i*2*pi/sides)+v*sin(i*2*pi/sides))*R for origin,R in [(a,r),(b,r2 or r)] for i in range(sides)]
    block(c,pts,[[i,(i+1)%sides,(i+1)%sides+sides,i+sides] for i in range(sides)]+[list(range(sides))[::-1],list(range(sides,2*sides))])
def crown(x,y,z,r,c,depth=1):
    n=9
    pts=[]
    for j in range(6):
        a=pi*(j/5-.5)
        for i in range(n):
            b=2*pi*(i+j*.5)/n
            size=r*uniform(.85,1.15)
            pts.append((x+size*cos(a)*cos(b),y+size*cos(a)*sin(b),z+size*sin(a)*depth))
    block(c,pts,[[j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i] for j in range(5) for i in range(n)])
def tree(x,y,r=1):
    bar((x,y,0),(x,y,2.4*r),.09*r,wood)
    crown(x,y,2.5*r,r,choice(['85936c','b5b481','a3aa78','6b8465']),1.1)
def light(pos,kind,power,col='fff3db',size=2,target=(0,0,0)):
    d=bpy.data.lights.new(kind,kind)
    d.energy=power;d.color=rgb(col)
    if kind=='AREA':d.shape='DISK';d.size=size
    if kind=='SUN':d.angle=.08
    obj=bpy.data.objects.new(kind,d)
    scene.collection.objects.link(obj)
    obj.location=pos;obj.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
def init(night=False):
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats.clear();random.seed(97)
    scene=bpy.context.scene
    scene.render.engine='CYCLES';scene.cycles.samples=int(os.getenv('SAMPLES',12))
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=5
    scene.world=bpy.data.worlds.new('Sky');scene.world.use_nodes=True
    sky=scene.world.node_tree.nodes['Background']
    sky.inputs[0].default_value=(*rgb('7192bc' if night else 'dfe9fa'),1)
    sky.inputs[1].default_value=.65 if night else .78
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.45
    light((-45,-32,38),'SUN',1.7 if night else 4.4,'96b0da' if night else 'ffe5c4')
    scene.render.resolution_x=int(os.getenv('RES',1440));scene.render.resolution_y=int(scene.render.resolution_x*.56)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='WEBP';scene.render.image_settings.quality=90 if "steel" in sys.argv else 83
    scene.render.image_settings.color_mode='RGB'
def create():
    for col,(p,f) in mats.items():
        m=bpy.data.meshes.new(col);m.from_pydata(p,[],f);m.update()
        obj=bpy.data.objects.new(col,m);scene.collection.objects.link(obj)
        material=bpy.data.materials.new(col);material.use_nodes=True
        sh=material.node_tree.nodes['Principled BSDF']
        sh.inputs['Base Color'].default_value=(*rgb(col),1)
        if col==glass: sh.inputs['Metallic'].default_value=.42;sh.inputs['Roughness'].default_value=.18
        if col=='ffcb78':
            sh.inputs['Emission Color'].default_value=(*rgb(col),1)
            sh.inputs['Emission Strength'].default_value=2.4
        m.materials.append(material)
def shoot(key,eye,target,width=0,lens=43):
    cam=bpy.data.cameras.new(key);cam.lens=lens
    if width:cam.type='ORTHO';cam.ortho_scale=width
    obj=bpy.data.objects.new('View',cam)
    scene.collection.objects.link(obj);scene.camera=obj
    obj.location=eye;obj.rotation_euler=(V(target)-V(eye)).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(dest/(key+'.webp'))
    bpy.ops.render.render(write_still=True)
uniform=random.uniform;choice=random.choice
def forest():
    init(True)
    box(0,0,-.35,230,230,.35,'354943')
    for i in range(430):
        x,y=uniform(-40,40),uniform(-14,42)
        if abs(x)<9 and abs(y)<6 or -10<x<15 and y<0:continue
        z=uniform(12,25);r=uniform(.08,.27);dx=uniform(-1.4,1.4)
        bar((x,y,0),(x+dx,y,z),r,'d0cbbf',9,r*.25)
        for j in range(28):
            zh=uniform(0,z*.58)
            bar((x+dx*zh/z,y,zh),(x+dx*zh/z,y,zh+uniform(.025,.12)),r*(1-zh/z*.70),'464948',8)
        for j in range(5):
            zh=uniform(.4,.85)*z;tx=x+uniform(-2,2);ty=y+uniform(-2,2)
            bar((x+dx*zh/z,y,zh),(tx,ty,zh+2),r*.33,'8a8e90',6,.016)
            crown(tx,ty,zh+2,uniform(1.3,2.1),choice(['374e49','1e3836','335341','4e5e4e']),1.5)
    for i in range(3400):
        x=uniform(-18,18);y=uniform(-17,14)
        if abs(x)<7.5 and abs(y)<4: continue
        crown(x,y,0,uniform(.06,.53),choice(['2b4339','2f4037','465a4d','454743','1e3433']),uniform(.3,1.3))
    for i in range(5):
        for y in [-3,3]:
            x=-6+i*3
            box(x,y,0,.21,.21,5,wood)
            if y<0:box(x,0,1.25,.16,8.55,.22,wood)
    for y in [-3,3]:box(0,y,1.05,14,.22,.24,wood)
    for j in range(62):box(0,-4.27+j*.14,1.47,14.2,.133,.11,choice([wood,'b4784c','c49161']))
    box(0,0,4.83,14.6,9.1,.15,wood);box(0,0,4.98,14.7,9.2,.21,'30353a')
    for i in range(105):box(-7.2+i*.138,0,4.74,.055,9,.11,sand)
    for x,y in [(-6,-7),(-5.85,-8.2),(9,-7.8),(10,-5.8),(-8,-10),(8,-13),(14,-6)]:
        bar((x,y,0),(x+.5,y,15),.15,'d0cbbf',12,.08)
        for j in range(35):
            z=uniform(.2,8)
            bar((x+.5*z/15,y,z),(x+.5*z/15,y,z+uniform(.025,.11)),.151-.0044*z,'45434a',12)
    box(0,3.14,1.55,12,.14,3.3,'c38250')
    for x in [-4.5,1.5]:
        box(x,1.45,1.55,.15,3.6,3.3,'c38250')
        box(x+1.15,3,1.72,1.6,.06,2.75,'ffcb78')
    for i in range(25):
        box(-6+.5*i,-3,1.54,.034,.065,3.2,dark)
    for i in range(13):box(6,-3+.5*i,1.55,.054,.035,3.2,dark)
    for i in range(32):box(-5.98+i*.14,-3.16,1.55,.082,.1,3.25,wood)
    for i in range(6):box(3,-4.6-.31*i,1.2-.24*i,2,.32,.16,wood)
    for x in [-3,0,3,5]:
        bar((x,0,4.7),(x,0,3.5),.02,dark)
        bar((x,0,3.55),(x,0,3.85),.25,'ffcb78',24,.06)
        light((x,-.5,4.4),'AREA',225,'ffc884',2,(x,-.2,1.5))
    for x in [3,-1]:
        box(x,-.9,2.18,2,1,.12,sand)
        for p in [-.8,.8]:
            for t in [-.4,.4]:box(x+p,-.9+t,1.58,.07,.07,.65,wood)
    for i in range(10):
        x=1.76+.43*i
        box(x,1.9,1.57,.38,.67,.84,'88553a')
    box(3.7,1.9,2.41,4.5,.75,.08,sand)
    light((4,-3.1,4.54),'AREA',90,'ffae5f',6,(4,-4,1))
    create()
    shoot('forest',(12,-20,4.2),(0,0,3.1),lens=42)
    shoot('forest-detail',(7,-7.7,2.4),(1.8,-2.7,3),lens=37)
if "--" in sys.argv and "forest" in sys.argv:forest()
def steel():
    init()
    box(0,0,-.33,500,500,.3,clay)
    for i in range(30):
        for j in range(20): box(i*1.5-22,j*1.5-14,-.04,1.48,1.48,.07,white)
    for i in range(15):
        tree(uniform(-23,23),uniform(13,20),uniform(1.2,2.5))
    for x in [-10,-5,0,5,10]:
        for y in [-6,0,6]:
            if x==y==0:continue
            bar((x,y,0),(x,y,2),.20,dark)
            for a in (-1,1):
                for b in (-1,1):bar((x,y,1.65),(x+1.9*a,y+1.7*b,4),.105,dark)
    for z in range(2):
        for i in range(5):
            for j in range(3):
                if i in [1,2,3] and j==1 or z and (i,j) in [(0,0),(3,0),(2,0),(4,2)]: continue
                x,y,h=5*(i-2),6*(j-1),4+3.7*z
                box(x,y,h,5,6,.22,dark)
                box(x,y,h+.24,4.82,5.7,3.25,glass)
                box(x,y,h+3.5,5,6,.2,dark)
                for a in [-1,1]:
                    for b in [-1,1]:
                        box(x+a*2.43,y+b*2.93,h,.12,.12,3.7,dark)
                        bar((x-a*2.4,y+b*3,h+.13),(x+a*2.4,y+b*3,h+3.6),.026,white)
                        bar((x-a*2.5,y+b*2.9,h+.13),(x-a*2.5,y-b*2.9,h+3.6),.026,white)
                if j==0:
                    for a in range(32):
                        xx=x-2.42+a*.155
                        for b in range(14):
                            hole=(.46+.45*sin(1.1*xx+sin(b*.35)+z*3))
                            box(xx,y-3.13,h+.25+b*.235,.154,.073,.05+.174*hole,rust)
                if i==4:
                    for b in range(29):
                        box(x+2.6,y-2.9+b*.207,h+.2,.15,.065,3.34,'9c4227',.13*sin(b/2))
                if z==1:
                    for a in range(14): crown(x-2+a*.31,y-2.72,h+3.8,.33,'728452')
    for j in range(23):box(-4,-13+.29*j,.03+j*.174,3,.31,.17,wood)
    for j in range(22):box(2,-1-.28*j,4+.168*j,2,.29,.17,wood)
    box(0,-5,7.72,10,3,.12,sand)
    for j in range(27):
        box(-4.7+.36*j,-9,7.7,.034,.034,1,dark)
    box(0,-9,8.64,10,.06,.06,dark)
    create()
    shoot('steel',(27,-47,20),(0,0,4.5),lens=50)
def school():
    init()
    box(0,0,-.5,420,420,.5,sand)
    for i in range(50):
        x=uniform(-47,47);y=uniform(17,42)
        tree(x,y,uniform(1.2,3.2))
    for i in range(3):
        for j in range(2):
            x,y=23*(i-1),24*j-12
            if (i,j)==(1,0):continue
            box(x,y,0,20,13,.38,white)
            h=4 if i or not j else 8
            box(x,y,.38,17,8.8,h,'eadbc0')
            for z in range(h//4):
                for a in range(6):
                    for b in (-1,1):
                        box(x-7.25+a*2.86,y+b*4.44,z*4+1.2,2.27,.12,2.3,glass)
                        box(x-7.25+a*2.86,y+b*4.5,z*4+1.2,.04,.13,2.3,dark)
            for k in range(7):
                for s in [-1,1]:bar((x-9+k*3,y+5.7*s,.38),(x-9+k*3,y+5.7*s,h+1.5),.115,wood)
            def pt(k):
                return (x-10+k/4, h+1.25+.7*cos(pi*k/20))
            for k in range(80):
                x1,z1=pt(k);x2,z2=pt(k+1)
                for dy in [-6.64,6.64]:bar((x1,y+dy,z1),(x2,y+dy,z2),.088,wood)
                block(white,[(x1,y-6.7,z1),(x2,y-6.7,z2),(x2,y+6.7,z2),(x1,y+6.7,z1)],[(0,1,2,3)])
                if k%2==0:bar((x1,y-6.7,z1+.03),(x1,y+6.7,z1+.03),.025,sand)
    for i in (-1,1):
        box(0,5.12*i,0,63,2.5,.26,clay)
        for j in range(14):
            x=-29+j*4.5
            bar((x,5.12*i,0),(x,5.12*i,3.6),.08,wood)
        for j in range(200): box(-31+j*.31,5.12*i,3.52,.17,2.65,.23,wood)
        for j in range(4):tree(i*(6+j*7),0,uniform(1.55,2.45))
    bar((0,-13,0),(0,-13,.3),5.8,white,48)
    for i in range(28):
        x,y=4.6*cos(i*pi/14),4.6*sin(i*pi/14)
        bar((x,y-13,.3),(x,y-13,4),.1,wood)
    bar((0,-13,4),(0,-13,6),6.5,'c07c49',48,.35)
    for x in [-33,-29,14,38]: tree(x,-22,2.6)
    create()
    shoot('school',(49,-72,39),(0,-1,1.8),lens=39)
def urban():
    init()
    box(0,0,-2,1500,1500,1.85,clay)
    for x in range(-420,420,40):
        for y in range(-400,400,48):
            if abs(x)<205 and abs(y)<166:continue
            if uniform(0,1)>.85:continue
            box(x,y,-.1,uniform(16,34),uniform(18,37),uniform(6,23),clay)
    for x in range(-197,201,8):
        for y in [-140,-114,12,124]:tree(x,y,uniform(1.3,2.7))
    for y in [-127,0,135]:
        box(0,y,0,415,13,.19,'a5aba4')
        for x in range(-190,201,11):box(x,y,.2,6,.28,.1,white)
    for x in [-190,24,186]:box(x,0,0,13,273,.21,'a5aba4')
    for i in range(5):
        for j in range(2):
            x,y=-163+38*i,45+j*52
            z=int(uniform(8,19));box(x,y,0,32,31,z*3.5,white)
            for a in range(z):
                box(x,y,3.5*a+1,32.2,31.2,2,teal)
                box(x,y,3.5*a,33.2,32,.7,white)
            for a in range(8):box(x-15+a*4,y-15.7,0,.52,1,z*3.5,white)
            box(x,y,3.5*z,22,23,.8,'a4b280')
            box(x-5,y,3.5*z,6,13,3,white)
    for j in range(4):
        x=57+j*32;box(x,78,0,29,71,11,white)
        for a in range(7):box(x,50+a*9,11,25,1,.35,teal)
    for i in range(3):
        x=-128+i*48
        for j in range(3):
            z=6*j;box(x,-60,z,49,77-j*8,5.7,glass)
            box(x,-60,z+5.7,50,79-j*8,.65,white)
        box(x,-60,18.5,48,58,.3,'acb385')
        box(x,-60,18.8,22,24,.3,teal)
    for j in range(56):box(-152+j*2.55,-100+3.8*sin(j*.4),0,.6,1.3,16,white)
    for j in range(13):
        box(-114,-119+j*1.55,.26+j*.6,49,1.56,.64,white)
    def loop(i,a,b,z):return (99+a*cos(i*pi/64),-62+b*sin(i*pi/64),z)
    for i in range(128):
        for a,b,z,q,r,h,col in [(70,51,0,77,57,26,white),(77,57,26,58,40,28,white),(58,40,28,49,30,3,clay)]:
            block(col,[loop(i,a,b,z),loop(i+1,a,b,z),loop(i+1,q,r,h),loop(i,q,r,h)],[(0,1,2,3)])
        bar(loop(i,70,51,0),loop(i+2,77,57,26),.31,teal)
        bar(loop(i,77,57,26),loop(i,58,40,28),.21,sand)
    box(99,-62,1,75,37,.3,'839868')
    def ribbon(t):return (-179+230*t,-83-25*sin(t*pi*1.26),8.1)
    for i in range(88):
        p,q=ribbon(i/88),ribbon((i+1)/88)
        pts=[(x,y+d,z) for z in (7.4,8.7) for (x,y,_),d in [(p,-5),(q,-5),(q,5),(p,5)]]
        block(orange,pts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6)])
        for d in [-5,5]:bar((p[0],p[1]+d,9.2),(q[0],q[1]+d,9.2),.65,orange)
        if i%5==0:bar((p[0],p[1],0),p,1.1,white)
    create()
    if 'urban' in sys.argv:shoot('urban',(240,-490,420),(0,0,16),532)
    if 'concourse' in sys.argv:shoot('concourse',(-49,-225,52),(4,-72,12),lens=35)
if 'steel' in sys.argv:steel()
if 'school' in sys.argv:school()
if 'urban' in sys.argv or 'concourse' in sys.argv:urban()
