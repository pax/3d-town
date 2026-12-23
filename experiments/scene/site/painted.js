// The pen of the Biertan page plate.html: a colour pass (paint), a contour pass (idm) and the sheet that joins them (post). stages.js draws with it.
import * as T from 'three';import{VP}from'../biertan/scene-2.js';
export function pen(){
// ---- shared noise; every pattern is fixed to the model (metres), so the strokes turn with it
const NOISE=`
float h1(vec2 p){p=fract(p*vec2(.1031,.1130));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*7.);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 p){return vn(p)*.5+vn(p*2.1+7.)*.3+vn(p*4.3+3.)*.2;}`;
// ---- the wash: sunlit and shaded colour per surface kind, with the pen strokes of tiles, stones, boards and grass
const PAINT=`
 int K=int(floor((1.-vColor.a)*255./20.+.5));
 vec3 N=normalize(cross(dFdx(vP),dFdy(vP)));if(dot(N,cameraPosition-vP)<0.)N=-N;
 vec3 tH=abs(N.y)>.995?vec3(1,0,0):normalize(cross(vec3(0,1,0),N)),tV=cross(N,tH);
 vec2 q=vec2(dot(vP,tH),dot(vP,tV));float seed=floor(dot(N.xz,vec2(9.,5.))*3.);
 vec2 pw=vec2(length(vec2(dFdx(q.x),dFdy(q.x))),length(vec2(dFdx(q.y),dFdy(q.y))));
 float sun=clamp(dot(reflectedLight.directDiffuse,vec3(1.))/max(dot(diffuseColor.rgb*RECIPROCAL_PI,vec3(1.)),1e-4)*1.25,0.,1.),raw=sun;
 float R0=length(vP.xz),ink=0.,m=fb(q*.30+seed),b=fb(vec2(q.x*.45,q.y*2.2)+seed);sun=smoothstep(.10,.70,sun+(fb(q*.8+seed)-.5)*(K==1||K==2||K==8?.02:.14));
 vec3 lit,shd,own=pow(diffuseColor.rgb,vec3(.4545));
 if(K==1||K==2||K==8){                                             // ribs down the slope, and the shadow lines of the courses
  float rw=.42,rh=.62,x=q.x/rw+.10*sin(q.y*1.1+seed),f=fract(x),t=h1(vec2(floor(x),floor(q.y/2.1+h1(vec2(floor(x),seed))*3.)));
  float fx=1.-smoothstep(.25,.7,pw.x/rw),fy=1.-smoothstep(.25,.7,pw.y/rh);
  ink=(1.-smoothstep(.10,.10+max(.12,pw.x/rw),min(f,1.-f)))*.62*fx*(.6+.4*t);float y=q.y/rh+.08*sin(q.x*2.);ink=max(ink,(1.-smoothstep(.05,.07+max(.10,pw.y/rh),abs(fract(y)-.5)))*.42*fy*step(.25,vn(vec2(q.x*1.2,floor(y)*5.))));
  if(K==2){lit=mix(vec3(.72,.65,.55),vec3(.55,.48,.42),m);shd=mix(vec3(.38,.34,.34),vec3(.29,.26,.27),m);}
  else{lit=mix(vec3(.78,.42,.24),vec3(.60,.27,.16),smoothstep(.2,.8,m+.4*(t-.5)*fx));shd=mix(vec3(.45,.21,.16),vec3(.33,.15,.13),m);}
  float s=vn(vec2(q.x*.9,q.y*.16)+seed);lit*=.90+.24*s;shd*=.92+.18*s;lit=mix(lit,vec3(.88,.60,.36),smoothstep(.66,.86,fb(q*vec2(1.1,.25)+3.))*.45);
 }else if(K==3||K==9){float x=q.x/.30,f=fract(x),t=h1(vec2(floor(x),seed)),fx=1.-smoothstep(.25,.7,pw.x/.30);ink=(1.-smoothstep(.08,.1+pw.x/.30,min(f,1.-f)))*.8*fx;
  lit=mix(vec3(.55,.40,.27),vec3(.42,.29,.20),t);shd=mix(vec3(.24,.17,.15),vec3(.17,.12,.12),t);if(K==9){lit=mix(vec3(.80,.62,.40),vec3(.68,.50,.32),t);shd=mix(vec3(.42,.32,.26),vec3(.34,.25,.21),t);}
 }else if(K==4||K==5||K==7||K==12){                                // limewash with stains; rubble where it has fallen off
  lit=mix(vec3(.95,.89,.74),vec3(.87,.77,.58),b);shd=mix(vec3(.57,.54,.54),vec3(.46,.43,.45),b);if(K==5){lit=mix(vec3(.82,.74,.60),vec3(.68,.58,.44),b);shd=mix(vec3(.47,.43,.42),vec3(.35,.32,.33),b);}
  if(K==12||K==7){lit=mix(lit,own,.6);shd=mix(shd,own*vec3(.55,.53,.60),.5);}
  float st=fb(vec2(q.x*.9,q.y*.10)+seed*3.);lit=mix(lit,vec3(.72,.50,.30),smoothstep(.56,.80,st)*.42);shd*=1.-.16*smoothstep(.5,.8,st);
  vec2 z=vec2(.70,.36),g=q/z+.9*vec2(vn(q*1.1),vn(q*1.1+5.));g.x+=h1(vec2(floor(g.y),seed))*7.+.5*vn(vec2(g.x*.7,floor(g.y)*3.));vec2 f=fract(g);float t=h1(floor(g)+seed),fk=1.-smoothstep(.25,.7,max(pw.x/z.x,pw.y/z.y)),bare=K==5?smoothstep(.25,.5,fb(q*.4+seed)):smoothstep(.65,.74,fb(q*vec2(.32,.40)+seed+9.));
  float e=min(min(f.x,1.-f.x)*1.9,min(f.y,1.-f.y));ink=(1.-smoothstep(.03,.08+pw.y/z.y*.7,e))*bare*fk*.6*smoothstep(.15,.45,vn(q*2.3+3.));lit*=1.+(t-.5)*.30*bare*fk;shd*=1.+(t-.5)*.26*bare*fk;
  float r=q.y/.8+.12*sin(q.x*.9);ink=max(ink,(1.-smoothstep(pw.y*.4,pw.y*1.2,abs(fract(r)-.5)*.8))*step(.72,vn(vec2(q.x*.6,floor(r)*5.+seed)))*.28*(1.-smoothstep(.1,.3,pw.y)));
 }else if(K==6){                                                   // long brush strokes of grass, sandy roads, darker woods
  vec2 p=vP.xz;p+=vec2(fb(p*.02),fb(p*.02+9.))*24.;float path=smoothstep(.10,.32,vColor.r),wood=(1.-path)*(1.-smoothstep(.10,.16,vColor.g)),k=R0>200.?.4:1.;vec2 s2=vec2(dot(p,vec2(.86,.5))*.16,dot(p,vec2(-.5,.86))*.95)*k;
  float br=fb(s2),br2=vn(s2*2.7+9.),lo=fb(p*.018+3.);
  lit=mix(mix(vec3(.60,.67,.32),vec3(.38,.53,.22),smoothstep(.3,.7,br)),mix(vec3(.70,.70,.36),vec3(.33,.47,.20),lo),.5);lit*=.88+.26*br2;shd=mix(vec3(.25,.31,.18),vec3(.19,.24,.16),br);
  vec3 sand=mix(vec3(.86,.74,.52),vec3(.72,.58,.38),br);lit=mix(lit,sand,path);shd=mix(shd,vec3(.40,.35,.32),path);lit=mix(lit,vec3(.24,.33,.16),wood);shd=mix(shd,vec3(.15,.21,.14),wood);
  if(R0>150.){float ter=vn(vec2(vP.y*.30,fb(p*.012)*5.));lit*=1.+.30*(ter-.5)*smoothstep(150.,350.,R0);}
  float gr=step(.62,h1(floor(s2*vec2(3.,6.))))*(1.-path)*(1.-smoothstep(.1,.5,pw.x));lit*=1.-.16*gr;
 }else if(K==10){float t=h1(floor(vP.xz/8.)),d=vn(vP.xz*1.5+vP.y*vec2(1.9,1.3)),d2=vn(vP.xz*3.7+vP.y*2.9);sun=smoothstep(.15,.75,raw+(d-.5)*.7);
  lit=mix(vec3(.48,.55,.24),vec3(.64,.62,.28),t)*(.80+.4*d2);shd=mix(vec3(.17,.25,.15),vec3(.22,.28,.15),t)*(.85+.3*d2);if(vColor.g<.08){lit*=vec3(.62,.75,.85);shd*=vec3(.8,.9,1.05);}
 }else if(K==13){lit=own*1.1;shd=own*vec3(.62,.60,.66);}else{lit=own;if(dot(own,vec3(1.))<.9)lit=vec3(.17,.12,.11);shd=lit*vec3(.58,.56,.64);}
 vec3 wash=mix(shd,lit*vec3(1.03,1.,.95),sun);wash=mix(wash,INK,clamp(ink,0.,1.)*.75*mix(1.,.8,sun));
 float dc=length(cameraPosition-vP);wash=mix(wash,vec3(.62,.69,.73),(1.-exp(-max(0.,dc-260.)/1500.))*smoothstep(110.,420.,R0));                                          // blue distance
 gl_FragColor=vec4(pow(wash,vec3(2.2)),1.);`;
const DEF='#define PAPER vec3(.955,.895,.755)\n#define INK vec3(.13,.085,.07)\nvarying vec3 vP;\n'+NOISE;
const paint=new T.MeshLambertMaterial({vertexColors:true,blending:T.NoBlending});
paint.onBeforeCompile=s=>{s.vertexShader='varying vec3 vP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+VP);
 s.fragmentShader=s.fragmentShader.replace('void main() {',DEF+'void main() {').replace('#include <opaque_fragment>',PAINT).replace('#include <tonemapping_fragment>','').replace('#include <colorspace_fragment>','')};
// ---- second picture for the contours: normal and surface kind; the ground is level so that its facets give no lines
const idm=new T.ShaderMaterial({vertexShader:`attribute vec4 color;varying vec3 vN;varying vec4 vC;varying vec3 vP;void main(){vN=normal;vC=color;${VP}gl_Position=projectionMatrix*viewMatrix*vec4(vP,1.);}`,
 fragmentShader:`varying vec3 vN;varying vec4 vC;varying vec3 vP;void main(){float k=floor((1.-vC.a)*255./20.+.5);vec3 n=k==6.||k==10.?vec3(0,1,0):normalize(vN);float w=k==6.?0.:(k==10.?.30:k==13.?.12:1.)*(1.-.75*smoothstep(110.,420.,length(vP.xz)));gl_FragColor=vec4(n*.5+.5,.2+.8*w);}`,blending:T.NoBlending});
const A=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,samples:4}),B=new T.WebGLRenderTarget(4,4,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,type:T.HalfFloatType,depthTexture:new T.DepthTexture(4,4,T.FloatType)});B.depthTexture.minFilter=B.depthTexture.magFilter=T.NearestFilter;
const U={A:{value:A.texture},B:{value:B.texture},D:{value:B.depthTexture},r:{value:new T.Vector2},n:{value:20},f:{value:5000},pr:{value:1},sc:{value:1},iP:{value:null},iV:{value:null}};
const post=new T.ShaderMaterial({uniforms:U,depthTest:false,vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`,fragmentShader:DEF.replace('varying vec3 vP;','')+`
varying vec2 v;uniform sampler2D A,B,D;uniform vec2 r;uniform float n,f,pr,sc;
uniform mat4 iP,iV;float Z(vec2 u){float d=texture2D(D,u).r;return n*f/(f-d*(f-n));}
float edge(vec2 u,float w){vec2 e=w/r;vec4 c=texture2D(B,u);vec2 us=(floor(u*r)+.5)/r;float z=Z(us),s=0.,g=0.,W=c.a;
 for(int i=0;i<4;i++){vec2 d=i==0?vec2(1,0):i==1?vec2(0,1):i==2?vec2(.7,.7):vec2(.7,-.7);vec4 a=texture2D(B,u+d*e),b=texture2D(B,u-d*e);vec2 so=sign(d)*max(floor(abs(d)*w+.5),step(.1,abs(d)))/r;float za=Z(us+so),zb=Z(us-so);
  s=max(s,abs(za+zb-2.*z)/z*170.);g=max(g,max(distance(a.rgb,c.rgb),distance(b.rgb,c.rgb)));g=max(g,3.*max(abs(a.a-c.a),abs(b.a-c.a))*step(.85,max(c.a,max(a.a,b.a))));W=max(W,max(a.a,b.a));}
 return max(smoothstep(.5,1.3,s),smoothstep(.16,.34,g))*clamp((W-.2)/.7,0.,1.);}
// brush: each pixel takes the calmest of four neighbouring patches, so that small detail becomes a dab
vec3 dab(vec2 u,float w){vec2 e=w/r;vec3 best=vec3(0);float bv=1e9;for(int s=0;s<4;s++){vec2 d=vec2(s==0||s==2?1.:-1.,s<2?1.:-1.);vec3 a=vec3(0),b=vec3(0);for(int i=0;i<3;i++)for(int j=0;j<3;j++){vec3 c=texture2D(A,u+vec2(i,j)*d*e).rgb;a+=c;b+=c*c;}a/=9.;b=abs(b/9.-a*a);float x=b.r+b.g+b.b;if(x<bv){bv=x;best=a;}}return best;}
vec3 sky(vec3 d){float h=max(d.y,0.),az=atan(d.x,d.z);vec3 c=mix(vec3(.84,.88,.85),vec3(.36,.56,.72),smoothstep(0.,.42,h));vec2 p=vec2(az*5.5,h*48./(1.+h*4.));float dn=fb(p+vec2(fb(p*.7)*1.6,0.)),up=fb(p+vec2(fb(p*.7)*1.6,.28)),k=smoothstep(.50,.62,dn);
 vec3 cl=mix(vec3(.70,.71,.72),vec3(.97,.94,.86),smoothstep(-.05,.07,dn-up+.02));c=mix(c,cl,k*.88*smoothstep(.0,.025,h));return c*(.97+.07*vn(vec2(az*60.,h*260.)));}
void main(){vec2 p=v*r/pr;
 vec2 j=(vec2(vn(p*.05),vn(p*.05+50.))-.5)*1.5+(vec2(vn(p*.23),vn(p*.23+9.))-.5)*.8;j*=sc;vec2 u=v+j*pr/r;float zz=Z(v),far=smoothstep(350.,900.,zz);
 vec3 sharp=texture2D(A,u).rgb,soft=dab(v,mix(.75,1.15,far)*pr),w=pow(max(mix(soft,sharp,.45*(1.-far)),0.),vec3(.4545));
 if(texture2D(D,v).r>=.99999){vec4 a=iP*vec4(v*2.-1.,1.,1.);w=sky(normalize((iV*vec4(a.xyz/a.w,0.)).xyz));}
 float gr=vn(p*.8)*.5+vn(p*vec2(.3,1.6))*.5;w*=1.+.09*(fb(p*.03)-.5)+.07*(gr-.5);
 float t=(.50+.60*vn(p*.05+80.))*sc,k=edge(u,t*pr);k*=.70+.30*smoothstep(.2,.5,vn(p*.16+30.));vec3 o=mix(w,INK,clamp(k,0.,1.)*.86);
 o=mix(vec3(dot(o,vec3(.3,.59,.11))),o,1.14);vec2 q=v-.5;o*=1.-.28*smoothstep(.35,.95,dot(q,q)*2.);gl_FragColor=vec4(o,1.);}`});
const quad=new T.Mesh(new T.PlaneGeometry(2,2),post);quad.frustumCulled=false;const QS=new T.Scene();QS.add(quad);const QC=new T.Camera;
return{paint,idm,A,B,U,QS,QC,quad}}
