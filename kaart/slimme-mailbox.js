// Zo werkt het in 3D: slimme-mailbox
(()=>{const{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},EN=document.documentElement.lang==='en',T=(nl,en)=>EN?en:nl;
const BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',LA='#F7C46A',RD='#E5484D',N='#1E3A5F',GY='#9FB6CC',VI='#BFE3F7',HOUT='#C98F52',INKT='#4A2F00';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
const donker=k=>k.k.grond==='#2C5480',derde=k=>donker(k)?'#E7ECF3':N;
const stp=(L,t,bij)=>L.map(([naam,zin],i)=>({naam,zin,t:t[i],bij:bij[i]}));
const VK=EN?[['Explain','During the work or afterwards.'],['Transcribe','Speech recognition turns it into text.'],['Organise','A local AI model turns it into steps.'],['Check','The employee corrects and approves.'],['Use','As a work instruction for colleagues.']]
 :[['Vertellen','Tijdens het werk of erna.'],['Uitschrijven','Spraakherkenning maakt er tekst van.'],['Ordenen','Een lokaal AI-model maakt er stappen van.'],['Nakijken','De medewerker verbetert en keurt goed.'],['Gebruiken','Als werkinstructie voor collega\'s.']];
const MB=EN?[['Receive','All email arrives at one address.'],['Sort','A local AI model picks the team, without internet.'],['Check','Fixed rules without AI look along.'],['Draft','Based on your standard answers.'],['Send','Always done by an employee.']]
 :[['Binnen','Alle mail komt binnen op één adres.'],['Sorteren','Een lokaal AI-model kiest het team, zonder internet.'],['Controleren','Vaste regels zonder AI kijken mee.'],['Concept','Op basis van uw vaste antwoorden.'],['Versturen','Dat doet altijd een medewerker.']];
const TEAM=['Service','Planning',T('Administratie','Administration')],SPOED=T('Spoed','Urgent'),GEEN=T('Zonder internet','Without internet'),LOK=T('Lokale AI','Local AI');
// rond plaatje met een teken, altijd naar de kijker gericht
const badge=(k,p,r,teken,vul,ink,al=1,voor=1.2)=>{if(al<=.02)return;k.zet(3,k.P(...p)[2]+voor,()=>{const g=k.g,q=k.P(...p),R=r*k.S*Math.min(1,.6+.4*al);g.save();g.globalAlpha=Math.min(1,al);g.shadowColor='rgba(5,15,30,.3)';g.shadowBlur=R*.7;g.shadowOffsetY=R*.2;g.fillStyle=vul;g.beginPath();g.arc(q[0],q[1],R,0,7);g.fill();g.shadowColor='transparent';g.strokeStyle=ink;g.lineWidth=R*.26;g.lineCap=g.lineJoin='round';g.beginPath();
 if(teken==='v'){g.moveTo(q[0]-R*.42,q[1]+R*.04);g.lineTo(q[0]-R*.1,q[1]+R*.36);g.lineTo(q[0]+R*.44,q[1]-R*.3);g.stroke()}
 else if(teken==='x'){g.moveTo(q[0]-R*.34,q[1]-R*.34);g.lineTo(q[0]+R*.34,q[1]+R*.34);g.moveTo(q[0]+R*.34,q[1]-R*.34);g.lineTo(q[0]-R*.34,q[1]+R*.34);g.stroke()}
 else{g.fillStyle=ink;g.font=`700 ${R*1.3}px Inter, Arial, sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText(teken,q[0],q[1]+R*.08)}g.restore()})};
// vel plat op tafel; r = regels [u,v,breedte,kleur,hoogte], alles groeit met p
const plat=(k,x,y,z,w,d,r,p=1,o={})=>k.blok(x,y,z,w,d,.05,o.kleur||'#FFFFFF',{...o,slag:o.slag??1,deco:r.map((q,i)=>['top',q[0],q[1],q[2]*kl(p*r.length-i),q[4]||.035,q[3]])});
// liggende envelop
const env=(k,x,y,z,o={})=>{const s=o.s||1,w=.84*s,d=.56*s,al=o.al??1,a=o.a||0,vr=o.voor??.5;if(al<=.02)return;k.blok(x,y,z,w,d,.07*s,o.kleur||'#FFFFFF',{a,al,slag:z>.5||o.slag===0?0:1,zweef:z>.5,voor:vr,gloed:.3});
 k.zet(3,k.P(x,y,z+.035)[2]+vr+.02,()=>{const c=Math.cos(a),n=Math.sin(a),R=(p,q)=>k.P(x+p*c-q*n,y+p*n+q*c,z+.075*s),g=k.g,A=R(-w/2,-d/2),B=R(0,d*.1),C=R(w/2,-d/2);g.save();g.globalAlpha=al;g.strokeStyle=o.lijn||'#7F97B0';g.lineWidth=Math.max(1,k.S*.035*s);g.lineJoin='round';g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.lineTo(C[0],C[1]);g.stroke();
  if(o.merk){const M=R(w*.28,d*.24);g.fillStyle=o.merk;g.beginPath();g.arc(M[0],M[1],k.S*.075*s,0,7);g.fill()}g.restore()})};
// staande envelop, voorkant naar de kijker
const envS=(k,x,y,z,o={})=>{const s=o.s||1,w=.8*s,h=.54*s,al=o.al??1,vr=o.voor??.6;if(al<=.02)return;k.blok(x,y,z,w,.06,h,o.kleur||'#FFFFFF',{al,slag:0,zweef:1,voor:vr,gloed:.3});
 k.zet(3,k.P(x,y,z+h/2)[2]+vr+.02,()=>{const g=k.g,A=k.P(x-w/2,y+.035,z+h),B=k.P(x,y+.035,z+h*.42),C=k.P(x+w/2,y+.035,z+h);g.save();g.globalAlpha=al;g.strokeStyle=o.lijn||'#7F97B0';g.lineWidth=Math.max(1,k.S*.035*s);g.lineJoin='round';g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.lineTo(C[0],C[1]);g.stroke();if(o.merk){const M=k.P(x+w*.28,y+.035,z+h*.24);g.fillStyle=o.merk;g.beginPath();g.arc(M[0],M[1],k.S*.075*s,0,7);g.fill()}g.restore()})};
// naambord: blok met tekst op de voorkant
const bord=(k,x,y,z,b,tekst,kleur,ink,o={})=>{const al=o.al??1,h=o.h||.6,vr=o.voor??.6;if(al<=.02)return;k.blok(x,y,z,b,o.d||.16,h,kleur,{al,voor:vr,slag:z>.4||o.slag===0?0:1,zweef:z>.4});if(al>.6)k.schrift([x-b/2,y+(o.d||.16)/2,z+h],[1,0,0],[0,0,-1],b,h,tekst,ink,3,k.P(x,y,z+h/2)[2]+vr+.02,o.gew||700)};
// wolk met een kruis: geen verbinding met internet
const wolk=(k,x,y,z,s=1)=>{for(const q of[[0,0,.44],[-.46,-.1,.31],[.48,-.12,.33],[.14,.24,.3]])k.bol(x+q[0]*s,y,z+q[1]*s,q[2]*s,donker(k)?'#C9D6E4':'#B7C7D8',{voor:.3})};
const geen=(k,a,b,t)=>{k.lijn([a,b],donker(k)?'rgba(255,255,255,.55)':'rgba(30,58,95,.45)',.05,3.4,0);badge(k,[mix(a[0],b[0],.5),mix(a[1],b[1],.5),mix(a[2],b[2],.5)],.24,'x',AM,INKT,1,2)};
// kast met lichtjes: de lokale AI
const kast=(k,x,y,t,aan,o={})=>k.blok(x,y,o.z||0,o.w||1.3,o.d||1,o.h||1.7,N,{voor:o.voor,slag:o.slag,deco:[0,1,2,3].flatMap(i=>[['zij',.12,.1+i*.21,.76,.14,'#0F2440',1],['zij',.18,.145+i*.21,.1+.5*((Math.sin(t*(aan?5:1.6)+i*2)+1)/2),.05,aan?LS:'#3F6A93',1]])});
const machine=(k,x,y,kleur)=>{k.blok(x,y,0,1.9,1.3,1.45,k.k.wit,{deco:[['front',.1,.14,.36,.42,'#173252',1],['front',.56,.14,.3,.14,kleur,1],['front',.56,.36,.3,.14,AM,1],['front',.1,.7,.8,.14,'#8CA3BA',1]]});k.cil(x+.55,y-.25,1.45,.2,.55,.2,'#8CA3BA')};
// werkinstructie op een staand vel: ruwe tekst of drie genummerde stappen
const ruw=p=>[0,1,2,3,4].map(i=>['front',.14,.14+i*.16,[.72,.6,.7,.5,.66][i]*kl(p*5-i),.07,GY]);
const stap3=(c2,kop)=>[...(kop?[['front',.12,.05,.44,.08,kop]]:[]),...[0,1,2].flatMap(i=>[['front',.12,.2+i*.25,.16,.15,BL],['front',.36,.235+i*.25,.5,.08,i===1&&c2?c2:GY]])];

{const BX=[-1.15,1.2,3.55],BY=.6,IN=[-5.25,.4],PC=[-3.1,-1.9],NAAR=[1,0,2,1,2],KT=[SK,BL,LG];
const bak=(k,x,y,w,d,kleur,top)=>{k.blok(x,y,0,w,d,.12,kleur,{top});for(const s of[-1,1])k.blok(x+s*(w/2-.07),y,0,.14,d,.36,kleur,{slag:0,top:SK});k.blok(x,y-d/2+.07,0,w,.14,.36,kleur,{slag:0,top:SK})};
S['slimme-mailbox']={titel:T('De postbakjes','The mail trays'),duur:15.5,maat:[13.6,5.5],pitch:.74,yaw:-.22,stil:7.6,stappen:stp(MB,[0,2.8,5.8,8.6,11.8],[[IN[0],-1.1,.5],[PC[0],PC[1],1.5],[1.2,-2.3,.4],[5.85,-.75,.3],[6.1,-2.2,1.5]]),
teken(k,t){k.eiland(0,.1,14.2,5.7,.35,false);const uit=1-Z(t,14.8,15.4),ink=donker(k)?VI:N;
 // één postvak
 bak(k,IN[0],IN[1],1.9,2.6,BL,'#0B4E7C');k.schrift([IN[0]-.95,IN[1]+1.4,.01],[1,0,0],[0,1,0],1.9,.46,'info@',ink,1.3,0,700);
 // de lokale AI, zonder internet
 const ai=tus(t,2.9,5.8);kast(k,PC[0],PC[1],t,ai>.3,{w:1.2,d:.9,h:1.05});k.schrift([PC[0]-1.2,PC[1]+.55,.01],[1,0,0],[0,1,0],2.4,.4,GEEN,ink,1.3,0,650);
 // per team een bakje
 BX.forEach((x,i)=>{bak(k,x,BY,1.9,2.4,'#31557F','#24476E');k.blok(x,BY+1.13,0,1.9,.12,.36,KT[i],{slag:0});k.schrift([x-.95,BY+1.3,.01],[1,0,0],[0,1,0],1.9,.42,TEAM[i],ink,1.3,0,700)});
 // de mails: eerst in het postvak, dan langs de AI naar het bakje
 for(let j=0;j<5;j++){const i=NAAR[j],in_=Z(t,.3+j*.42,.9+j*.42),f=Z(t,3.1+j*.5,4.2+j*.5),A=[IN[0]+.12*Math.sin(j*2.3),IN[1]+.25*Math.cos(j*1.7),.14+j*.08],M=[PC[0],PC[1]+.3,1.5],B=[BX[i]+(j>2?.15:-.1),BY+(j>2?.35:-.2),.14+(j>2?.08:0)];if(in_<=0)continue;
  const q=f<=0?[A[0],A[1],A[2]+2.2*(1-in_)]:f<.5?boog(A,M,f*2,.5):boog(M,B,f*2-1,.5),spoed=j===1&&t>6.9;if(j===0&&t>9)continue;
  env(k,...q,{s:1.25,al:in_*uit,a:f>=1?.1*(j-2):.5*Math.sin(j*1.9),merk:f>.5?KT[i]:null,kleur:spoed?'#FFE2AE':'#FFFFFF',slag:f>0&&f<1?0:1,voor:f>0&&f<1?2:.5+j*.05})}
 // vaste regels: een lijst die wordt afgevinkt en een lichtbalk over de bakjes
 const rg=i=>Z(t,6+i*.5,6.4+i*.5);plat(k,1.2,-2.3,0,3,1.15,[0,1,2].flatMap(i=>[[.06,.14+i*.28,.07,rg(i)>.5?GR:'#C5D3E0',.16],[.17,.17+i*.28,.7,'#7C98B5',.1]]),1);
 const sc=tus(t,5.9,8.4);if(sc>0){const x=mix(-2.3,4.7,Z(t,6,8.2));k.blok(x,BY,.5,.16,2.7,.12,SK,{slag:0,zweef:1,voor:2.5,al:sc});k.zet(3.9,0,()=>k.poly([[x-.3,BY-1.2,.2],[x+.3,BY-1.2,.2],[x+.3,BY+1.2,.2],[x-.3,BY+1.2,.2]],`rgba(56,189,248,${.4*sc})`))}
 if(t>6.9){badge(k,[BX[0]+.75,BY-1,.6],.3,'!',AM,INKT,Z(t,6.9,7.3)*uit,2.5);if(t<8.6)k.tekst={p:[BX[0],BY-.3,.5],t:SPOED,c:'goud'}}
 // het concept komt uit de map met vaste antwoorden
 k.blok(5.85,-2.05,0,1.5,1,.34,BL,{deco:[['top',.08,.12,.5,.14,'#fff'],['top',.08,.4,.84,.08,LS],['top',.08,.6,.7,.08,LS]]});
 const op=Z(t,8.7,9.5),weg=Z(t,13,14.3),v=boog([5.85,-2.05,.36],[5.85,.75,0],op,.9);
 if(op>0&&weg<=0)plat(k,v[0],v[1],v[2],1.8,2.3,[[.12,.1,.4,BL,.05],[.12,.24,.74,'#7C98B5',.04],[.12,.36,.6,'#7C98B5',.04],[.12,.48,.7,'#7C98B5',.04],[.12,.6,.5,'#7C98B5',.04],[.12,.84,.3*Z(t,12.3,12.7),GR,.05]],op<1?0:Z(t,9.6,11.5),{al:uit,voor:op<1?1.5:.2,slag:op<1?0:1,zweef:op<1});
 // versturen doet de medewerker
 k.pop(6.4,-.95+2.9*0,BL,0);if(t>11.9&&t<12.8){const x=5.85-.9+1.8*mix(.2,.45,Z(t,12,12.7)),y=.75-1.15+2.3*.86;k.lijn([[x,y,.1],[x+.35,y+.12,1.1]],AM,.13,3.8);k.lijn([[x,y,.08],[x+.04,y+.01,.22]],N,.09,3.81)}
 badge(k,[6.6,-.2,.5],.3,'v',GR,'#fff',Z(t,12.6,13)*(1-Z(t,13.2,13.6)),2.5);if(weg>0){const q=boog([5.85,.75,.1],[7.3,-1.2,2.6],weg,.6);env(k,...q,{s:1.5,al:(1-Z(t,14,14.3))*uit,merk:GR,slag:0,voor:3})}}}}
})();
