"""Solve the cameras of the owner's two photos (NW: tmp/images/biertan/7455*, ENE: decu6*) with the heights of the first model held fixed.
The residual is therefore an independent check of those heights. Then read new heights: Z(view, xy, y_px). Writes fit2.npz."""
import numpy as np, fit_cameras as f
from scipy.optimize import least_squares
N=None; ax=lambda x,z:(*f.ax(x),z); n=lambda k,x,y:f.near(k,x,y); c=f.C; BF=(19.0,36.8)
NW=[((*c("5782"),28.9),(481,163)),((*c("5782"),23.4),(481,238)),((*c("5782"),21.2),(479,270)),((*BF,20.2),(209,292)),((*BF,14.1),(212,373)),(ax(5.4,33.5),(512,185)),(ax(-12.4,33.5),(716,172)),
 (ax(18.8,25.4),(384,279)),((-13.3,12.6,23),(703,280)),((*c("5812"),10.1),(953,432)),((*n("5782",1,36),0),(432,N)),((*n("5782",-7,35),0),(510,N)),((*n("5813",-32,13),0),(860,N)),((*n("5813",-34,4),0),(903,N)),((*n("5813",-22,10),0),(780,N)),
 ((*n("5812",-34,-31),0),(912,N)),((*n("5812",-41,-31),0),(975,N))]
NE=[((*c("5800"),26.1),(241,243)),((*c("5827"),21.5),(571,310)),((*c("5782"),28.9),(887,195)),((*c("5782"),23.4),(887,272)),((*BF,20.2),(783,318)),((*BF,14.1),(783,410)),(ax(18.8,25.4),(353,256)),(ax(5.4,33.5),(458,143)),(ax(-12.4,33.5),(603,145)),
 ((-13.3,12.6,23),(749,290)),((8,1,35.4),(434,115)),((*n("5827",29,27),0),(571,N)),((*n("5827",29,21),0),(505,N)),((*n("5827",21,28),0),(637,N))]
def solve(P,q0):
    def r(q,full=False):
        out=[]
        for X,o in P:
            m=f.proj(np.r_[q,0],X)[0]; out+=[(m[k]-o[k]) if o[k] is not None else 0. for k in(0,1)]
        return np.array(out) if full else np.r_[np.array(out)/4,(q[1]-3)/12,(q[2]-5.3)/1.5]
    s=least_squares(r,q0,loss="soft_l1",x_scale=[10,10,.5,2,100,100],max_nfev=400); return np.r_[s.x,0],r(s.x,True).reshape(-1,2)
def Z(q,xy,y):
    from scipy.optimize import brentq
    return brentq(lambda h:f.proj(q,[*xy,h])[0][1]-y,-40,45)
if __name__=="__main__":
    out={}
    for nm,P,g in(("nw",NW,[320,8,4.8,7,560,500]),("ne",NE,[70,3,5.6,8,500,600])):
        q,r=min((solve(P,[g[0]+d,*g[1:]]) for d in(-20,0,20)),key=lambda s:np.abs(s[1]).sum()); out[nm]=q
        k=[i for i,(X,o) in enumerate(P) if o[1] is not None]; print(nm,"az %.1f el %.1f dist %.0f  %.2f px/m  height rms %.2f m, side rms %.2f m"%(q[0],q[1],np.exp(q[2]),q[3],np.sqrt((r[k,1]**2).mean())/q[3],np.sqrt((r[:,0]**2).mean())/q[3])); print(np.round(r).astype(int).tolist())
    np.savez(f.S+"/fit2.npz",**out); q=out["nw"]; e=out["ne"]
    W=f.W; p=lambda k,i:tuple(W[k][i][:2])
    print("5816",W["5816"].tolist(),"\n5774",W["5774"].tolist(),"\n5775",W["5775"].tolist(),"\n5778",W["5778"].tolist(),"\n5810",W["5810"].tolist(),"\n5829",W["5829"].tolist(),W["5790"].tolist(),"\n5824",W["5824"].tolist())
    for t,v,xy,y in[("T1 foot NW corner",q,n("5782",-7,35),606),("town hall top NW",q,n("5813",-32,13),463),("town hall top SW",q,n("5813",-34,4),462),("town hall top NE",q,n("5813",-22,10),508),("town hall wall foot",q,n("5813",-32,13),600),
      ("T6 eave",q,n("5812",-41,-31),510),("wall top at T6",q,n("5812",-41,-31),575),("mid wall N end top",q,W["5816"][0],690),("mid wall S end top",q,W["5816"][-1],560),("belfry eave",q,(15,38),437),("belfry skirt eave",q,(14.6,38),548),("belfry gallery floor",q,(15.5,38),462),
      ("ring wall top N",q,(8,44),560),("ring wall foot N",q,(8,44),612),("ring top at T1",q,(-5,30),572),("choir turret eave",e,(9,10),480),("choir turret top",e,(9,10),440),("ring wall top NE",e,(29.5,16),612),("ring foot NE",e,(29.5,10),690),("ring top N",e,(21.5,38),628),("ring foot N",e,(21.5,38),675),("T2 foot",e,n("5827",29,27),700),("T4 foot",e,c("5800"),590),("bastion eave",e,(27,-10),580),("bastion ridge",e,(24,-12),528),("stair roof top",q,(3.5,39.5),562),("stair roof bottom",q,(-13,63),712)]: print("%-22s %6.1f"%(t,Z(v,xy[:2],y)))
