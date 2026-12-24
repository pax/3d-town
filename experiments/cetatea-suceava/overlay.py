"""The model from a solved camera, over its photo: overlay.py <view> <out.jpg> [share of the model, 0 to 1]. A small rasteriser for checks.
The result holds the reference picture: do not publish it."""
import os, sys, numpy as np, trimesh
from fit import project, REF
from measure import CAM
from points import VIEWS
from scipy.spatial.transform import Rotation as R
from PIL import Image
v=sys.argv[1]; k=2
ph=Image.open(REF+"/"+VIEWS[v][0]).convert("RGB"); wd,ht=ph.width*k,ph.height*k; ph=ph.resize((wd,ht))
sc=trimesh.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),"site/cetatea-suceava.glb"),process=False)
T=[];C=[]
for n,m in sc.geometry.items():
    t=m.vertices[m.faces]; t=np.stack([t[...,0],-t[...,2],t[...,1]],-1); c=m.visual.vertex_colors[m.faces[:,0],:3]/255.; c=np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055); T.append(t);C.append(c)
T=np.concatenate(T);C=np.concatenate(C); cam=CAM[v]; Rm=R.from_rotvec(cam[:3])
nr=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); nr/=np.maximum(np.linalg.norm(nr,axis=1),1e-9)[:,None]
sun=np.array([np.sin(np.radians(160))*.6,np.cos(np.radians(160))*.6,.8]); sun/=np.linalg.norm(sun)
C=C*(.55+.55*np.clip(nr@sun,0,1))[:,None]
front=((cam[3:6]-T[:,0])*nr).sum(1)>0
img=np.full((ht,wd,3),.8); zb=np.full((ht,wd),1e9)
P=Rm.apply(T.reshape(-1,3)-cam[3:6]).reshape(-1,3,3)
for i in np.where(front)[0]:
    p=P[i]
    if (p[:,2]<1).any(): continue
    q=(cam[6]*p[:,:2]/p[:,2:]+cam[7:9])*k
    x0,y0=np.maximum(np.floor(q.min(0)),0).astype(int); x1,y1=np.minimum(np.ceil(q.max(0)),[wd-1,ht-1]).astype(int)
    if x1<x0 or y1<y0: continue
    X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
    d=(q[1,1]-q[2,1])*(q[0,0]-q[2,0])+(q[2,0]-q[1,0])*(q[0,1]-q[2,1])
    if abs(d)<1e-9: continue
    a=((q[1,1]-q[2,1])*(X-q[2,0])+(q[2,0]-q[1,0])*(Y-q[2,1]))/d; b=((q[2,1]-q[0,1])*(X-q[2,0])+(q[0,0]-q[2,0])*(Y-q[2,1]))/d; c=1-a-b
    z=1/(a/p[0,2]+b/p[1,2]+c/p[2,2]); m=(a>=-1e-6)&(b>=-1e-6)&(c>=-1e-6)&(z<zb[y0:y1+1,x0:x1+1])
    zb[y0:y1+1,x0:x1+1][m]=z[m]; img[y0:y1+1,x0:x1+1][m]=C[i]
out=Image.fromarray((np.clip(img,0,1)*255).astype(np.uint8))
if len(sys.argv)>3: out=Image.blend(ph,out,float(sys.argv[3]))
out.save(sys.argv[2],quality=90)
