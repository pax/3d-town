// Loads the second model, the trees and (optionally) small figures. Every mesh has flat normals and a colour whose alpha gives the surface kind.
import * as T from 'three';import{GLTFLoader}from'./vendor/GLTFLoader.js';
const rnd=s=>()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const K=k=>1-20*k/255;
function part(g,c,k,m){g=g.index?g.toNonIndexed():g;if(m)g.applyMatrix4(m);const n=g.attributes.position.count,a=new Float32Array(n*4),C=new T.Color(c);for(let i=0;i<n;i++)a.set([C.r,C.g,C.b,K(k)],i*4);g.setAttribute('color',new T.BufferAttribute(a,4));g.deleteAttribute('uv');return g}
function merge(gs,flat){const o=new T.BufferGeometry;for(const[k,n]of[['position',3],['normal',3],['color',4]]){const L=gs.reduce((s,g)=>s+g.attributes[k].array.length,0),a=new Float32Array(L);let p=0;for(const g of gs){a.set(g.attributes[k].array,p);p+=g.attributes[k].array.length}o.setAttribute(k,new T.BufferAttribute(a,n))}if(flat)o.computeVertexNormals();else{const c=o.attributes.color.array,q=o.attributes.normal.array;for(let i=0;i<q.length/3;i++)if(!c[i*4+3])q[i*3+1]=1};return o}
const at=(x,y,z,sx=1,sy=sx,sz=sx)=>new T.Matrix4().compose(new T.Vector3(x,y,z),new T.Quaternion,new T.Vector3(sx,sy,sz));
function lump(d,r,amp){const g=new T.IcosahedronGeometry(1,d),p=g.attributes.position,q=new T.Vector3;for(let i=0;i<p.count;i++){q.fromBufferAttribute(p,i);const n=Math.sin(q.x*5+r)*Math.sin(q.y*4+r*2)*Math.sin(q.z*5+r*3);q.multiplyScalar(1+amp*n);p.setXYZ(i,q.x,q.y,q.z)}return g}   // unit height trees: foot at 0, top at 1
const LEAF=['#5f7a35','#56722f','#6b8439'],FIR='#33502f',BARK='#5b4636';
function broad(s){const r=rnd(s),g=[part(new T.CylinderGeometry(.018,.032,.4,5),BARK,11,at(0,.18,0))];for(let i=0;i<9;i++){const a=i*2.4,h=.36+.42*r(),q=(i<1?0:.21)*(1.15-Math.abs(h-.52)*1.6);g.push(part(lump(2,i+s,.22),LEAF[i%3],10,at(Math.cos(a)*q,h,Math.sin(a)*q,.17+.06*r(),.15+.05*r())))}g.push(part(lump(2,s+20,.2),LEAF[2],10,at(0,.8,0,.19,.19)));return merge(g)}
const far=()=>merge([part(lump(2,3,.3),LEAF[1],10,at(0,.52,0,.34,.48))]);
function fir(){const g=[part(new T.CylinderGeometry(.015,.025,.2,5),BARK,11,at(0,.08,0))];for(let i=0;i<7;i++){const c=new T.ConeGeometry(.21*(1-i*.125),.26,9,1);const p=c.attributes.position;for(let j=0;j<p.count;j++){const k=j%2?1.12:.86;if(p.getY(j)<0){p.setX(j,p.getX(j)*k);p.setZ(j,p.getZ(j)*k)}}g.push(part(c,FIR,10,at(0,.20+i*.112,0)))}return merge(g,true)}
function inst(geo,list,name,sq=1){const m=new T.InstancedMesh(geo,undefined,list.length),M=new T.Matrix4,q=new T.Quaternion,Y=new T.Vector3(0,1,0),r=rnd(list.length);list.forEach(([x,y,z,h],i)=>{q.setFromAxisAngle(Y,r()*6.28);const w=h*sq*(.88+.3*r());m.setMatrixAt(i,M.compose(new T.Vector3(x,z-.1,-y),q,new T.Vector3(w,h,w)))});m.name=name;m.frustumCulled=false;m.castShadow=m.receiveShadow=true;return m}
export async function load(scene,opt={}){const meshes=[],[g,tr]=await Promise.all([new GLTFLoader().loadAsync(opt.glb||'biertan-2.glb',opt.progress),opt.trees===false?[]:fetch(opt.treesUrl||'trees-2.json').then(r=>{if(!r.ok)throw Error('trees');return r.json()})]);
 const hide=opt.hide||[];for(const m of[...g.scene.children]){m.traverse(o=>{if(!o.isMesh)return;const n=m.name||o.name;if(hide.includes(n))return;const G=o.geometry.index?o.geometry.toNonIndexed():o.geometry;G.computeVertexNormals();
   if(n=='landscape'||n=='ground'||n=='surface')smooth(G);const x=new T.Mesh(G);x.name=n;x.castShadow=!['ground','landscape','roads'].includes(n);x.receiveShadow=true;scene.add(x);meshes.push(x)})}
 const near=tr.filter(t=>Math.hypot(t[0],t[1])<330&&!t[4]),b=[[],[],[]];near.forEach((t,i)=>b[i%3].push(t));
 const L=[...b.map((l,i)=>[broad(i*7+1),l]),[far(),tr.filter(t=>Math.hypot(t[0],t[1])>=330&&!t[4])],[fir(),tr.filter(t=>t[4])]];
 for(const[geo,l]of L)if(l.length){const m=inst(geo,l,'trees',geo===L[4][0]?.95:1);scene.add(m);meshes.push(m)}
 if(opt.life)for(const m of life(meshes)){scene.add(m);meshes.push(m)}
 return meshes}
