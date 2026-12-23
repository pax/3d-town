// The plain page of a monument: the page sets window.MONUMENT = {glb, trees, presets}. Taken from biertan/site/index-2.html.
import * as T from 'three';import{OrbitControls}from'../biertan/vendor/OrbitControls.js';import{load,VP}from'../biertan/scene-2.js';
const $=i=>document.getElementById(i),V=$('v'),R=new T.WebGLRenderer({canvas:$('c'),antialias:true,preserveDrawingBuffer:true});
R.shadowMap.enabled=true;R.shadowMap.type=T.PCFSoftShadowMap;R.setPixelRatio(Math.min(devicePixelRatio,2));
const S=new T.Scene(),C=new T.PerspectiveCamera(20,1,5,6000),O=new OrbitControls(C,$('c'));O.maxPolarAngle=1.54;window.cmp={C,O,S};O.minDistance=(window.MONUMENT||{}).near||40;O.maxDistance=900;
const FOG='#d5dfe0';S.fog=new T.Fog(FOG,700,2600);
S.add(new T.Mesh(new T.SphereGeometry(2800,32,16),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 d;void main(){float h=normalize(d).y;vec3 c=mix(vec3(.835,.875,.878),vec3(.52,.69,.82),smoothstep(0.,.45,h));gl_FragColor=vec4(c,1.);}'})));
S.add(new T.HemisphereLight(0xe8f0f6,0x8d8468,1.65));const L=new T.DirectionalLight(0xffeccc,2.7);L.castShadow=true;L.shadow.mapSize.set(4096,4096);Object.assign(L.shadow.camera,{left:-150,right:150,top:150,bottom:-150,near:50,far:700});L.shadow.bias=-.0012;L.shadow.normalBias=.3;S.add(L);
// a preset: az = where the camera stands, degrees from north; el: height angle; d: metres; f: field of view; t: target x (east), north, up; sun azimuth
const M=window.MONUMENT,P=M.presets;
const pos=(a,e,d)=>{a*=Math.PI/180;e*=Math.PI/180;return new T.Vector3(Math.sin(a)*Math.cos(e)*d,Math.sin(e)*d,-Math.cos(a)*Math.cos(e)*d)};
let cur=0;function go(i){cur=i;const p=P[i][1],t=new T.Vector3(p.t[0],p.t[2],-p.t[1]),k=Math.max(1,1.25/C.aspect);C.fov=p.f;C.updateProjectionMatrix();O.target.copy(t);C.position.copy(t).add(pos(p.az,p.el,p.d*k));L.position.copy(pos(p.sun,42,350));O.update();$('s').textContent=P[i][2];[...$('n').querySelectorAll('button')].forEach((b,j)=>b.setAttribute('aria-pressed',j==i))}
P.forEach((p,i)=>{const b=document.createElement('button');b.id='b'+i;b.textContent=p[0];b.onclick=()=>go(i);$('n').insertBefore(b,$('k'))});
const ro=new ResizeObserver(()=>{const w=V.clientWidth,h=V.clientHeight;R.setSize(w,h,false);C.aspect=w/h;C.updateProjectionMatrix()});ro.observe(V);
window.view=(o)=>{P.push(['x',o,'']);const n=P.length-1;const t=new T.Vector3(o.t[0],o.t[2],-o.t[1]);C.fov=o.f;C.updateProjectionMatrix();O.target.copy(t);C.position.copy(t).add(pos(o.az,o.el,o.d));O.update()};
// surfaces: tiles, boards, rubble and plaster, computed from the position in metres; each pattern fades out before it gets finer than a pixel
const NOISE=`varying vec3 vP;
float h1(vec2 p){p=fract(p*vec2(.1031,.1130));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*7.);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return vn(p)*.5+vn(p*2.1+7.)*.3+vn(p*4.3+3.)*.2;}
`,SURF=`{int K=int(floor((1.-vColor.a)*255./20.+.5));vec3 N=normalize(cross(dFdx(vP),dFdy(vP)));if(dot(N,cameraPosition-vP)<0.)N=-N;
vec3 tH=abs(N.y)>.995?vec3(1,0,0):normalize(cross(vec3(0,1,0),N)),tV=cross(N,tH);vec2 q=vec2(dot(vP,tH),dot(vP,tV));float seed=floor(dot(N.xz,vec2(9.,5.))*3.);
vec2 pw=vec2(length(vec2(dFdx(q.x),dFdy(q.x))),length(vec2(dFdx(q.y),dFdy(q.y))));vec3 c=diffuseColor.rgb;float b=fb(q*.22+seed),s=fb(q*1.3+seed*2.);
if(K==1||K==2||K==8){vec2 z=K==2?vec2(.22,.3):vec2(.24,.32);float row=floor(q.y/z.y);vec2 g=vec2(q.x/z.x+mod(row,2.)*.5,q.y/z.y),f=fract(g);float t=h1(floor(g)+seed),lip=f.y-.35*pow(abs(f.x-.5)*2.,2.);
 float fy=1.-smoothstep(.2,.6,pw.y/z.y),fx=1.-smoothstep(.2,.6,pw.x/z.x);c*=mix(1.,.72+.56*t,min(fx,fy)*.75);c*=1.-.45*fy*(1.-smoothstep(.0,.2,abs(lip)));c*=1.-.22*min(fx,fy)*(1.-smoothstep(0.,.1,min(f.x,1.-f.x)));
 c=mix(c,vec3(dot(c,vec3(.33)))*vec3(1.25,.92,.74),K==2?0.:.42);c*=.78+.44*b;c=mix(c,K==2?vec3(.30,.29,.27):vec3(.24,.19,.13),smoothstep(.55,.85,s)*.45);c=mix(c,vec3(.45,.40,.28),step(.93,h1(floor(g)+seed+9.))*.4*min(fx,fy));}
else if(K==3||K==9){float x=q.x/.24,f=fract(x),fx=1.-smoothstep(.2,.6,pw.x/.24);c*=mix(1.,.75+.5*h1(vec2(floor(x),seed)),fx);c*=1.-.6*fx*(1.-smoothstep(.0,.14,min(f,1.-f)));c*=.82+.36*fb(vec2(q.x*5.,q.y*.5));}
else if(K==4||K==7||K==12){if(K==4)c=mix(c,vec3(.72,.64,.47),.45);float st=fb(vec2(q.x*1.1,q.y*.12)+seed);c*=.86+.2*b+.1*s;c=mix(c,c*vec3(.70,.64,.56),smoothstep(.55,.8,st)*.55);c=mix(c,vec3(.36,.27,.19),smoothstep(.68,.78,fb(q*vec2(.4,.3)+seed+9.))*.5);}
else if(K==5){vec2 z=vec2(.62,.36),g=q/z+.45*vec2(vn(q*1.1),vn(q*1.1+7.));g.x+=mod(floor(g.y),2.)*.5+h1(vec2(floor(g.y),seed))*.4;vec2 f=fract(g);float t=h1(floor(g)+seed),k=1.-smoothstep(.2,.6,max(pw.x/z.x,pw.y/z.y)),m=min(min(f.x,1.-f.x)*1.6,min(f.y,1.-f.y));
 c*=mix(1.,.68+.6*t,k);c=mix(c,c*vec3(1.12,.86,.70),step(.8,t)*k*.7);c=mix(c,vec3(.42,.36,.28),(1.-smoothstep(.04,.13,m))*k*.6);c*=.8+.4*b;}
else if(K==6){vec2 p=vP.xz;float path=smoothstep(.10,.32,vColor.r),R0=length(p);c=mix(c,vec3(.27,.27,.11),(1.-path)*.35);c*=.72+.42*fb(p*.05)+.2*fb(p*.6);c=mix(c,vec3(.30,.32,.09),(1.-path)*smoothstep(.45,.75,fb(p*.018+4.))*.55);
 if(R0>150.){float strip=vn(vec2(vP.y*.32,fb(p*.01)*4.));c*=1.+.22*(strip-.5)*smoothstep(150.,400.,R0);}c*=1.-.2*path*fb(p*2.)*(1.-smoothstep(.3,1.,pw.x));}
else if(K==10){float t=h1(floor(vP.xz/7.));c*=mix(vec3(.72,.80,.75),vec3(1.22,1.12,.85),t);c*=.7+.6*vn(vP.xz*1.7+vP.y*2.3);}
diffuseColor.rgb=c;}`;
const mat=new T.MeshLambertMaterial({vertexColors:true});mat.onBeforeCompile=s=>{s.vertexShader='varying vec3 vP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+VP);s.fragmentShader=s.fragmentShader.replace('void main() {',NOISE+'void main() {').replace('#include <color_fragment>','#include <color_fragment>\n'+SURF)};
let dirty=1;O.addEventListener('change',()=>dirty=1);new ResizeObserver(()=>dirty=1).observe(V);
// a scan brings its own photo texture; it takes no light
async function scan(progress){const[{GLTFLoader},{MeshoptDecoder}]=await Promise.all([import('../biertan/vendor/GLTFLoader.js'),import('./meshopt_decoder.module.js')]),l=new GLTFLoader;l.setMeshoptDecoder(MeshoptDecoder);const g=await l.loadAsync(M.scan,progress);g.scene.traverse(o=>{if(o.isMesh){o.material.side=T.DoubleSide;if(o.material.map)o.material.map.anisotropy=8}});if(M.scale)g.scene.scale.setScalar(M.scale);S.add(g.scene);return[]}
const say=e=>{if(e.loaded)$('s').textContent='Loading the model… '+Math.round(e.loaded/1024)+' KB'};
(M.scan?scan(say):load(S,{glb:M.glb,treesUrl:M.trees,progress:say})).then(m=>{for(const x of m)x.material=mat;R.setAnimationLoop(()=>{if(dirty){dirty=0;R.render(S,C)}});go(0);window.ready=1},e=>{console.error(e);$('s').textContent='The model did not load. Reload the page to try again.'});
