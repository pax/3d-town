// The special projects: the only list of them. A new monument or version needs one entry here, then `node experiments/scene/build.mjs` (pictures and index.json).
// Monument: {id, name, place, keep, versions}. keep: all versions stand in the same place, so that a change of version keeps the camera.
// Version: {id, name, kind, theme, title, presets, credit}. kind: see stages.js. theme: the paper behind the model.
// Preset: [name, {az, el, d, f, t, sun}, caption]. az: where the camera stands, degrees from north; el: height angle; d: metres; f: field of view; t: target east, north, up; sun: azimuth.
const OSM='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, ODbL',BY='<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>',GED='Teren: GEDTM30, CC BY 4.0',COP='Copernicus GLO-30 © DLR/Airbus, furnizat prin COPERNICUS de UE și ESA';
const INP='Institutul Național al Patrimoniului',DRAG='Trage ca să rotești, derulează sau apropie degetele ca să mărești.';
const OLTEAN='Desen de referință: Radu Oltean, folosit cu permisiune.',OTTO='Fotografie de referință: Otto Schemmel.',MANNER='În maniera lui Radu Oltean, nu o lucrare a sa.';
const VLAD='„Cetatea Rasnov - Rasnov citadel - Romania” de <a href="https://sketchfab.com/3d-models/cetatea-rasnov-rasnov-citadel-romania-694c38aab24f44e281297aca1a6c13de">Popa Cristian Vlad</a>, '+BY;

const BYSA='<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>';
const BRAN='<a href="https://sketchfab.com/3d-models/bran-castle-romania-b90f2e25cfbd47ae9487e7db5a985abb">„Bran Castle - Romania”</a> de VibrantNebula ('+BYSA+'), făcută din filmul „Bran Castle, Romania (aerial view 4K)” de Alex -124';
const biertanPlain=[['Ansamblu',{az:150,el:24,d:330,f:26,t:[0,0,2],sun:200},DRAG],
['Ca în desen, din nord-vest',{az:313,el:42,d:400,f:22,t:[-2,2,-3],sun:250},'Partea pe care o desenează Radu Oltean în vederea sa din zbor, fără secțiune.'],
['Ca în fotografie, din est',{az:109.8,el:2.5,d:275,f:26,t:[6,12,7],sun:185},'Camera calculată a fotografiei de referință. De aici vin înălțimile bisericii și ale turnurilor.'],
['Biserica',{az:135,el:14,d:150,f:26,t:[2,0,13],sun:190},'Coama navei este la circa 33 m, streașina la circa 15 m deasupra curții.']];
const drawn=[['Vedere din zbor',{az:313,el:43,d:432,f:20,t:[-7,2,-5],sun:232},MANNER],['Din est',{az:112,el:7,d:275,f:24,t:[4,8,5],sun:172},MANNER],['Biserica',{az:140,el:24,d:165,f:24,t:[2,1,10],sun:195},MANNER]];
const towers=[['Turnul cu Ceas',-2,32,32],['Turnul Mausoleului',25,24,25],['Bastionul de est',23,-12,9],['Turnul Catolicilor',-1,-26,30],['Primăria Veche',-28.5,7.5,9],['Turnul Slăninii',-38,-34,14],['Turnul Porții',-31,-64,-5],['Turnul Țesătorilor',-54,-14,-4]];

