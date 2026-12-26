import mitsuba as mi,numpy as np,sys
var='llvm_ad_rgb' if 0 else 'scalar_rgb'; mi.set_variant(var)
from mitsuba import ScalarTransform4f as T
theme,seed,out=sys.argv[1],int(sys.argv[2]),sys.argv[3]
W,H,spp=[int(v) for v in sys.argv[4:7]]
C={'krem':dict(wall=(.74,.66,.56),sofa=(.80,.74,.65),p1=(.55,.33,.2),p2=(.82,.8,.75),cur=(.9,.86,.8),sun=(9.5,7.8,5.8)),
   'kesh':dict(wall=(.30,.33,.30),sofa=(.70,.60,.48),p1=(.70,.42,.14),p2=(.80,.76,.68),cur=(.5,.45,.38),sun=(1.6,1.9,2.9))}[theme]
def rbox(name,c,s,e=.28,n=56,rot=None,puff=0):
    # дөңгеленген қорап (суперэллипсоид)
    u=np.linspace(-np.pi/2,np.pi/2,n);v=np.linspace(-np.pi,np.pi,2*n,endpoint=False)
    f=lambda w,m:np.sign(w)*np.abs(w)**m
    U,V=np.meshgrid(u,v,indexing='ij')
    P=np.stack([f(np.cos(U),e)*f(np.cos(V),e),f(np.sin(U),e),f(np.cos(U),e)*f(np.sin(V),e)],-1).reshape(-1,3)
    if puff:P*=(1+puff*(1-np.abs(P).max(1,keepdims=True)*0-.5*(P**2).sum(1,keepdims=True)/3*1.4))
    P=P*np.array(s)/2
    if rot:
        a,b=np.radians(rot[0]),np.radians(rot[1])
        P=P@np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])@np.array([[1,0,0],[0,np.cos(b),np.sin(b)],[0,-np.sin(b),np.cos(b)]])
    P=P+np.array(c);m=2*n;F=[]
    for i in range(n-1):
        for j in range(m):
            a,b,c1,d=i*m+j,i*m+(j+1)%m,(i+1)*m+j,(i+1)*m+(j+1)%m;F+=[[a,c1,b],[b,c1,d]]
    fn=f'{name}_{theme}_{seed}.ply'
    with open(fn,'w') as h:
        h.write(f'ply\nformat ascii 1.0\nelement vertex {len(P)}\nproperty float x\nproperty float y\nproperty float z\nelement face {len(F)}\nproperty list uchar int vertex_indices\nend_header\n')
        np.savetxt(h,P,'%.5f');np.savetxt(h,np.array([[3]+f for f in F]),'%d')
    return fn
D=lambda c:dict(type='twosided',b=dict(type='diffuse',reflectance=dict(type='rgb',value=list(c))))
sc=dict(type='scene',integrator=dict(type='path',max_depth=7),
 sensor=dict(type='thinlens',fov=60,fov_axis='y',aperture_radius=.017,focus_distance=1.75,to_world=T().look_at([0,1.28,3.1],[0,1.12,0],[0,1,0]),
  film=dict(type='hdrfilm',width=W,height=H,rfilter=dict(type='gaussian')),sampler=dict(type='independent',sample_count=spp,seed=seed)))
