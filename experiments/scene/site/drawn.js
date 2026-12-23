// The pen of the Biertan page drawing-2.html: a colour pass (paint), a contour pass (idm) and the sheet that joins them (post). stages.js draws with it.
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
 float px=max(length(dFdx(vP)),length(dFdy(vP)))/max(.25,abs(dot(N,normalize(cameraPosition-vP))));
 vec2 pw=vec2(length(vec2(dFdx(q.x),dFdy(q.x))),length(vec2(dFdx(q.y),dFdy(q.y))));
 float sun=clamp(dot(reflectedLight.directDiffuse,vec3(1.))/max(dot(diffuseColor.rgb*RECIPROCAL_PI,vec3(1.)),1e-4)*1.25,0.,1.);
 sun=smoothstep(.12,.62,sun+(fb(q*.7+seed)-.5)*(K==1||K==2||K==8?.02:.16));
 float R0=length(vP.xz),ink=0.,m=fb(q*.35+seed),b=fb(vec2(q.x*.5,q.y*2.6)+seed),a=1.;
 vec3 lit,shd;
 if(K==1||K==8||K==2){                                              // roofs
  float rh=K==2?.42:.5,rw=K==2?.26:.36,row=floor(q.y/rh);vec2 g=vec2(q.x/rw+mod(row,2.)*.5+.12*sin(row*3.),q.y/rh);vec2 f=fract(g),id=floor(g);
  float t=h1(id+seed),lip=K==2?f.y:f.y-.42*pow(abs(f.x-.5)*2.,2.)*.6;
  float w=clamp(pw.y/rh,.10,.5),fade=1.-smoothstep(.22,.55,pw.y/rh);
  ink=(1.-smoothstep(w*.6,w*1.4,abs(lip-.06)))*(.55+.45*h1(vec2(row,floor(q.x*.7))));
  ink=max(ink,(1.-smoothstep(w*.4,w*1.1,min(f.x,1.-f.x)))*.45*step(.35,t));ink*=fade;
  // from far away the rows stay as broken pen lines, wider apart
  float r2=q.y/1.5+.10*sin(q.x*.8+seed),l2=abs(fract(r2)-.5)*1.5;ink=max(ink,(1.-fade)*(1.-smoothstep(pw.y*.5,pw.y*1.3,l2))*step(.42,vn(vec2(q.x*.55,floor(r2)*7.)))*.6);
  if(K==2){lit=mix(vec3(.74,.68,.60),vec3(.60,.53,.48),m);shd=vec3(.40,.35,.37);}
  else{lit=mix(vec3(.87,.50,.25),vec3(.74,.31,.18),smoothstep(.25,.75,m+.35*(t-.5)));shd=mix(vec3(.63,.27,.19),vec3(.47,.19,.16),m);}
  lit*=1.+.20*(t-.5)*fade;shd*=1.+.24*(t-.5)*fade;
 }else if(K==3||K==9){                                                    // timber
  float x=q.x/.34,f=fract(x),t=h1(vec2(floor(x),seed));ink=(1.-smoothstep(.08,.08+px/.34,min(f,1.-f)))*.85*(1.-smoothstep(.3,.7,px/.34));
  lit=mix(vec3(.52,.30,.20),vec3(.40,.22,.17),t);shd=mix(vec3(.25,.15,.15),vec3(.19,.11,.12),t);if(K==9){lit=mix(vec3(.80,.62,.42),vec3(.68,.49,.33),t);shd=mix(vec3(.44,.33,.30),vec3(.36,.26,.25),t);}
 }else if(K==4||K==5||K==7||K==12){                                        // plaster and stone
  float st=K==5?1.:0.;
  lit=mix(vec3(.99,.92,.74),vec3(.93,.80,.55),b*.9);shd=mix(vec3(.66,.63,.66),vec3(.55,.51,.55),b);
  if(K==5){lit=mix(vec3(.87,.78,.62),vec3(.72,.61,.46),b);shd=mix(vec3(.57,.53,.54),vec3(.42,.38,.40),b);}
  if(K==12){vec3 c=pow(diffuseColor.rgb,vec3(.4545));lit=mix(lit,c,.7);shd=mix(shd,c*vec3(.62,.58,.66),.6);}
  lit=mix(lit,vec3(.80,.62,.40),smoothstep(.60,.80,fb(q*vec2(.5,.22)+seed+9.))*.45);
  // clusters of rounded stones, only here and there
  vec2 g=q/vec2(.62,.40);g.x+=mod(floor(g.y),2.)*.5;vec2 id=floor(g),f=fract(g)-.5;f+=(vec2(h1(id+seed),h1(id+seed+5.))-.5)*.22;
  float an=atan(f.y,f.x),z0=h1(id+3.)*6.28;vec2 fs=abs(f)*vec2(.92+.3*h1(id+8.),1.15);float d=pow(pow(fs.x,2.7)+pow(fs.y,2.7),.37)*(1.+.13*sin(an*2.+z0)+.08*sin(an*5.+z0*3.)),e=abs(d-(.30+.12*h1(id+17.))),area=smoothstep(K==5?.50:.61,K==5?.60:.69,fb(q*vec2(.32,.5)+seed*3.));
  ink=(1.-smoothstep(.02,.03+px*1.8,e))*area*step(.30,h1(id+11.))*smoothstep(-.75,-.35,sin(an+z0*2.))*(1.-smoothstep(.2,.5,px/.4))*.75;
  // short level strokes, denser in the shade
  float r=q.y/.62+.16*sin(q.x*1.3+floor(q.y)*2.),sv=vn(vec2(q.x*.8,floor(r)*5.+seed)),sg=smoothstep(.70,.86,sv+.10*st+.06*(1.-sun));ink=max(ink,(1.-smoothstep(pw.y*.25*sg,pw.y*1.1*sg+.001,abs(fract(r)-.5+.5*(h1(vec2(floor(r),seed))-.5))*.62))*sg*.6*(1.-smoothstep(.12,.30,pw.y)));
 }else if(K==6){                                                    // grass and paths
  vec2 p=vP.xz;float path=smoothstep(.10,.32,vColor.r),br=fb(vec2(dot(p,vec2(.8,.6))*.16,dot(p,vec2(-.6,.8))*1.5)),lo=fb(p*.045+3.);
  vec3 g1=mix(vec3(.72,.70,.34),vec3(.52,.53,.20),smoothstep(.3,.7,br)),g2=mix(vec3(.78,.65,.36),vec3(.42,.42,.16),lo);
  lit=mix(mix(g1,g2,.5),mix(vec3(.90,.77,.52),vec3(.80,.63,.38),br),path*.9);shd=mix(mix(vec3(.34,.33,.22),vec3(.24,.22,.18),br),vec3(.50,.41,.33),path*.6);
  // tufts: short dashes along the slope
  vec2 pr2=p+2.2*vec2(vn(p*.13),vn(p*.13+31.));vec2 g=pr2/vec2(1.5,.62);g.x+=h1(vec2(floor(g.y),4.))*7.;vec2 id=floor(g),f=fract(g);float on=step(.50,h1(id+2.))*smoothstep(.50,.60,fb(p*.075+20.))*(1.-path);float gp=length(vec2(dFdx(p.y),dFdy(p.y)))/.62;
  float ln=.18+.30*h1(id+5.),x0=f.x-.5,y=f.y-.5-.5*(h1(id)-.5)-.9*x0*x0,tp=1.-smoothstep(.3,1.,abs(x0)/ln);ink=on*(1.-smoothstep(gp*.3*tp,gp*1.1*tp+.001,abs(y)))*tp*.75;
  a=1.-smoothstep(66.,100.,R0+(fb(p*.09)-.5)*46.+(br-.5)*16.);
 }else{lit=diffuseColor.rgb;lit=pow(lit,vec3(.4545));if(dot(lit,vec3(1.))<.9){lit=vec3(.20,.10,.11);}shd=lit*vec3(.66,.62,.70);}
 vec3 wash=mix(shd,lit,sun);
 // pen hatching in the shade of walls and ground
 if(K>=4&&K<=6){float hx=K==6?dot(vP.xz,vec2(.75,.66)):(q.x*.55+q.y);float hs=max(.5,px*4.2);float hh=abs(fract(hx/hs+.8*vn(q*.35))-.5)*hs;
  ink=max(ink,(1.-smoothstep(px*.35,px*1.05,hh))*(1.-sun)*smoothstep(.46,.60,fb(q*.22+seed+40.))*.55);}
 if(K==7&&dot(diffuseColor.rgb,vec3(1.))<.1)wash=vec3(.30,.20,.19);
 if(K==7||K==8){float f=smoothstep(52.,96.,R0);wash=mix(wash,PAPER,.34+.5*f);ink*=.45*(1.-f);}
 wash=mix(wash,INK,clamp(ink,0.,1.)*.9);
 gl_FragColor=vec4(pow(wash,vec3(2.2))*a,a);`;
const DEF='#define PAPER vec3(.955,.895,.755)\n#define INK vec3(.115,.055,.045)\nvarying vec3 vP;\n'+NOISE;
const paint=new T.MeshLambertMaterial({vertexColors:true,blending:T.NoBlending});
paint.onBeforeCompile=s=>{s.vertexShader='varying vec3 vP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n'+VP);
 s.fragmentShader=s.fragmentShader.replace('void main() {',DEF+'void main() {').replace('#include <opaque_fragment>',PAINT).replace('#include <tonemapping_fragment>','').replace('#include <colorspace_fragment>','')};
// ---- second picture for the contours: normal and surface kind; the ground is level so that its facets give no lines
const idm=new T.ShaderMaterial({vertexShader:`attribute vec4 color;varying vec3 vN;varying vec4 vC;varying vec3 vP;void main(){vN=normal;vC=color;vP=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
 fragmentShader:`varying vec3 vN;varying vec4 vC;varying vec3 vP;void main(){float k=floor((1.-vC.a)*255./20.+.5);vec3 n=k==6.?vec3(0,1,0):normalize(vN);float w=k==7.||k==8.?.4*(1.-smoothstep(60.,100.,length(vP.xz))):1.;if(k==6.)w=0.;gl_FragColor=vec4(n*.5+.5,.2+.8*w*(.9+.1*step(dot(vC.rgb,vec3(1.)),.12)));}`,blending:T.NoBlending});