// id: [name, place, title on Sketchfab, uid, author, triangles of the source in millions, size (longest side, height) in metres, azimuth of the first view, scale for the camera only: the size of the Corvin scan is not measured]
const SCANS={
sinagoga:['Sinagoga Beit Israel','Brașov','Sinagoga Belt Israel - Brașov','e16d4f4e82a3428f86c36b7d50a241c7',INP,'5,9 milioane',35,19,215],
'cazarma-neagra':['Cazarma Neagră','Brașov','Cazarma Neagră - Brașov','512b5af739d14537ad43af3fa9921c53',INP,'4,7 milioane',73,21,215],
graft:['Bastionul Graft','Brașov','Bastionul Graft - Brașov','48403030f2ca4efa8c09480f4c5c160f',INP,'0,9 milioane',17,17,305],
postavarilor:['Bastionul Postăvarilor','Brașov','Bastionul Postăvarilor - Brașov','0d8a75fb791c4b00934f4d20513a6040',INP,'1,5 milioane',20,17,215],
acarilor:['Turnul Acarilor','Brașov','Turnul Acarilor - Brașov','ec107bfc4c984918b51c07f981e6ab00',INP,'0,9 milioane',19,16,215],
pulberariei:['Turnul Pulberăriei','Brașov','Turnul pulberăriei - Brașov','341e09bdc53446d3b8f8aed41e40d6ec',INP,'0,5 milioane',16,16,215],
funarilor:['Turnul Funarilor','Brașov','Turnul Funarilor - Brașov','a09b352f764146c3832f8fccd714e7aa',INP,'0,5 milioane',13,14,215],
corvin:['Castelul Corvinilor','Hunedoara','Corvin Castle','283d96b4a33a46908b6eddab26f4e4d8','333DDD','1,8 milioane',140,57,215,10]};
const scanVersion=([id,[name,place,title,uid,who,mil,w,h,az,scale]])=>{const d=Math.max(Math.hypot(w,h)*2.1,h*3.3),p=(n,a,el,k,s='')=>[n,{az:a%360,el,d:d*k,f:26,t:[0,0,h*.52],sun:200},s];
return{id,name,place,title:name,kind:'scan',scan:`../scans/${id}.glb`,scale,near:6,
presets:[p('Ansamblu',az,24,1,`Scanare foto cu ${mil} de triunghiuri, redusă pentru web. ${DRAG}`),p('Față',az-35,8,.9),p('Dreapta',az+55,14,.9),p('Spate',az+180,20,1),p('De sus',az,62,1)],
credit:`Scanare: „${title}” de <a href="https://sketchfab.com/3d-models/none-${uid}">${who}</a>${who==INP?', realizată de SFX iReality Media':''}, ${BY}; simplificată${who==INP?', fără bază și sigle':''}.`}};