def box(n,c,s,b):sc[n]=dict(type='cube',to_world=T().translate(list(c)).scale([x/2 for x in s]),bsdf=b)
def rb(n,c,s,col,**k):sc[n]=dict(type='ply',filename=rbox(n,c,s,**k),bsdf=D(col))
box('wall',(0,1.5,-1.05),(7,3.4,.1),D(C['wall']));box('floor',(0,-.05,2),(7,.1,6),D((.42,.29,.19)));box('ceil',(0,3.05,2),(7,.1,6),D((.85,.83,.8)))
box('wr',(2.6,1.5,2),(.1,3.4,6),D(C['wall']));box('back',(0,1.5,4.6),(7,3.4,.1),D((.75,.7,.64)))
# сол жақ қабырға – терезе
box('wl1',(-2.3,.35,1),(.1,.9,5),D(C['wall']));box('wl2',(-2.3,2.85,1),(.1,.5,5),D(C['wall']));box('wl3',(-2.3,1.6,2.9),(.1,2.4,2),D(C['wall']))
# қабырғадағы рамкалар
mold=tuple(min(1,x*1.1) for x in C['wall'])
for i,x in enumerate((-1.02,0,1.02)):
    for j,(cx,cy,sx,sy) in enumerate(((x,2.62,.82,.03),(x,1.02,.82,.03),(x-.41,1.82,.03,1.63),(x+.41,1.82,.03,1.63))):box(f'm{i}{j}',(cx,cy,-.99),(sx,sy,.035),D(mold))
# диван
s=C['sofa'];rb('base',(0,.27,.15),(2.3,.34,.95),s,e=.18)
for i,x in enumerate((-.52,.52)):rb(f'seat{i}',(x,.5,.22),(1.03,.24,.85),s,e=.3);rb(f'bk{i}',(x,.87,-.2),(1.04,.66,.3),s,e=.36,rot=(0,-9))
for i,x in enumerate((-1.17,1.17)):rb(f'arm{i}',(x,.5,.15),(.26,.62,.98),s,e=.35)
rb('p1',(-.74,.86,.06),(.46,.46,.2),C['p1'],e=.55,rot=(12,-14));rb('p2',(.78,.86,.06),(.48,.48,.2),C['p2'],e=.55,rot=(-10,-14));rb('p3',(.5,.8,.17),(.38,.34,.17),C['p1'],e=.55,rot=(8,-14))
# еден шамы
gold=dict(type='roughconductor',material='Au',alpha=.25)
sc['pole']=dict(type='cylinder',p0=[.98,0,-.6],p1=[.98,1.8,-.6],radius=.013,bsdf=gold)
sc['shade']=dict(type='cylinder',p0=[.98,1.66,-.6],p1=[.98,1.98,-.6],radius=.19,bsdf=D((.9,.8,.62)),emitter=dict(type='area',radiance=dict(type='rgb',value=[5.5,3.5,1.8])))
# өсімдік
rb('pot',(-1.0,.35,-.65),(.36,.6,.36),(.78,.74,.68),e=.5);r=np.random.default_rng(5)
for i in range(70):
    a=r.uniform(0,2*np.pi);h=r.uniform(1.0,2.0);d=r.uniform(.05,.36)
    sc[f'lf{i}']=dict(type='disk',to_world=T().translate([-.95+d*np.cos(a),h,-.65+.6*d*np.sin(a)]).rotate([0,1,0],float(np.degrees(a))).rotate([0,0,1],float(r.uniform(-60,60))).rotate([1,0,0],float(r.uniform(-50,50))).scale([.055,.15,1]),bsdf=D((.10+.08*r.random(),.24+.1*r.random(),.10)))
    if i<9:sc[f'st{i}']=dict(type='cylinder',p0=[-1.0,.6,-.65],p1=[-.95+d*np.cos(a),h,-.65+.6*d*np.sin(a)],radius=.007,bsdf=D((.2,.2,.1)))
# сурет

sc['sun']=dict(type='rectangle',to_world=T().translate([-2.55,1.65,.7]).rotate([0,1,0],90).scale([1.5,1.0,1]),emitter=dict(type='area',radiance=dict(type='rgb',value=list(C['sun']))))
sc['fill']=dict(type='rectangle',to_world=T().translate([.6,2.95,2.3]).rotate([1,0,0],90).scale([1,.8,1]),emitter=dict(type='area',radiance=dict(type='rgb',value=[1.5,1.3,1.1] if theme=='krem' else [1.5,1.15,.8])))
im=np.array(mi.render(mi.load_dict(sc)));np.save(out,im)
