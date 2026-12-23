// The one bar of all monument pages. First row: ro3d and the monuments. Second row: the versions of this monument, when there is more than one.
// A new monument or version needs one line here. A page that sets window.cmp = {C, O} (camera, controls) hands its view to the next version in the address; with S (scene) too it gets the looks normal, mesh, clay (looks.js), and the links keep the look.
const M=[
['cetatuia-brasov','Cetățuia Brașov',[['scan.html','From the scan'],['index.html','From photos']]],
['tampa','Tâmpa'],
['cetatea-rasnov','Cetatea Râșnov',[['index.html','Model'],['scan.html','Photo scan']]],
['biertan','Biertan',[['index-2.html','Plain, detailed'],['index.html','Plain, first'],['drawing-2.html','Drawn, corrected'],['drawing.html','Drawn, first'],['plate.html','Painted']]],
['cazino-constanta','Cazinoul Constanța'],
['scans','Photo scans']];
const [dir,file]=location.pathname.split('/').slice(-2),here=file||'index.html',me=M.find(m=>m[0]==dir),V=me&&me[2]||[],url=f=>f=='index.html'?'':f,st=document.createElement('style'),bar=document.createElement('div');
st.textContent=`#ver{flex:none;background:#211813;color:#f3e6cb;font:15px/1.2 "Alegreya Sans",sans-serif}#ver div{display:flex;align-items:center;gap:2px;padding:0 10px;overflow-x:auto;white-space:nowrap;scrollbar-width:none}#ver div+div{background:#3a2a20}
#ver a{flex:none;color:inherit;text-decoration:none;padding:12px 10px;border-bottom:3px solid transparent}#ver div+div a{padding:11px 10px}#ver a:hover{text-decoration:underline}#ver a[aria-current]{border-color:#e08a4a;font-weight:700}#ver a:focus-visible{outline:2px solid #ffc48f;outline-offset:-2px}#ver .home{position:sticky;left:-10px;background:#211813;z-index:1;margin-right:12px;border-right:1px solid #f3e6cb40;padding-right:18px}`;
const row=(label,html)=>`<div role="navigation" aria-label="${label}">${html}</div>`,link=(href,on,name)=>`<a href="${href}"${on?` aria-current="${on}"`:''}>${name}</a>`;
bar.id='ver';
bar.innerHTML=row('Monuments','<a class="home" href="https://lab.gov2.ro/ro3d/">← ro3d</a>'+M.map(m=>link(`../${m[0]}/${m[2]?url(m[2][0][0]):''}`,m==me&&'true',m[1])).join(''))+(V.length?row('Versions of '+me[1],V.map(([f,n])=>link('../'+dir+'/'+url(f),f==here&&'page',n)).join('')):'');
document.head.append(st);document.body.prepend(bar);
for(const r of bar.children){const a=r.querySelector('[aria-current]');if(a)r.scrollLeft=a.offsetLeft-r.clientWidth/2+a.offsetWidth/2}
if(window.cmp?.S){const wait=setInterval(()=>{if(window.ready){clearInterval(wait);import('./looks.js')}},50);
bar.addEventListener('click',e=>{const a=e.target.closest('a:not(.home)');if(a)a.href=a.href.split('#')[0]+(window.look?'#m='+window.look:'')},true)}
const next=bar.children[1];
if(next){
next.addEventListener('click',e=>{const a=e.target.closest('a');if(!a||!window.ready||!window.cmp)return;const{C,O}=window.cmp;a.href=a.href.split('#')[0]+'#c='+[...C.position.toArray(),...O.target.toArray(),C.fov].map(x=>x.toFixed(1)).join(',')+(window.look?'&m='+window.look:'')},true);
const show=()=>{const m=location.hash.match(/^#c=([-\d.,]+)(?:&m=\w+)?$/),n=m?m[1].split(',').map(Number):[];if(n.length!=7||n.some(x=>!isFinite(x))||!window.cmp)return;const{C,O}=window.cmp;C.fov=n[6];C.updateProjectionMatrix();O.target.set(n[3],n[4],n[5]);C.position.set(n[0],n[1],n[2]);O.update();O.dispatchEvent({type:'change'});document.querySelectorAll('nav button[aria-pressed]').forEach(b=>b.setAttribute('aria-pressed','false'))};
const wait=setInterval(()=>{if(window.ready){clearInterval(wait);show()}},50);addEventListener('hashchange',show);
}
