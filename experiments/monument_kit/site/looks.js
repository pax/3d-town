// Three looks of a monument page: normal, mesh (own colours and the edges of the triangles), clay (off-white and the edges). monuments.js loads it when window.cmp has the scene: {C, O, S}. The look is in the address: #m=mesh, #m=clay.
import*as T from'three';import{meshLines,lineMaterial}from'./edges.js';
const{O,S}=window.cmp,LOOKS=[['','Normal'],['mesh','Mesh'],['clay','Clay']],line=lineMaterial(),fine=lineMaterial(undefined,.55,[1.2,8]);
// clay: one colour for all, water a little blue; cut-out leaves keep their shape
const clays=new Map,clay=(own,water)=>{const key=own.alphaTest?own:water;let m=clays.get(key);if(!m){m=new T.MeshLambertMaterial({side:T.DoubleSide,flatShading:!own.alphaTest,map:own.alphaTest?own.map:null,alphaTest:own.alphaTest});const c=new T.Color(water?'#bccbd0':'#e6dfd2');
m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <alphatest_fragment>',`#include <alphatest_fragment>\ndiffuseColor.rgb=vec3(${c.toArray().map(x=>x.toFixed(4))});`)};m.customProgramCacheKey=()=>'clay'+water;clays.set(key,m)}return m};
const box=document.createElement('div'),st=document.createElement('style');box.id='looks';box.setAttribute('role','group');box.setAttribute('aria-label','Look');
st.textContent=`#looks{position:absolute;right:16px;top:14px;z-index:2;display:flex;background:#211813;border-radius:4px;padding:3px}#looks button{font:700 15px "Alegreya Sans",sans-serif;min-height:38px;padding:0 12px;border:0;border-radius:3px;background:none;color:#f3e6cb;cursor:pointer}#looks button[aria-pressed=true]{background:#f3e6cb;color:#211813}#looks button:focus-visible{outline:2px solid #ffc48f;outline-offset:1px}
#pick~#looks{top:62px}@media(max-width:640px){#looks,#pick~#looks{right:12px;top:auto;bottom:92px}#looks button{min-height:44px}}`;
document.head.append(st);document.getElementById('v').append(box);
for(const[k,n]of LOOKS){const b=document.createElement('button');b.type='button';b.dataset.look=k;b.textContent=n;b.onclick=()=>set(k,true);box.append(b)}
const solid=()=>{const l=[];S.traverse(o=>{if(o.isMesh&&o.name!='mesh-lines'&&!(o.userData.plain||o.material).isShaderMaterial)l.push(o)});return l};
const draw=()=>O.dispatchEvent({type:'change'}),scale=o=>new T.Vector3().setFromMatrixColumn(o.matrixWorld,0).length();
let run=0;
async function set(k,write){const me=++run;window.look=k;for(const b of box.children)b.setAttribute('aria-pressed',b.dataset.look==k);
 if(write)history.replaceState(null,'',k?'#m='+k:location.pathname+location.search);
 const L=solid();for(const o of L){const u=o.userData;u.plain||=o.material;u.shade??=[o.castShadow,o.receiveShadow];o.material=k=='clay'?clay(u.plain,/^(sea|water|river)$/.test(o.name)):u.plain;[o.castShadow,o.receiveShadow]=k=='clay'?[true,true]:u.shade;if(u.lines)u.lines.visible=!!k}draw();
 // the lines are made once, at the first use, one mesh at a time
 window.looked=!k;if(k){S.updateMatrixWorld(true);for(const o of L){if(o.isInstancedMesh||o.userData.lines)continue;await new Promise(r=>setTimeout(r));const l=o.userData.lines||=meshLines(o,o.geometry.attributes.position.count>1e5&&o.geometry.index?fine:line,{crease:false,scale:scale(o),weld:.002});if(!l.parent)o.add(l);l.visible=!!window.look;draw();if(me!=run)return}window.looked=true}}
const read=()=>(location.hash.match(/[#&]m=(mesh|clay)\b/)||[])[1]||'';
window.relook=()=>set(window.look);      // a page calls it after it adds a mesh
set(read());addEventListener('hashchange',()=>{const k=read();if(k!=window.look)set(k)});
