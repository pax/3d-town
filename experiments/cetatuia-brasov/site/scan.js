// The scan (scan.bin, written by pack.mjs) with its photo texture: first 4096 px, then 8192 px where the screen and the graphics card allow it.
import * as T from 'three';import{MeshoptDecoder as D}from'./vendor/meshopt_decoder.module.js';
const near=f=>new URL(f,import.meta.url).href;
async function bytes(url,progress){const r=await fetch(url);if(!r.ok)throw Error(url);const p=[];let n=0;for(const q=r.body.getReader();;){const{done,value}=await q.read();if(done)break;p.push(value);n+=value.length;progress&&progress(n)}const o=new Uint8Array(n);n=0;for(const x of p){o.set(x,n);n+=x.length}return o}
async function tex(url,R){const b=await createImageBitmap(await(await fetch(url)).blob(),{colorSpaceConversion:'none'}),t=new T.Texture(b);t.flipY=false;t.colorSpace=T.SRGBColorSpace;t.wrapS=t.wrapT=T.ClampToEdgeWrapping;t.anisotropy=Math.min(8,R.capabilities.getMaxAnisotropy());t.needsUpdate=true;R.initTexture(t);b.close();return t}
export async function scan(R,o={}){await D.ready;const[b,t]=await Promise.all([bytes(near('scan.bin'),o.progress),tex(near('atlas-4k.webp'),R)]);
 const n=new DataView(b.buffer).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(b.subarray(4,4+n)));let p=4+n;const next=i=>b.subarray(p,p+=h.bytes[i]),V=h.points;
 const P=new Uint16Array(V*4),U=new Uint16Array(V*2),N=new Int8Array(V*4),I=new Uint32Array(h.indices);D.decodeVertexBuffer(new Uint8Array(P.buffer),V,8,next(0));D.decodeVertexBuffer(new Uint8Array(U.buffer),V,4,next(1));D.decodeVertexBuffer(new Uint8Array(N.buffer),V,4,next(2));D.decodeIndexBuffer(new Uint8Array(I.buffer),h.indices,4,next(3));
 const g=new T.BufferGeometry,xyz=new T.InterleavedBuffer(P,4),nr=new T.InterleavedBuffer(N,4);g.setAttribute('position',new T.InterleavedBufferAttribute(xyz,3,0,false));g.setAttribute('normal',new T.InterleavedBufferAttribute(nr,3,0,true));g.setAttribute('edge',new T.InterleavedBufferAttribute(nr,1,3,true));g.setAttribute('uv',new T.BufferAttribute(U,2,true));g.setIndex(new T.BufferAttribute(I,1));
 const m=new T.MeshLambertMaterial({map:t,side:T.DoubleSide});m.onBeforeCompile=s=>{s.vertexShader='attribute float edge;varying float vE;varying vec3 vQ;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvE=edge*12.;vQ=(modelMatrix*vec4(position,1.)).xyz;');
  // the edge of the scan is ragged, like grass; the photo colours were strongly processed: less saturation, softer lights
  s.fragmentShader='varying float vE;varying vec3 vQ;\n'+s.fragmentShader.replace('#include <map_fragment>',`#include <map_fragment>
{vec3 q=floor(vQ*7.);float r=fract(sin(dot(q,vec3(12.9,78.2,37.7)))*43758.5);if(vE<.25+1.1*r*r)discard;vec3 c=diffuseColor.rgb;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,.80);c*=vec3(1.05,1.,.93);diffuseColor.rgb=c;}`)};
 const x=new T.Mesh(g,m);x.name='scan';x.position.fromArray(h.lo);x.scale.setScalar(h.scale);x.castShadow=x.receiveShadow=true;g.boundingSphere=new T.Sphere(new T.Vector3(30000,8000,30000),60000);
 if(!o.mobile&&R.capabilities.maxTextureSize>=8192)setTimeout(()=>tex(near('atlas-8k.webp'),R).then(b=>{m.map=b;t.dispose();window.sharp=1;o.change&&o.change()},()=>{}),600);
 return x}
