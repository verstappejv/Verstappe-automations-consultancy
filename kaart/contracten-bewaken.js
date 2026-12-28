// Zo werkt het in 3D: contracten-bewaken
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


// De jaarbalk: contracten gaan langs de lokale AI en komen op de maand te staan waarin de laatste opzegdag valt.
{const MX=i=>-1.55+i*.69,MY=1.75,AI=[-3.75,-1.65],ST=[-5.6,.55],PL=[[3,.1],[6,.1],[9,.1]],MA=['J','F','M','A','M','J','J','A','S','O','N','D'],KL3=[SK,BL,LG];
S['contracten-bewaken']={titel:T('De jaarbalk','The year bar'),duur:17,maat:[14,5.4],pitch:.7,yaw:-.18,stil:15.2,stappen:stp([[T('Lezen','Read'),''],[T('Controleren','Check'),''],[T('Uitrekenen','Calculate'),''],[T('Goedkeuren','Approve'),''],[T('Waarschuwen','Warn'),'']],[0,3.8,6.6,9.6,12.2],[[AI[0],AI[1],1.55],[MX(1),-.6,1.0],[MX(7),2.92,.02],[MX(9)+1.55,-.75,1.35],[MX(2.6),2.92,.02]]),
teken(k,t){k.eiland(0,.1,14.6,5.7,.35,false);const uit=1-Z(t,16.2,16.8),ink=donker(k)?VI:N;
 // map met contracten
 k.blok(ST[0],ST[1],0,1.9,2.5,.14,HOUT);k.schrift([ST[0]-1.1,ST[1]+1.32,.01],[1,0,0],[0,1,0],2.2,.42,T('Contracten','Contracts'),ink,1.3,0,700);
 kast(k,AI[0],AI[1],t,t<4.2,{w:1.35,d:.9,h:1.1});k.schrift([AI[0]-1.3,AI[1]+.55,.01],[1,0,0],[0,1,0],2.6,.4,LOK,ink,1.3,0,650);
 // twaalf maanden
 const dag=t<12.2?0:mix(0,2.25,Z(t,12.3,14.3)),warn=Z(t,14.2,14.7)*uit;
 for(let i=0;i<12;i++){const j=PL.findIndex(p=>p[0]===i),r=j>=0?Z(t,7+j*.6,7.5+j*.6)*uit:0,am=i===3&&warn>.3,c=am?AM:r>.4?(j===2&&t<10.9?AM:KL3[j]):i%2?'#DCE8F2':'#EDF4FA';k.blok(MX(i),MY,0,.62,.95,.13+.16*r,c,{voor:.1});k.schrift([MX(i)-.31,MY-.24,.14+.16*r],[1,0,0],[0,1,0],.62,.5,MA[i],r>.4&&!am&&j<2&&j!==0?'#fff':N,3.4,null,700)}
 // de contracten: stapel, langs de AI, naar hun plek
 PL.forEach(([m,y],j)=>{const f=Z(t,.5+j*.75,2.3+j*.75),A=[ST[0]+.1*j-.1,ST[1]-.1*j,.2+.09*(2-j)],M=[AI[0],AI[1]+.45,1.6],B=[MX(m),y-.25,.02],rk=Z(t,7+j*.6,7.6+j*.6);
  const tw=j===2,klaar=tw?Z(t,10.6,11):1;
  if(f<=0)plat(k,A[0],A[1],A[2],1.35,1.85,[[.12,.12,.45,KL3[j],.08],[.12,.32,.74,GY,.05],[.12,.46,.6,GY,.05],[.12,.6,.7,GY,.05]],1,{slag:0,voor:.1*(3-j),al:1});
  else{const q=f<.5?boog(A,M,f*2,.6):boog(M,B,f*2-1,.9);if(uit>.02)k.vel(q[0],q[1],q[2],{s:1.3,a:0,al:uit,accent:KL3[j],voor:f<1?2:.35,zweef:f<1});
   // controleren: groen of een teken
   const c=Z(t,4.6+j*.55,5+j*.55)*uit;if(f>=1&&c>.02){const p=[B[0]+.55,B[1]+.05,1.5];if(tw&&klaar<.5)badge(k,p,.27,'!',AM,INKT,c,2.5);else if(!(j===0&&warn>.3))badge(k,p,.23,'v',GR,'#fff',tw?klaar*uit:c,2.5)}
   // uitrekenen: van het contract naar de maand
   if(rk>.02&&uit>.02)k.lijn([[B[0],B[1]+.1,.05],[B[0],mix(B[1]+.1,MY-.48,rk),.05]],tw&&klaar<.5?AM:SK,.07,3.3)}});
 // vaste regels: een lichtbalk loopt over de contracten
 const sc=tus(t,4.1,6.5);if(sc>0){const x=mix(MX(2),MX(10.2),Z(t,4.2,6.3));k.blok(x,-.1,.05,.1,.12,1.7,SK,{slag:0,zweef:1,voor:2.2,al:sc*.85,gloed:.3})}
 if(t>6.9&&t<9.4)k.tekst={p:[MX(6),-.15,1.75],t:T('Laatste opzegdag','Last day to give notice'),c:''};
 // goedkeuren door een medewerker, die ook eigenaar wordt
 k.pop(MX(9)+1.3,-.2,BL,0);const h=tus(t,9.8,11.4);if(h>.02)k.lijn([[MX(9)+1.12,-.1,.6],[mix(MX(9)+1.12,MX(9)+.3,h),-.12,.8]],donker(k)?'#F6D9BF':'#D9A67E',.12,3.9);
 // vandaag schuift langs de maanden; bij de eerste opzegdag volgt een waarschuwing
 if(uit>.02){const x=MX(dag);k.cil(x,MY+.66,0,.05,.26,.05,RD,{voor:.6});k.bol(x,MY+.66,.36,.14,RD,{voor:.7});if(t>12.2&&t<14.2)k.tekst={p:[x,MY+.1,.45],t:T('Vandaag','Today'),c:''}}
 if(warn>.02){k.baken(MX(3),MY,warn,AM);badge(k,[MX(3)+.55,-.1,1.5],.32,'!',AM,INKT,warn,2.6);if(t>14.4&&t<16.2)k.tekst={p:[MX(3),MY-.3,.55],t:T('Nog 30 dagen, voorbeeld','30 days left, example'),c:'goud'}}
}}}

})();
