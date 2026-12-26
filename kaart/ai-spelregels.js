(()=>{const T=(nl,en)=>document.documentElement.lang==='en'?en:nl,{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',RD='#E5484D',N='#1E3A5F',GY='#9FB6CC',VI='#BFE3F7';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const st=(id,t,bij)=>t.map((t,i)=>({t,bij:bij[i]}));
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
// vel papier plat op tafel; r = regels [u,v,breedte,kleur], alles groeit met p
const plat=(k,x,y,z,w,d,r,p=1,o={})=>k.blok(x,y,z,w,d,.05,o.kleur||'#FFFFFF',{...o,slag:o.slag??1,deco:r.map((q,i)=>['top',q[0],q[1],q[2]*kl(p*r.length-i),q[4]||.035,q[3]])});
const rek=(k,x,y,t,h=2.2,o={})=>k.blok(x,y,0,.8,.9,h,'#31557F',{...o,deco:[0,1,2,3,4].map(i=>['zij',.14,.1+i*.17,.12+.55*((Math.sin(t*2.4+i*1.7+x)+1)/2),.07,i%2?SK:LG,1])});

// ---------- AI-spelregels B: het spelbord ----------
{const B=[];for(let i=0;i<7;i++)B.push([-6+i*1.3,2.1]);for(let i=1;i<4;i++)B.push([1.8,2.1-i*1.3]);for(let i=1;i<7;i++)B.push([1.8-i*1.3,-1.8]);for(let i=1;i<3;i++)B.push([-6,-1.8+i*1.3]);const K=B.map((_,i)=>[GR,GR,AM,GR,RD,GR,AM,GR,GR,AM,GR,RD,GR,AM,GR,GR,AM,GR][i]);
const hop=(n,a,d,t)=>{const f=kl((t-a)/d)*n,i=Math.min(n,Math.floor(f)),r=f-i;return[i,r]};
S['ai-spelregels']={duur:15,maat:[14,6.2],yaw:-.3,pitch:.68,hoog:1.9,stil:5.8,stappen:st('ai-spelregels',[0,4.4,7.8,11],[[-5.4,-2.1,1.1],[-2.1,.1,2.4],[5.2,-1.2,2.75],[-2.1,3.1,-.15]]),
teken(k,t){k.eiland(-2.1,.15,9.6,5.7,.4,false);k.eiland(5.2,-.6,2.6,3,.4,false);
 B.forEach(([x,y],i)=>{const u=Z(t,.1+i*.05,.5+i*.05);k.blok(x,y,0,1.16,1.16,.02+.16*u,K[i],{slag:0,laag:2.2,top:u>.5?K[i]:'#5B7FA6'});if(K[i]===RD)k.zet(2.4,0,()=>{for(const s of[-1,1]){const a=k.P(x-.25,y-.25*s,.2),b=k.P(x+.25,y+.25*s,.2),g=k.g;g.strokeStyle='#fff';g.lineWidth=k.S*.1;g.lineCap='round';g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}});if(K[i]===GR&&i%3===0)k.zet(2.4,0,()=>{const g=k.g,p=[[-.24,0],[-.06,.2],[.28,-.2]].map(q=>k.P(x+q[0],y+q[1],.2));g.strokeStyle='#fff';g.lineWidth=k.S*.1;g.lineCap=g.lineJoin='round';g.beginPath();p.forEach((q,j)=>j?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.stroke()})});
 // dobbelsteen en kaarten
 const dr=Z(t,.6,1.6);k.blok(-4,.2,.02+Math.abs(Math.sin(dr*7))*(1-dr)*1.2,.62,.62,.62,'#FFFFFF',{a:dr*4.2,deco:[['top',.4,.4,.2,.2,N],['front',.2,.2,.18,.18,N],['front',.62,.62,.18,.18,N],['right',.2,.62,.18,.18,N],['right',.62,.2,.18,.18,N],['left',.4,.4,.2,.2,N]]});
 for(let i=0;i<4;i++)k.blok(-.15,.2,i*.09,.8,1.1,.08,i%2?SK:'#FFFFFF',{slag:i?0:1,a:.12*(i%2),deco:i===3?[['top',.15,.15,.7,.12,GR],['top',.15,.4,.7,.12,AM],['top',.15,.65,.7,.12,RD]]:[]});
 // werkplek in het midden
 const w=tus(t,4.5,7.8);for(const[x,y]of[[-2.95,-.55],[-1.25,-.55],[-2.95,.75],[-1.25,.75]])k.blok(x,y,0,.13,.13,1.35,k.k.wit);k.blok(-2.1,.1,1.35,2,1.6,.15,BL,{slag:0,voor:.7});k.blok(-2.1,-.2,0,.9,.4,.42,k.k.wit,{deco:[['front',.2,.2,.6,.45,SK,1]]});if(w>0)k.zet(3.3,0,()=>k.poly([[-2.95,.75,0],[-1.25,.75,0],[-1.25,.75,1.35],[-2.95,.75,1.35]],`rgba(56,189,248,${.32*w})`));
 // pionnen
 const pion=(p,r,c,b=0)=>k.pop(p[0],p[1],c,.18+Math.sin(r*Math.PI)*.55+b);const juich=i=>tus(t,11.2,14.6)*Math.abs(Math.sin(t*3.4+i))*.4;
 const loop=(n,a,d,c,i,doel)=>{const[h,r]=hop(n,a,d,t),p=B[h],q=B[Math.min(h+1,n)];let x=mix(p[0],q[0],r),y=mix(p[1],q[1],r);const terug=Z(t,11,11.9)*(1-Z(t,14.5,15));if(doel){const f=Z(t,4.6,5.8)*(1-Z(t,10.6,11.4));x=mix(x,doel[0],f);y=mix(y,doel[1],f)}k.pop(mix(x,-3.9+i*1.2,terug),mix(y,1.15,terug),c,.18*(1-terug)+Math.sin(r*Math.PI)*.5+juich(i))};
 loop(3,1.7,2.2,SK,0,[-2.5,.45]);loop(1,2.2,.8,'#F2F7FC',2,[-1.6,.45]);{const f=Z(t,2.4,3)-Z(t,3.2,3.7),p=[mix(B[3][0]+1.3*0,B[4][0],f)+0,B[4][1]],terug=Z(t,11,11.9)*(1-Z(t,14.5,15));k.pop(mix(mix(B[5][0],B[4][0],f),-.3,terug),mix(2.1,1.15,terug),AM,.18*(1-terug)+Math.sin(f*Math.PI)*.4+juich(3))}
 k.pop(mix(B[13][0],-2.7,Z(t,11,11.9)*(1-Z(t,14.5,15))),mix(B[13][1],1.35,Z(t,11,11.9)*(1-Z(t,14.5,15))),LG,.18+juich(1));
 // keten naar de leverancier
 rek(k,4.8,-1.3,t);rek(k,5.7,-1.3,t);const kt=Z(t,7.9,9.4)*(1-Z(t,14.4,15));for(let i=0;i<7;i++){const u=kl(kt*7-i);if(u>0)k.zet(3.6+i*.001,0,()=>{const p=k.P(2.75+i*.32,.35,.5),g=k.g;g.strokeStyle=i%2?'#FFFFFF':LS;g.lineWidth=k.S*.085;g.globalAlpha=u;g.beginPath();g.ellipse(p[0],p[1],k.S*.24,k.S*(i%2?.07:.14),-.12,0,7);g.stroke();g.globalAlpha=1})}
 const sl=Z(t,9.3,9.7)*(1-Z(t,14.4,15));if(sl>0){k.blok(3.7,.45,.25,.55,.25,.45,AM,{al:sl,slag:0,zweef:1,voor:2});k.zet(3.95,0,()=>{const p=k.P(3.7,.45,.7),g=k.g;g.strokeStyle=`rgba(255,255,255,${sl})`;g.lineWidth=k.S*.08;g.beginPath();g.arc(p[0],p[1],k.S*.17,Math.PI,0);g.stroke()})}}}}
})();