const A=new T.WebGLRenderTarget(4,4,{type:T.HalfFloatType,samples:4}),B=new T.WebGLRenderTarget(4,4,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,type:T.HalfFloatType,depthTexture:new T.DepthTexture(4,4,T.FloatType)});B.depthTexture.minFilter=B.depthTexture.magFilter=T.NearestFilter;
const U={A:{value:A.texture},B:{value:B.texture},D:{value:B.depthTexture},r:{value:new T.Vector2},n:{value:20},f:{value:2000},pr:{value:1},sc:{value:1}};
const post=new T.ShaderMaterial({uniforms:U,depthTest:false,vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`,fragmentShader:DEF.replace('varying vec3 vP;','')+`
varying vec2 v;uniform sampler2D A,B,D;uniform vec2 r;uniform float n,f,pr,sc;
float Z(vec2 u){float d=texture2D(D,u).r;return n*f/(f-d*(f-n));}
float edge(vec2 u,float w){vec2 e=w/r;vec4 c=texture2D(B,u);vec2 us=(floor(u*r)+.5)/r;float z=Z(us),s=0.,g=0.,W=c.a;
 for(int i=0;i<4;i++){vec2 d=i==0?vec2(1,0):i==1?vec2(0,1):i==2?vec2(.7,.7):vec2(.7,-.7);vec4 a=texture2D(B,u+d*e),b=texture2D(B,u-d*e);vec2 so=sign(d)*max(floor(abs(d)*w+.5),step(.1,abs(d)))/r;float za=Z(us+so),zb=Z(us-so);
  s=max(s,abs(za+zb-2.*z)/z*170.);g=max(g,max(distance(a.rgb,c.rgb),distance(b.rgb,c.rgb)));g=max(g,3.*max(abs(a.a-c.a),abs(b.a-c.a))*step(.85,max(c.a,max(a.a,b.a))));W=max(W,max(a.a,b.a));}
 return max(smoothstep(.5,1.3,s),smoothstep(.16,.34,g))*clamp((W-.2)/.7,0.,1.);}
void main(){vec2 p=v*r/pr;                                            // css pixels
 vec2 j=(vec2(vn(p*.045),vn(p*.045+50.))-.5)*2.6+(vec2(vn(p*.21),vn(p*.21+9.))-.5)*1.1;j*=sc;vec2 u=v+j*pr/r;   // the hand is not a ruler
 vec4 c=texture2D(A,v+j*.6*pr/r);
 float ps=fb(p*.006),gr=vn(p*.9)*.5+vn(p*vec2(.35,1.7))*.5;vec3 paper=PAPER*(1.-.05*(gr-.5)-.10*(ps-.5));
 vec2 q=v-.5;float rim=length(q*vec2(1.02,1.05))*1.42+(fb(p*.012+4.)-.5)*.34;paper=mix(paper,vec3(.80,.60,.36),smoothstep(.80,1.12,rim)*.75);paper=mix(paper,vec3(.50,.30,.17),smoothstep(1.02,1.30,rim)*.7);
 vec3 w=pow(max(c.rgb/max(c.a,1e-3),0.),vec3(.4545));
 float dry=smoothstep(.0,.22,c.a+(gr-.5)*.5*(1.-c.a)-.10);dry=c.a>.99?1.:dry*smoothstep(0.,.75,c.a);
 w*=1.+.10*(fb(p*.035)-.5)+.07*(gr-.5);vec3 o=mix(paper,w,dry);
 float t=(.70+.95*vn(p*.05+80.))*sc,k=edge(u,t*pr);k=max(k,.8*edge(u+vec2(.6,-.5)*pr/r,t*.6*pr));k*=.72+.28*smoothstep(.2,.5,vn(p*.16+30.));
 o=mix(o,INK,clamp(k,0.,1.)*.94);gl_FragColor=vec4(o,1.);}`});
const quad=new T.Mesh(new T.PlaneGeometry(2,2),post);quad.frustumCulled=false;const QS=new T.Scene();QS.add(quad);const QC=new T.Camera;
return{paint,idm,A,B,U,QS,QC,quad}}