export const MONUMENTS=[
{id:'cetatuia-brasov',name:'Cetățuia Brașov',place:'Brașov',keep:true,versions:[
 {id:'scanare',name:'Din scanare',kind:'cetatuia-scan',title:'Cetățuia',presets:[
  ['Ansamblu',{az:215,el:27,d:270,f:26,t:[-1,-1,4],sun:225},'Cetățuia de pe dealul Straja, așa cum a înregistrat-o scanarea INP. '+DRAG],
  ['Poarta',{az:157,el:8,d:66,f:42,t:[7,-30,4],sun:205},'Corpul porții. Turnul porții are trei nișe pe console, deasupra intrării.'],
  ['Curtea rotundă',{az:215,el:44,d:78,f:30,t:[-1,-3,9],sun:215},'Curtea interioară, cu galeriile și fântâna.'],
  ['Cele două turnuri',{az:300,el:24,d:92,f:32,t:[-12,3,8],sun:250},'Cele două turnuri stau pe o terasă deasupra curții. O scară urcă până la ea.'],
  ['Bastionul de sud-vest',{az:232,el:14,d:92,f:34,t:[-14,-38,1],sun:225},'Bastion de cărămidă, cu o gheretă de strajă în vârf.'],
  ['De sus',{az:239.2,el:86,d:235,f:32,t:[-1,3,0],sun:200},'Planul: patru bastioane în jurul unei curți pătrate.'],
  ['Orașul',{az:300,el:15,d:760,f:32,t:[60,-60,-20],sun:240},'Clădirile stau pe contururile din OpenStreetMap. Înălțimile sunt estimări; cele din nord sunt presupuse.']],
  credit:`Scanare: „<a href="https://sketchfab.com/3d-models/cetatuia-brasov-68c5f515ae1c4707a2018e4f8ccf028b">Cetățuia Brașov</a>” de ${INP} (realizată de SFX iReality Media), ${BY}; îndreptată, redusă și recolorată. Hartă: ${OSM}. Înălțimile orașului: EUBUCCO v0.2, ODbL. ${GED}.`},
 {id:'model',name:'Din fotografii',kind:'plain',title:'Cetățuia',glb:'../cetatuia-brasov/cetatuia-1.glb',trees:'../cetatuia-brasov/trees-1.json',near:30,shadow:110,presets:[
  ['Ansamblu',{az:215,el:27,d:290,f:26,t:[-2,-2,1],sun:225},'Cetățuia de pe dealul Straja, din sud-vest. '+DRAG],
  ['Poarta, dinspre Tâmpa',{az:165.5,el:9.9,d:420,f:15,t:[0,-8,3],sun:200},'Direcția fotografiei de referință de pe Tâmpa. De aici vin înălțimile: streașina la 13 m și coama la 19 m deasupra drumului de la poartă.'],
  ['Curtea rotundă',{az:290,el:40,d:125,f:30,t:[-3,2,8],sun:235},'Curtea interioară cu galerii. Cele două turnuri stau pe o terasă, la circa 3 m deasupra curții.'],
  ['Bastionul de nord-vest',{az:282,el:30,d:210,f:28,t:[-10,2,0],sun:240},'Bastioane de cărămidă cu gherete de strajă și turnul de veghe de pe zidul de nord.'],
  ['De sus',{az:239.2,el:85,d:235,f:32,t:[-3,2,0],sun:200},'Vederea fotografiei din dronă care dă planul.'],
  ['Orașul',{az:300,el:15,d:760,f:32,t:[60,-60,-20],sun:240},'Clădirile stau pe contururile din OpenStreetMap. Înălțimile sunt estimări; cele din nord sunt presupuse.']],
  credit:`Hartă: ${OSM}. Înălțimile orașului: EUBUCCO v0.2, ODbL. ${GED}. Măsurat pe fotografii de <a href="https://commons.wikimedia.org/wiki/File:Cet%C4%83%C8%9Buia_Bra%C8%99ovului,_fotografiat%C4%83_iarna,_din_aeronav%C4%83.jpg">Neighbor’s goat</a> (CC BY-SA 4.0), <a href="https://commons.wikimedia.org/wiki/File:La_fortreso_de_Bra%C5%9Dovo,_14.jpeg">Aisano</a> (CC BY-SA 3.0) și alții.`}]},
{id:'tampa',name:'Tâmpa',place:'Brașov',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Tâmpa',glb:'../tampa/tampa.glb',trees:'../tampa/trees.json',presets:[
  ['Panoramic',{az:300,el:14,d:120,f:34,t:[144,54,12],sun:250},'Restaurantul Panoramic și antena. '+DRAG],
  ['Literele',{az:338,el:16,d:130,f:32,t:[-148,-58,4],sun:300},'Circa 41 m lungime, măsurată pe ortofotografia din 2017–2020.'],
  ['Din spate',{az:120,el:24,d:130,f:34,t:[144,54,14],sun:160},'Terasa, casa scării și antena.'],
  ['Dinspre oraș',{az:330,el:4,d:900,f:28,t:[0,0,-40],sun:280},'Ambele repere pe creastă, așa cum le vede Brașovul.'],
  ['De sus',{az:180,el:88,d:150,f:34,t:[144,54,10],sun:220},'Planul vine din OpenStreetMap și din ortofotografie.']],
  credit:`Hartă: ${OSM}. ${GED}; ${COP}. Planul și lungimea literelor: ortofoto © MApN/AIGA, CC BY 4.0.`}]},
{id:'cetatea-rasnov',name:'Cetatea Râșnov',place:'Râșnov',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Cetatea Râșnov',glb:'../cetatea-rasnov/cetatea-rasnov.glb',trees:'../cetatea-rasnov/trees.json',presets:[
  ['Ansamblu',{az:305,el:26,d:300,f:30,t:[-8,-2,24],sun:215},DRAG],
  ['Din sud',{az:172,el:12,d:270,f:30,t:[0,-6,24],sun:200},'Zidul lung de sud, între turnul triunghiular și Turnul Armelor.'],
  ['Barbacana mare',{az:118,el:24,d:190,f:34,t:[45,-8,22],sun:160},'Barbacana rotundă din fața Turnului Armelor și incinta de jos.'],
  ['Curtea',{az:225,el:40,d:130,f:32,t:[-30,-2,24],sun:200},'Incinta de vest, cu case lipite de zid.'],
  ['De sus',{az:180,el:88,d:360,f:30,t:[20,2,20],sun:220},'Planul vine din OpenStreetMap și dintr-o fotografie verticală.']],
  credit:`Înălțimi și acoperișuri măsurate pe: ${VLAD}. Hartă: ${OSM}. ${GED}; ${COP}.`},
 {id:'scanare',name:'Scanare foto',kind:'scan',title:'Cetatea Râșnov',scan:'../cetatea-rasnov/scan.glb',presets:[
  ['Ansamblu',{az:305,el:28,d:290,f:30,t:[-4,-2,28],sun:215},'Fotogrammetrie de Popa Cristian Vlad. '+DRAG],
  ['Din sud',{az:172,el:14,d:270,f:30,t:[0,-6,28],sun:200},'Zidul lung de sud, între turnul triunghiular și Turnul Armelor.'],
  ['Barbacana mare',{az:118,el:26,d:190,f:34,t:[45,-8,24],sun:160},'Barbacana rotundă din fața Turnului Armelor și incinta de jos.'],
  ['Curtea',{az:225,el:42,d:130,f:32,t:[-30,-2,28],sun:200},'Incinta de vest, cu case lipite de zid.'],
  ['De sus',{az:180,el:88,d:360,f:30,t:[20,2,20],sun:220},'Modelul a fost măsurat pe această vedere.']],
  credit:`Scanare: ${VLAD}; îndreptată, scalată, decupată și simplificată. Așezată cu: ${OSM}.`}]},
{id:'cetatea-fagaras',name:'Cetatea Făgăraș',place:'Făgăraș',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Cetatea Făgărașului',glb:'../cetatea-fagaras/cetatea-fagaras.glb',trees:'../cetatea-fagaras/trees.json',near:30,shadow:130,presets:[
  ['Ansamblu',{az:255,el:30,d:345,f:30,t:[0,0,4],sun:225},'Cetatea cu cele patru bastioane, în mijlocul șanțului cu apă. '+DRAG],
  ['Poarta',{az:112,el:24,d:190,f:34,t:[38,-8,6],sun:135},'Turnul porții, între aripa lungă cu acoperiș roșu și aripa scundă cu acoperiș cenușiu.'],
  ['Turnul zvelt',{az:250,el:15,d:135,f:32,t:[-32,-2,13],sun:235},'Turnul de vest: bază rotundă, etaje octogonale și un turnuleț pe colț. Vârful este la circa 31 m.'],
  ['Curtea',{az:20,el:52,d:150,f:30,t:[-7,6,6],sun:20},'Curtea interioară, cu două etaje de arcade pe aripa din sud-vest.'],
  ['Turnurile mari',{az:35,el:18,d:210,f:30,t:[4,18,10],sun:75},'Cele două turnuri mari și turnul de pe latura de nord.'],
  ['De sus',{az:180,el:88,d:470,f:30,t:[0,0,0],sun:215},'Planul vine din OpenStreetMap și din imagini de sus.'],
  ['Catedrala',{az:245,el:13,d:145,f:32,t:[-77,-162,20],sun:245},'Catedrala ortodoxă Sfântul Ioan Botezătorul. Are cupole aurite și circa 50 m cu crucea.'],
  ['Amândouă',{az:232,el:19,d:400,f:30,t:[-42,-88,8],sun:235},'Catedrala și cetatea. Între ele sunt circa 180 m și șanțul cu apă.']],
  credit:`Hartă: ${OSM}. Înălțimile caselor: OSM și EUBUCCO v0.2, ODbL. Forme și înălțimi măsurate pe capturi ale modelelor 3D publicate pe Sketchfab de FAE_Drones („3D Fagaras Fortress”) și OpenMVS („Făgăraș Citadel”) și pe o fotografie din dronă de autor necunoscut; capturile și fotografia nu sunt publicate. Culorile, ferestrele și copacii sunt estimate. Catedrala: formele sunt măsurate pe patru fotografii de autori necunoscuți, care nu sunt publicate; înălțimea de 50 m cu crucea vine din presa locală (Bună Ziua Făgăraș; Adevărul, 2015).`}]},
{id:'cetatea-suceava',name:'Cetatea de Scaun a Sucevei',place:'Suceava',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Cetatea de Scaun a Sucevei',glb:'../cetatea-suceava/cetatea-suceava.glb',trees:'../cetatea-suceava/trees.json',near:25,shadow:120,presets:[
  ['Ansamblu',{az:112,el:33,d:250,f:30,t:[2,-4,-2],sun:150},'Cetatea pe pintenul de deasupra orașului, cu șanțul de apărare și podul. '+DRAG],
  ['Intrarea',{az:80,el:29,d:145,f:32,t:[47,20,0],sun:110},'Podul pe stâlpi de piatră duce la bastionul de nord-est.'],
  ['Turnul acoperit',{az:104,el:20,d:92,f:34,t:[24,9,7],sun:125},'Turnul cu acoperiș piramidal și poarta cu arc a fortului. Vârful este la circa 20 m peste curte.'],
  ['Bastioanele de sud',{az:148,el:25,d:165,f:30,t:[8,-36,-3],sun:185},'Zidul de incintă, cu bastioane semicirculare. De pe fundul șanțului are între 8 și 13 m.'],
  ['Curtea',{az:145,el:52,d:125,f:30,t:[0,-2,2],sun:170},'Fortul interior: camere fără acoperiș, turnuri pătrate și curtea cu un copac.'],
  ['Zidul de vest',{az:65,el:38,d:125,f:30,t:[-30,-14,1],sun:80},'Zidul curb de vest are două rânduri de ziduri.'],
  ['Dinspre oraș',{az:292,el:10,d:330,f:30,t:[0,0,-6],sun:265},'Versantul împădurit dinspre oraș. O parte din latura de nord a fortului s-a prăbușit în 1684 și nu a fost refăcută.'],
  ['De sus',{az:180,el:88,d:340,f:30,t:[4,-4,0],sun:215},'Planul vine din OpenStreetMap, din planul expus în muzeu și dintr-o fotografie din dronă.']],
  credit:`Hartă: ${OSM}. ${GED}. Ziduri trasate și măsurate pe o fotografie aeriană din 2019 și pe alte fotografii de autori în parte necunoscuți; planul cetății vine dintr-un panou de muzeu. Fotografiile și planul nu sunt publicate. Înălțimile zidurilor, culorile, copacii și o parte din înălțimile caselor sunt estimate.`}]},
{id:'biertan',name:'Biertan',place:'Biertan',keep:true,versions:[
 {id:'model',name:'Model detaliat',kind:'plain',title:'Biertan',glb:'../biertan/biertan-2.glb',trees:'../biertan/trees-2.json',presets:[...biertanPlain,
  ['Piața, din nord-vest',{az:335,el:9,d:165,f:36,t:[-14,28,2],sun:262},'Primăria veche, zidul de vest și scara acoperită, măsurate pe a doua fotografie.'],
  ['Valea',{az:55,el:9,d:620,f:26,t:[0,0,6],sun:140},'Dealuri și păduri din date deschise de teren. Casele stau pe planurile lor reale; înălțimile sunt presupuse.']],
  credit:`${OLTEAN} ${OTTO} Hartă: ${OSM}. ${GED}.`},
 {id:'model-1',name:'Primul model',kind:'first',title:'Biertan',theme:'sand',glb:'../biertan/biertan.glb',presets:[...biertanPlain,
  ['Poarta',{az:275,el:18,d:230,f:28,t:[-20,5,2],sun:240},'Partea cea mai nesigură: înălțimile vin din desen, nu dintr-o fotografie.']],
  credit:`${OLTEAN} ${OTTO} Hartă: ${OSM}.`},
 {id:'desen',name:'Desenat',kind:'drawn',title:'Biertan',theme:'paper',labels:towers,presets:[...drawn,
  ['Poarta',{az:268,el:24,d:232,f:24,t:[-20,0,5],sun:215},MANNER],['Clopotnița și scara',{az:338,el:20,d:120,f:24,t:[8,40,3],sun:262},MANNER]],
  credit:`${MANNER} ${OTTO} Hartă: ${OSM}.`},
 {id:'desen-1',name:'Primul desen',kind:'drawn-1',title:'Biertan',theme:'paper',labels:towers,presets:[...drawn,
  ['Poarta',{az:268,el:24,d:215,f:24,t:[-20,4,0],sun:215},MANNER],['Țigle și tuș',{az:325,el:26,d:88,f:24,t:[2,28,8],sun:240},MANNER]],
  credit:`${MANNER} ${OTTO} Hartă: ${OSM}.`},
 {id:'pictat',name:'Pictat',kind:'painted',title:'Biserica-cetate din Biertan',theme:'dark',presets:[
  ['Valea',{az:52,el:8,d:430,f:27,t:[-4,2,22],sun:122,sh:33},MANNER],['De sus',{az:318,el:38,d:430,f:23,t:[-4,3,-5],sun:246,sh:34},MANNER],['Biserica',{az:128,el:17,d:215,f:25,t:[2,-2,10],sun:192},MANNER],
  ['Piața',{az:332,el:10,d:175,f:34,t:[-14,28,1],sun:262,sh:30},MANNER],['Clopotnița și scara',{az:338,el:20,d:120,f:25,t:[8,40,3],sun:262},MANNER]],
  credit:`${MANNER} ${OTTO} Hartă: ${OSM}. ${GED}.`}]},
{id:'cazino-constanta',name:'Cazinoul Constanța',place:'Constanța',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Cazinoul Constanța',glb:'../cazino-constanta/cazino-constanta.glb',trees:'../cazino-constanta/trees.json',presets:[
  ['Ansamblu',{az:285,el:22,d:135,f:30,t:[0,0,9],sun:290},DRAG],
  ['Din piață',{az:316,el:5,d:62,f:46,t:[0,2,10.5],sun:300},'Arcada, terasa de deasupra și marea fereastră-scoică a sălii.'],
  ['Pavilionul de sud-vest',{az:236,el:7,d:75,f:32,t:[-11,-8,9.5],sun:235},'A doua fereastră mare, între doi contraforți curbați.'],
  ['Restaurantul și cupola',{az:30,el:14,d:100,f:30,t:[8,4,9],sun:85},'Bovindourile rotunde, cupola de sticlă și frontonul mare din spate.'],
  ['Dinspre mare',{az:150,el:10,d:135,f:30,t:[2,-4,7],sun:165},'Câte cinci ferestre înalte pe etaj privesc peste dig.'],
  ['De sus',{az:328.5,el:88,d:190,f:30,t:[0,0,5],sun:290},'Planul vine din OpenStreetMap și din nouă fotografii cu camera calculată.']],
  credit:`Hartă: ${OSM}. Înălțimile caselor: OSM și EUBUCCO, ODbL. ${GED}.`}]},
{id:'castelul-bran',name:'Castelul Bran',place:'Bran',keep:true,versions:[
 {id:'model',name:'Model',kind:'plain',title:'Castelul Bran',glb:'../castelul-bran/castelul-bran.glb',trees:'../castelul-bran/trees.json',near:20,shadow:90,presets:[
  ['Ansamblu',{az:232,el:27,d:200,f:30,t:[-6,10,0],sun:230},'Castelul pe stânca lui, deasupra drumului spre pasul Bran. '+DRAG],
  ['Din parc',{az:23,el:3,d:125,f:34,t:[-2,16,0],sun:65},'Vederea cunoscută, din parc: turnul mare cu creneluri, iar jos casa din lemn.'],
  ['Intrarea',{az:128,el:20,d:105,f:34,t:[9,-1,-2],sun:135},'Scara de piatră urcă spre ușă, lângă turnul pătrat. La filmare, zidul de aici era sub schele.'],
  ['Curtea',{az:195,el:56,d:78,f:34,t:[-10,15,3],sun:200},'Curtea interioară: galerii de lemn, arcade, fântâna și turnul rotund.'],
  ['Turnul rotund',{az:272,el:14,d:105,f:32,t:[-22,17,5],sun:255},'Turnul rotund și bastionul de vest.'],
  ['Turnul mare de piatră',{az:135,el:24,d:130,f:32,t:[8,4,5],sun:150},'Turnul pătrat din blocuri de piatră, cu acoperiș în patru ape.'],
  ['Din nord',{az:338,el:16,d:150,f:32,t:[-8,20,4],sun:305},'Zidul de nord și cele două fronturi cu creneluri și arcade.'],
  ['De sus',{az:180,el:88,d:215,f:30,t:[-4,12,0],sun:225},'Planul vine din scanare și din OpenStreetMap.']],
  credit:`Model derivat din scanarea ${BRAN}; modificată: îndreptată, scalată, măsurată și redesenată. Acest model are aceeași licență, ${BYSA}. Hartă: ${OSM}. ${GED}. Verificat pe fotografii de Prymasal (CC BY-SA 4.0) și Michal Gorski (CC BY-SA 3.0) de pe Wikimedia Commons. Casele din jur și copacii sunt estimate.`},
 {id:'scanare',name:'Scanare',kind:'scan',title:'Castelul Bran',scan:'../castelul-bran/scan.glb',near:20,presets:[
  ['Ansamblu',{az:232,el:27,d:200,f:30,t:[-6,10,0],sun:230},'Scanare din filmare aeriană, de VibrantNebula. Schela de pe latura de sud era acolo la filmare. '+DRAG],
  ['Din parc',{az:23,el:3,d:125,f:34,t:[-2,16,0],sun:65},'Vederea cunoscută, din parc.'],
  ['Intrarea',{az:128,el:22,d:105,f:34,t:[9,-1,-2],sun:135},'Latura de sud-est, cu schela.'],
  ['Curtea',{az:195,el:56,d:78,f:34,t:[-10,15,3],sun:200},'Curtea interioară.'],
  ['De sus',{az:180,el:88,d:215,f:30,t:[-4,12,0],sun:225},'Modelul a fost măsurat pe această vedere.']],
  credit:`Scanare: ${BRAN}; îndreptată, scalată, simplificată, cu textura micșorată; aceeași licență, ${BYSA}. Așezată cu: ${OSM}.`}]},
{id:'castelul-cantacuzino',name:'Castelul Cantacuzino',place:'Bușteni',keep:true,versions:[
 {id:'scanare',name:'Scanare foto',kind:'scan',title:'Castelul Cantacuzino',scan:'../castelul-cantacuzino/scan.glb',near:20,presets:[
  ['Ansamblu',{az:285,el:26,d:240,f:30,t:[-6,-8,14],sun:260},'Castelul cu parcul din jur, scanat de Dok11. Bannerul și cortul din curte erau acolo la filmare. '+DRAG],
  ['Fațada',{az:262,el:12,d:145,f:32,t:[-14,-18,20],sun:250},'Fațada dinspre vale, cu loggia și turnul.'],
  ['Curtea',{az:262,el:52,d:135,f:32,t:[10,6,10],sun:250},'Curtea interioară, cu fântâna. Cortul transparent este temporar.'],
  ['De sus',{az:270,el:88,d:300,f:30,t:[-4,-4,10],sun:220},'Planul castelului, cu terasele dinspre vale.']],
  credit:`Scanare: „<a href="https://sketchfab.com/3d-models/cantacuzino-castle-nevermore-wednesday-0479c4bc1fd24bccb85ca87d0bfe90a7">Cantacuzino Castle (Nevermore, Wednesday)</a>” de Dok11, ${BY}; modificată: decupată și simplificată, întoarsă și scalată. Așezată cu: ${OSM}.`}]},
{id:'cetatea-rupea',name:'Cetatea Rupea',place:'Rupea',keep:true,versions:[
 {id:'scanare',name:'Scanare foto',kind:'scan',title:'Cetatea Rupea',scan:'../cetatea-rupea/scan.glb',near:30,presets:[
  ['Ansamblu',{az:295,el:27,d:330,f:30,t:[0,0,18],sun:250},'Cetatea de pe deal, așa cum era în 2014, scanată de FAE_Drones. '+DRAG],
  ['Cetatea de sus',{az:110,el:24,d:200,f:32,t:[2,-52,32],sun:140},'Incinta de sus, pe stâncă.'],
  ['Poarta',{az:8,el:16,d:210,f:32,t:[6,66,10],sun:30},'Intrarea dinspre nord, cu turnurile și curtea de jos.'],
  ['De sus',{az:180,el:88,d:420,f:30,t:[2,0,15],sun:220},'Incintele urcă de la poartă până pe vârful dealului.']],
  credit:`Scanare: „<a href="https://sketchfab.com/3d-models/medieval-rupea-fortress-cetatea-rupea-2014-4ba1548845ad4e2ea92c4bcf43188ea4">Medieval Rupea fortress- Cetatea Rupea 2014</a>” de FAE_Drones, ${BY}; modificată: decupată și simplificată, îndreptată, întoarsă și scalată. Așezată cu: ${OSM}. Îndreptată după: ${COP}.`}]},
{id:'biserica-prejmer',name:'Biserica din Prejmer',place:'Prejmer',keep:true,versions:[
 {id:'scanare',name:'Scanare foto',kind:'scan',title:'Biserica din Prejmer',scan:'../biserica-prejmer/scan.glb',near:20,presets:[
  ['Ansamblu',{az:200,el:34,d:210,f:30,t:[-4,-22,6],sun:200},'Biserica fortificată, scanată pentru Institutul Național al Patrimoniului. '+DRAG],
  ['Biserica',{az:128,el:36,d:120,f:32,t:[0,0,14],sun:150},'Biserica în formă de cruce, cu turnul octogonal. În curte scanarea are goluri.'],
  ['Zidul',{az:65,el:14,d:150,f:32,t:[0,0,8],sun:80},'Zidul de incintă văruit, cu guri de tragere și turnulețe.'],
  ['De sus',{az:180,el:88,d:270,f:30,t:[-4,-24,5],sun:220},'Incinta rotundă și intrarea lungă dinspre sud.']],
  credit:`Scanare: „<a href="https://sketchfab.com/3d-models/biserica-fortificata-de-la-prejmer-d5ac918d893c4e308ef05654bbca26dc">Biserica fortificata de la Prejmer</a>” de ${INP}, ${BY}; modificată: decupată și simplificată, întoarsă și scalată, fără copacii și soclul adăugate. Așezată cu: ${OSM}.`}]},
{id:'scanari',name:'Scanări foto',place:'Brașov și Hunedoara',keep:false,versions:Object.entries(SCANS).map(scanVersion)}];

/** The small list for the ro3d landing and menu (index.json, written by build.mjs). */
export const INDEX=MONUMENTS.map(m=>({id:m.id,name:m.name,place:m.place,thumb:`thumbs/${m.id}-${m.versions[0].id}.webp`,versions:m.versions.length}));
