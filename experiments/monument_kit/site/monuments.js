// The bar that links the monuments and ro3d.
const V=[['cetatea-rasnov/','Cetatea Râșnov'],['cetatea-rasnov/scan.html','Râșnov: photo scan'],['cetatuia-brasov/','Cetățuia'],['cazino-constanta/','Cazinoul Constanța'],['tampa/','Tâmpa'],['biertan/','Biertan']],st=document.createElement('style'),bar=document.createElement('div');
st.textContent=`#ver{flex:none;display:flex;align-items:center;gap:2px;padding:0 10px;background:#211813;color:#f3e6cb;font:15px/1.2 "Alegreya Sans",sans-serif;overflow-x:auto;white-space:nowrap}
#ver a{flex:none;color:inherit;text-decoration:none;padding:12px 10px;border-bottom:3px solid transparent}#ver a:hover{text-decoration:underline}#ver a[aria-current]{border-color:#e08a4a;font-weight:700}#ver a:focus-visible{outline:2px solid #ffc48f;outline-offset:-2px}#ver a:first-child{position:sticky;left:-10px;background:#211813;z-index:1;margin-right:12px;border-right:1px solid #f3e6cb40;padding-right:18px}`;
bar.id='ver';bar.setAttribute('role','navigation');bar.setAttribute('aria-label','Monuments');
bar.innerHTML='<a href="https://lab.gov2.ro/ro3d/">← ro3d</a>'+V.map(([f,n])=>`<a href="../${f}"${location.pathname.replace(/index\.html$/,'').endsWith('/'+f)?' aria-current="page"':''}>${n}</a>`).join('');
document.head.append(st);document.body.prepend(bar);
