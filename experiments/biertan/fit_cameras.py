"""Solve the cameras of the reference photo and of the two drawings against the OSM footprints, with one free vertical stretch for each drawing. Writes fit.npz."""
import json,os,numpy as np
from scipy.optimize import least_squares
from shapely import Polygon
S=os.path.dirname(os.path.abspath(__file__)); W={w["id"][-4:]:np.array(w["pts"]) for w in json.load(open(S+"/osm.json"))["ways"]}
C=lambda k:tuple(Polygon(W[k]).centroid.coords[0]); near=lambda k,x,y:tuple(W[k][np.argmin(((W[k]-[x,y])**2).sum(1))])
ax=lambda x:(x,-1.5+.094*(x+18.7)); N=None
T1,T2,T4,T6="5782","5827","5800","5812"
# height name, xy (or name of a free position), bird, elevation, photo
O=[("t1_apex",C(T1),(178,152),(596,312),(862,230)),("t2_apex",C(T2),(128,87),(608,338),(930,298)),("t4_apex",C(T4),(318,65),(460,327),(233,240)),
("t6_apex",C(T6),(425,143),(414,383),(45,440)),("g7_apex",C("5817"),(483,109),(343,463),N),("bf_apex","bf",(113,150),(633,341),(1026,316)),
("t1_g",near(T1,-7,35),(180,281),N,N),("t1_g",near(T1,1,36),(161,N),N,N),("t1_g",near(T1,-6,28),(194,N),N,N),
("t2_gi",near(T2,21,28),(127,203),N,N),("t2_gi",near(T2,21,22),(145,194),N,N),
("t2_go",near(T2,29,21),N,N,(905,N)),("t2_go",near(T2,21,22),N,(601,N),(876,N)),("t2_go",near(T2,29,27),N,(622,433),(980,595)),
("t4_gi",near(T4,-5,-23),(321,162),N,N),("t4_gi",near(T4,2,-22),(304,N),(473,N),(290,N)),("t4_gi",near(T4,-4,-30),(336,N),(446,N),(178,N)),("t4_gi",near(T4,3,-30),N,(454,N),(214,N)),
("t6_g",near(T6,-41,-31),(420,245),N,N),("t6_g",near(T6,-42,-38),(442,238),N,N),
("ch_g",near("5811",-20,11),(264,256),N,N),("ch_g",near("5811",-18,-14),(320,210),N,N),
("ch_e",near("5811",-20,11),(264,206),N,N),("ch_e",near("5811",-18,-14),(320,160),(486,365),(345,373)),("ch_e",near("5811",10,-11),N,(505,366),(437,367)),
("cc_e",near("5811",21,-6),N,N,(575,377)),("cc_e",near("5811",25,-1),N,(547,366),(635,377)),("cc_e",near("5811",25,5.5),N,(562,364),(698,377)),
("ch_g",near("5811",25,-1),N,(N,420),(N,566)),("ch_g",near("5811",-18,-14),N,N,(N,546)),
("nr","rW",(279,120),(504,304),(471,173)),("nr","rE",(230,79),(533,304),(563,154)),("cr","cE",(198,75),(547,328),(636,244)),
("th_e",near("5813",-32,13),(292,257),N,N),("th_e",near("5813",-34,4.5),(321,243),N,N)]
names=sorted({o[0] for o in O}); ix={n:i for i,n in enumerate(names)}; nh=len(names); F=21+nh
def pos(k,q):
    if k=="bf": return q[F],q[F+1]
    return ax(q[F+2+("rW","rE","cE").index(k)])
def cam(p):
    a,e,ro=np.radians(p[0]),np.radians(p[1]),0
    b=np.array([np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)]); r=np.array([-np.cos(a),np.sin(a),0.]); u=np.cross(r,-b); return b,r,u
def proj(p,X):
    b,r,u=cam(p); D=np.exp(p[2]); d=np.atleast_2d(np.asarray(X,float))*[1,1,np.exp(p[6])]; k=p[3]*D/(D-d@b)
    return np.c_[p[4]+k*(d@r),p[5]-k*(d@u)]
if __name__=="__main__":
    sg=(3.,3.,4.)
    def res(q,full=False):
        out=[];tag=[]
        for n,xy,*V in O:
            X=[*(pos(xy,q) if isinstance(xy,str) else xy),q[21+ix[n]]]
            for v,o in enumerate(V):
                if o is None: continue
                m=proj(q[7*v:7*v+7],X)[0]
                for k in(0,1):
                    if o[k] is not None: out.append((m[k]-o[k])/(1 if full else sg[v])); tag.append((n,"BEP"[v]+"xy"[k]))
        if full: return np.array(out),tag
        h=q[21:21+nh]
        return np.r_[out,h[ix["ch_g"]]/.05,q[20]/.001,q[6]/.5,q[13]/.5,(q[F]-15)/6,(q[F+1]-34)/6,q[8]/4,(q[15]-2)/5,(q[9]-6)/1,(q[16]-5.7)/.7,(q[2]-7)/1.5,(h-15)/60]
    q0=np.r_[312,45,7,3.4,250,195,0, 112,2,6,2.6,524,430,0, 112,3,5.7,6.5,430,560,0, [25 if "apex" in n or n in("nr","cr") else 5 for n in names],15,34,-11,5,20]
    s=least_squares(res,q0,loss="soft_l1",x_scale=np.r_[np.tile([10,10,.5,.5,30,30,.3],3),np.full(nh,5),5,5,5,5,5],max_nfev=300)
    q=s.x; r,t=res(q,True); print("cost",round(s.cost,1),s.message[:40])
    cov=np.linalg.pinv(s.jac.T@s.jac); sd=np.sqrt(np.diag(cov))*max(1,np.sqrt(2*s.cost/max(1,len(r)-len(q))))
    for v,n in enumerate(("bird","elevation","photo")):
        c=q[7*v:7*v+7]; print("%-9s az %.1f el %.1f dist %.0f m %.2f px/m vertical stretch %.2f±%.2f  rms %.1f px"%(n,c[0],c[1],np.exp(c[2]),c[3],np.exp(c[6]),np.exp(c[6])*sd[7*v+6],np.sqrt(np.mean([x*x for x,g in zip(r,t) if g[1][0]=="BEP"[v]]))))
    for n in names: print("  %-8s %5.1f ±%.1f "%(n,q[21+ix[n]],sd[21+ix[n]])," ".join("%s%+.0f"%(g[1],x) for x,g in zip(r,t) if g[0]==n))
    print("bf",q[F:F+2].round(1),"ridge W,E, choir E",q[F+2:].round(1)); np.savez(S+"/fit.npz",q=q,names=names)