function smooth(G){const p=G.attributes.position,n=G.attributes.normal,M=new Map;for(let i=0;i<p.count;i++){const k=Math.round(p.getX(i)*20)+','+Math.round(p.getZ(i)*20);let v=M.get(k);if(!v)M.set(k,v=[0,0,0]);v[0]+=n.getX(i);v[1]+=n.getY(i);v[2]+=n.getZ(i)}for(let i=0;i<p.count;i++){const v=M.get(Math.round(p.getX(i)*20)+','+Math.round(p.getZ(i)*20)),l=Math.hypot(...v);n.setXYZ(i,v[0]/l,v[1]/l,v[2]/l)}}
// people and sheep, for scale; placed by hand on open ground, the height comes from the terrain mesh
function life(meshes){const r=rnd(5),ray=new T.Raycaster,gr=meshes.filter(m=>m.name=='ground'),out=[];const Z=(x,y)=>{ray.set(new T.Vector3(x,100,-y),new T.Vector3(0,-1,0));const h=ray.intersectObjects(gr)[0];return h?h.point.y+.1:null};
 const all=new T.Raycaster,free=(x,y,z)=>{all.set(new T.Vector3(x,100,-y),new T.Vector3(0,-1,0));const h=all.intersectObjects(meshes)[0];return h&&h.point.y<z+.2};
 const spread=(cs,n,s)=>{const l=[];for(const[x,y,k]of cs)for(let i=0;i<k;i++){const a=x+(r()-.5)*s,b=y+(r()-.5)*s,z=Z(a,b);if(z!=null&&free(a,b,z))l.push([a,b,z,n*(.92+.16*r())])}return l};
 const man=c=>merge([part(new T.CylinderGeometry(.07,.17,.62,7),c,13,at(0,.5,0)),part(new T.CylinderGeometry(.055,.05,.24,5),'#4a3a30',13,at(0,.12,0)),part(new T.IcosahedronGeometry(.075,1),'#d9a988',13,at(0,.89,0)),part(new T.CylinderGeometry(.03,.09,.07,7),'#3a2c24',13,at(0,.97,0))],true);
 const where=[[-55,72,9],[-34,85,8],[-60,30,5],[-31,-73,8],[-10,-80,5],[-24,-6,3],[13,25,5],[-24,16,4],[-55,-40,5]];['#8c3b2c','#e9dfc8','#4d5a73'].forEach((c,i)=>{const l=spread(where.map(([x,y,k])=>[x+i*2,y-i,Math.ceil(k/3)]),1.75,13);if(l.length)out.push(inst(man(c),l,'people'))});
 const sh=merge([part(lump(1,2,.15),'#f4eee0',13,at(0,.62,0,.62,.36,.36)),part(new T.IcosahedronGeometry(.17,1),'#5a4a40',13,at(.68,.78,0)),...[[-.35,-.15],[-.35,.15],[.35,-.15],[.35,.15]].map(([x,z])=>part(new T.CylinderGeometry(.045,.045,.4,4),'#5a4a40',13,at(x,.2,z)))],true),l=spread([[41,16,9],[36,-20,7],[-8,-42,7],[-35,-8,4]],.95,15);if(l.length)out.push(inst(sh,l,'sheep'));return out}
// GLSL shared by the pages: world position in vP, also for the instanced trees
export const VP=`
#ifdef USE_INSTANCING
vP=(instanceMatrix*vec4(position,1.)).xyz;
#else
vP=position;
#endif
`;
