// "Het ontstaan" op de pagina Over ons
(()=>{const{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},EN=document.documentElement.lang==='en';
const BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',AM='#F1A93B',N='#1E3A5F',GY='#9FB6CC',INKT='#4A2F00';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
const donker=k=>k.k.grond==='#2C5480',derde=k=>donker(k)?'#E7ECF3':N,streep=k=>donker(k)?'rgba(255,255,255,.38)':'rgba(30,58,95,.3)';
const ST=(t,bij)=>[['De vraag','Organisaties willen met AI aan de slag, maar weten niet waar te beginnen en of het veilig kan.'],['Het antwoord','Eerst het proces, dan het gereedschap: AI, een koppeling tussen systemen of een stap schrappen.'],['Vandaag','Analyse, bouw en tijdelijk management bij één aanspreekpunt.']].map(([naam,zin],i)=>({naam,zin,t:t[i],bij:bij[i]}));
// rond plaatje met een vraagteken of een vinkje, altijd naar de kijker gericht
const badge=(k,p,r,teken,vul,ink,al=1,voor=1.2)=>{if(al<=.02)return;k.zet(3,k.P(...p)[2]+voor,()=>{const g=k.g,q=k.P(...p),R=r*k.S*Math.min(1,.6+.4*al);g.save();g.globalAlpha=Math.min(1,al);g.shadowColor='rgba(5,15,30,.3)';g.shadowBlur=R*.7;g.shadowOffsetY=R*.2;g.fillStyle=vul;g.beginPath();g.arc(q[0],q[1],R,0,7);g.fill();g.shadowColor='transparent';
 if(teken==='v'){g.strokeStyle=ink;g.lineWidth=R*.26;g.lineCap=g.lineJoin='round';g.beginPath();g.moveTo(q[0]-R*.42,q[1]+R*.04);g.lineTo(q[0]-R*.1,q[1]+R*.36);g.lineTo(q[0]+R*.44,q[1]-R*.3);g.stroke()}
 else{g.fillStyle=ink;g.font=`700 ${R*1.3}px Inter, Arial, sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText(teken,q[0],q[1]+R*.08)}g.restore()})};
// recht blok met een willekeurig grondvlak
const prisma=(k,pt,z,h,kleur,al=1,voor=0)=>{if(al<=.02)return;const m=pt.reduce((a,q)=>[a[0]+q[0]/pt.length,a[1]+q[1]/pt.length],[0,0]);k.zet(3,k.P(m[0],m[1],z+h/2)[2]+voor,()=>{const w=pt.map((q,i)=>{const r=pt[(i+1)%pt.length];return[k.P((q[0]+r[0])/2,(q[1]+r[1])/2,z)[2],q,r]}).sort((a,b)=>a[0]-b[0]);
 for(const[,q,r]of w)k.poly([[q[0],q[1],z+h],[r[0],r[1],z+h],[r[0],r[1],z],[q[0],q[1],z]],k.kleur(kleur,.58,al));k.poly(pt.map(q=>[q[0],q[1],z+h]),k.kleur(kleur,1,al))})};
// verhoogde baan langs een pad
const baan=(k,pt,b,h,kleur,al=1)=>{if(pt.length<2||al<=.02)return;const L=[],R=[];pt.forEach((q,i)=>{const a=pt[Math.max(0,i-1)],c=pt[Math.min(pt.length-1,i+1)],dx=c[0]-a[0],dy=c[1]-a[1],n=Math.hypot(dx,dy)||1;L.push([q[0]-dy/n*b/2,q[1]+dx/n*b/2]);R.push([q[0]+dy/n*b/2,q[1]-dx/n*b/2])});
 k.zet(2.5,0,()=>{for(const e of[R,L])k.poly([...e.map(q=>[q[0],q[1],h]),...e.slice().reverse().map(q=>[q[0],q[1],.02])],k.kleur(kleur,.5,al));k.poly([...L.map(q=>[q[0],q[1],h]),...R.slice().reverse().map(q=>[q[0],q[1],h])],k.kleur(kleur,1,al))})};
const deel=(p,a,b,n=26)=>Array.from({length:n+1},(_,i)=>{const q=p.op(mix(a,b,i/n));return[q[0],q[1]]});
const dakje=(k,x,y,z,w,d,h,kleur,al)=>{if(al<=.02)return;k.zet(3,k.P(x,y,z+h*.5)[2]+.4,()=>{const p=[[x-w/2,y-d/2,z],[x+w/2,y-d/2,z],[x+w/2,y+d/2,z],[x-w/2,y+d/2,z],[x-w/2,y,z+h],[x+w/2,y,z+h]];k.poly([p[0],p[1],p[5],p[4]],k.kleur(kleur,.72,al));k.poly([p[1],p[2],p[5]],k.kleur(kleur,.66,al));k.poly([p[0],p[3],p[4]],k.kleur(kleur,.66,al));k.poly([p[3],p[2],p[5],p[4]],k.kleur(kleur,.95,al))})};
const POPK=[AM,LS,'#F2F7FC',AM];

// ---------- B: de drie lijnen ----------
{const L=[pad([[-5,-2.2],[-3.1,-2.2],[-1.3,0],[.8,0]],1.5),pad([[-5,0],[.8,0]]),pad([[-5,2.2],[-3.1,2.2],[-1.3,0],[.8,0]],1.5)],PIJL=[[3.7,-1.2],[5.9,0],[3.7,1.2]],OY=[-2.2,0,2.2],OH=[1,1.3,.9];
S['ontstaan-b']={titel:'De drie lijnen',duur:13,maat:[14,6.4],stil:10.8,stappen:[{naam:'De vraag',zin:ST([0],[0])[0].zin,t:0,bij:[-6.05,-2.2,2.4]},{naam:'De missie',zin:'Organisaties verder helpen met AI waar dat loont en met tijdelijk management waar dat nodig is.',t:4.2,bij:[4.6,0,2.2]}],
teken(k,t){k.eiland(0,0,14.4,6.8);const uit=1-Z(t,12.4,12.95),K=[SK,BL,derde(k)],g=Z(t,4.4,6.9),st=Z(t,7,7.8),pj=Z(t,7.6,8.4);
 // het spoor ligt er al, nog zonder kleur
 L.forEach(p=>k.weg(p,.62,k.k.weg));k.weg([[.8,0],[3.8,0]],.62,k.k.weg);k.zet(1,0,()=>k.poly(PIJL.map(q=>[q[0],q[1],.012]),k.k.weg));
 OY.forEach((y,i)=>{k.gebouw(-6.05,y,1.25,1,OH[i]);badge(k,[-6.05,y,OH[i]+.8+Math.sin(t*2.2+i*1.9)*.07],.3,'?',AM,INKT,Z(t,0,.5)*(1-Z(t,4.3+i*.25,4.8+i*.25)));badge(k,[-6.05,y,OH[i]+.8],.3,'v',GR,'#fff',Z(t,9.4+i*.2,9.8+i*.2)*uit);
  // stap 1: zoeken zonder richting
  const zk=Z(t,.3,.9)*(1-Z(t,3.9,4.4));if(zk>.05){const q=L[i].op(.1+.07*Math.sin(t*2.3+i*2.1)+.03*Math.sin(t*5.1+i));k.bol(q[0],q[1],.2,.15*zk,AM,{gloed:.6*zk})}});
 // stap 2: de lijnen krijgen kleur en komen samen in één pijl
 if(g>0)L.forEach((p,i)=>{baan(k,deel(p,0,g),.5,.2,K[i],uit);if(g<1){const q=p.op(g);k.bol(q[0],q[1],.42,.2,K[i],{gloed:1})}});
 if(st>0)baan(k,[[.8,0],[mix(.8,3.8,st),0]],.5,.2,K[2],uit);if(pj>0)prisma(k,PIJL,0,.2+.32*pj,K[2],pj*uit,.3);
 if(t>8.2&&t<12.4)for(let i=0;i<3;i++)for(let j=0;j<2;j++){const f=((t-8.2)*.42+j*.5+i*.17)%1,q=f<.72?L[i].op(f/.72):[mix(.8,3.8,(f-.72)/.28),0];k.bol(q[0],q[1],.4,.13,donker(k)?'#FFFFFF':LS,{gloed:.7})}
 k.baken(5.2,0,tus(t,8.6,12.4));badge(k,[4.55,0,1.45],.36,'v',GR,'#fff',Z(t,8.8,9.2)*uit);
 k.boom(-2.6,-2.9,.8);k.boom(2.2,-2.6);k.boom(6.4,-2.6,.8);k.boom(1.6,2.7,.9);k.boom(6.3,2.7,.75);k.boom(-2.2,2.95,.6)}}}
})();
