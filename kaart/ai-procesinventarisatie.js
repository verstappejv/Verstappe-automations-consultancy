// Zo werkt het in 3D: AI & procesinventarisatie, een dag door het bedrijf
(()=>{const{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',N='#1E3A5F',GY='#9FB6CC',HOUT='#C98F52',INKT='#4A2F00';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h],tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
const plat=(k,x,y,z,w,d,r,p=1,o={})=>k.blok(x,y,z,w,d,.05,o.kleur||'#FFFFFF',{...o,slag:o.slag??1,deco:r.map((q,i)=>['top',q[0],q[1],q[2]*kl(p*r.length-i),q[4]||.05,q[3]])});
// rond plaatje met een teken, altijd naar de kijker
const badge=(k,p,r,teken,vul,ink,al=1,voor=2)=>{if(al<=.02)return;k.zet(3,k.P(...p)[2]+voor,()=>{const g=k.g,q=k.P(...p),R=r*k.S*(.6+.4*al);g.save();g.globalAlpha=Math.min(1,al);g.shadowColor='rgba(5,15,30,.3)';g.shadowBlur=R*.7;g.shadowOffsetY=R*.2;g.fillStyle=vul;g.beginPath();g.arc(q[0],q[1],R,0,7);g.fill();g.shadowColor='transparent';
 if(teken==='v'){g.strokeStyle=ink;g.lineWidth=R*.26;g.lineCap=g.lineJoin='round';g.beginPath();g.moveTo(q[0]-R*.42,q[1]+R*.04);g.lineTo(q[0]-R*.1,q[1]+R*.36);g.lineTo(q[0]+R*.44,q[1]-R*.3);g.stroke()}
 else{g.fillStyle=ink;g.font=`700 ${R*(teken.length>1?.95:1.3)}px Inter, Arial, sans-serif`;g.textAlign='center';g.textBaseline='middle';g.fillText(teken,q[0],q[1]+R*.08)}g.restore()})};
// vergrootglas
const glas=(k,p,r,al)=>{if(al<=.02)return;k.zet(4,0,()=>{const g=k.g,q=k.P(...p),R=r*k.S;g.save();g.globalAlpha=al;g.lineCap='round';g.strokeStyle='#0F2440';g.lineWidth=R*.24;g.beginPath();g.moveTo(q[0]+R*.76,q[1]+R*.76);g.lineTo(q[0]+R*1.5,q[1]+R*1.5);g.stroke();g.fillStyle='rgba(127,211,250,.2)';g.beginPath();g.arc(q[0],q[1],R,0,7);g.fill();g.strokeStyle='#F2F7FC';g.lineWidth=R*.13;g.stroke();g.strokeStyle='rgba(255,255,255,.75)';g.lineWidth=R*.07;g.beginPath();g.arc(q[0],q[1],R*.76,3.5,4.4);g.stroke();g.restore()})};
const DX=[-1.75,.1,1.95],DY=-1.75,AI=[GR,AM,GR],BX=[-1.9,.55,3],BY=1.55,PX=[4.6,5.6,6.6],PH=[1.75,1.2,.75],PK=[SK,BL,'#31557F'],loop=pad([[-3.55,.35],[-2.4,-.1],[2.7,-.1],[4.25,.55]],.6);
S['ai-procesinventarisatie']={duur:16.5,maat:[14.4,6.3],yaw:-.24,pitch:.72,hoog:1.9,stil:10.2,stappen:[{t:0,bij:[-5.25,-1.35,2.15]},{t:3.7,bij:[.1,-2.6,2.2]},{t:7.8,bij:[.55,2.75,0]},{t:12,bij:[6.1,-1.5,2.3]}],
teken(k,t){k.eiland(0,0,15,6.4,.38,false);const uit=1-Z(t,15.8,16.4);
 // tafel met het management en twee collega's
 k.blok(-5.25,.35,0,2.3,1.35,.5,HOUT);plat(k,-5.3,.35,.5,.8,.6,[[.14,.2,.6,GY,.09],[.14,.45,.5,GY,.09],[.14,.7,.6,GY,.09]],Z(t,.6,3.2),{slag:0,voor:.6});
 const zit=[[-5.25,-.8,N],[-6.85,.4,AM],[-5.3,1.55,LG]];zit.forEach((p,i)=>k.pop(p[0],p[1],p[2],.05*Math.abs(Math.sin(t*2.6+i))*tus(t,.4,3.7)));
 badge(k,[-3.55,.35,1.65],.3,'?',SK,N,tus(t,.5,1.7));zit.forEach((p,i)=>badge(k,[p[0],p[1],1.62],.27,'v','#FFFFFF',BL,tus(t,1.5+i*.4,3.6)));
 // drie werkplekken: welke AI wordt gebruikt?
 DX.forEach((x,i)=>{k.pop(x,DY-.75,i===1?AM:i?LG:SK);k.blok(x,DY,0,1.45,.8,.48,k.k.wit);k.blok(x,DY-.05,.48,.8,.08,.5,N,{slag:0,voor:.3,deco:[['front',.07,.09,.86,.8,'#BFE3F7',1],['front',.16,.24,.4+.2*Math.sin(t*2+i),.12,BL,1],['front',.16,.5,.55,.1,'#7C98B5',1]]});badge(k,[x+.5,DY+.25,1.28],.31,'AI',AI[i],i===1?INKT:'#fff',Z(t,4.5+i*.95,4.9+i*.95)*uit)});
 // het proces: werk komt binnen, wacht in het midden en gaat verder
 k.weg([[-3,BY],[4.1,BY]],.95,k.k.weg);k.stippel([[-3,BY],[4.1,BY]],'rgba(127,211,250,.6)',t*.7);
 BX.forEach((x,i)=>{k.blok(x,BY,0,1.3,1.1,.14,i===1&&t>8.4?AM:'#31557F',{top:i===1&&t>8.4&&t<15.8?'#F7C46A':'#24476E'});k.pop(x,BY-.95,[SK,AM,LG][i])});
 const st=2+Math.floor(5*Z(t,0,8));for(let i=0;i<st;i++)plat(k,BX[1]+.05*Math.sin(i*2.1),BY+.04*Math.cos(i*1.7),.14+i*.13,.78,.68,[[.14,.2,.6,GY,.1],[.14,.5,.45,GY,.1]],1,{a:.09*Math.sin(i*1.9),slag:i?0:1,voor:.2+i*.04});
 for(let i=0;i<3;i++){const f=((t*.36+i/3)%1),x=mix(-3,BX[1]-.75,f);plat(k,x,BY,.16,.62,.56,[[.14,.25,.6,BL,.12]],1,{al:Math.min(1,f*6,(1-f)*6),slag:0,voor:.1})}{const f=(t*.16)%1;plat(k,mix(BX[1]+.75,4.1,f),BY,.16,.62,.56,[[.14,.25,.6,GR,.12]],1,{al:Math.min(1,f*6,(1-f)*6),slag:0,voor:.1})}
 badge(k,[BX[1]+.6,BY-.1,1.55],.32,'!',AM,INKT,Z(t,8.9,9.3)*uit,3);
 // drie kansen op volgorde
 k.blok(5.6,-1.25,0,3.2,1.5,.1,'#24476E',{slag:0});PX.forEach((x,i)=>{const f=Z(t,12.9+i*.3,13.7+i*.3)*uit,h=.06+PH[i]*f;k.blok(x,-1.25,.1,.86,.95,h,PK[i],{slag:f>.3?1:0});if(f>.75)k.schrift([x-.43,-.77,.1+h-.04],[1,0,0],[0,0,-1],.86,.62,String(i+1),'#fff',3,k.P(x,-1.25,.1+h/2)[2]+.5,750);
  const v=Z(t,12+i*.25,13+i*.25);if(v>0&&v<1){const q=boog([[BX[1],BY,1],[DX[1]+.5,DY+.25,1.28],[DX[2],DY,1]][i],[x,-1.25,.2],v,1.6);k.bol(...q,.16,i?SK:AM,{gloed:.8,voor:3})}});
 badge(k,[PX[0],-1.25,.1+PH[0]+.62],.33,'v',GR,'#fff',Z(t,14.1,14.5)*uit,3);
 // het verslag
 const p=Z(t,13.3,15)*uit;plat(k,5.8,1.35,0,1.5,1.9,[[.12,.08,.45,BL,.07],[.12,.24,.74,GY,.045],[.12,.34,.6,GY,.045],[.12,.48,.1,SK,.08],[.3,.5,.5,GY,.045],[.12,.62,.1,BL,.08],[.3,.64,.42,GY,.045],[.12,.76,.1,'#31557F',.08],[.3,.78,.46,GY,.045]],p,{al:Math.max(.001,Z(t,12.6,13.2)*uit)});
 // de bezoeker loopt mee, met het vergrootglas
 const w=t<7.6?mix(0,.62,Z(t,3.4,7.2)):t<12?mix(.62,.46,Z(t,7.6,8.7)):mix(.46,1,Z(t,12,13.6)),q=loop.op(w*(1-Z(t,15.7,16.5))),lp=(tus(t,3.4,7.2)+tus(t,7.6,8.7)+tus(t,12,13.6)+tus(t,15.7,16.5))*Math.abs(Math.sin(t*7))*.07;k.pop(q[0],q[1],'#F2F7FC',lp);
 const g=Z(t,7.5,8.6),gx=t<7.5?mix(DX[0],DX[2],Z(t,4.2,7.1)):mix(DX[2],BX[1],g);glas(k,[gx+.1,mix(DY,BY,g),mix(.95,.65,g)+Math.sin(g*Math.PI)*.6],.78,tus(t,3.7,11.9))}}
})();
