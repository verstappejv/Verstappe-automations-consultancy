(()=>{const T=(nl,en)=>document.documentElement.lang==='en'?en:nl,{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',RD='#E5484D',N='#1E3A5F',GY='#9FB6CC',VI='#BFE3F7';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const st=(id,t,bij)=>t.map((t,i)=>({t,bij:bij[i]}));
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
// vel papier plat op tafel; r = regels [u,v,breedte,kleur], alles groeit met p
const plat=(k,x,y,z,w,d,r,p=1,o={})=>k.blok(x,y,z,w,d,.05,o.kleur||'#FFFFFF',{...o,slag:o.slag??1,deco:r.map((q,i)=>['top',q[0],q[1],q[2]*kl(p*r.length-i),q[4]||.035,q[3]])});
const rek=(k,x,y,t,h=2.2,o={})=>k.blok(x,y,0,.8,.9,h,'#31557F',{...o,deco:[0,1,2,3,4].map(i=>['zij',.14,.1+i*.17,.12+.55*((Math.sin(t*2.4+i*1.7+x)+1)/2),.07,i%2?SK:LG,1])});

// Privacylaag B: de kluis
{const woord=(k,x,y,z,b,tekst,kl,ink,al=1,o={})=>{if(al<=.02)return;k.blok(x,y,z,b,.55,.7,kl,{al,voor:o.voor??.6,slag:z>.6?0:1,zweef:z>.6});if(al>.6)k.schrift([x-b/2,y+.28,z+.7],[1,0,0],[0,0,-1],b,.7,tekst,ink,3,k.P(x,y,z+.35)[2]+(o.voor??.6)+.02)};
S['privacylaag']={duur:15.5,maat:[13.6,6],yaw:-.2,pitch:.55,hoog:2.2,stil:5.1,stappen:st('privacylaag',[0,2.6,6,9.4,12.6],[[-3.2,-.7,1.3],[0,-1.4,2.95],[5.2,-1.5,2.75],[0,2.95,-.1],[-5.3,2.95,-.1]]),
teken(k,t){k.eiland(0,0,13.8,6.2);k.weg([[-6.3,1.3],[6.3,1.3]],1.15,k.k.weg);k.stippel([[-6.2,1.3],[6.2,1.3]],t<7.6?BL:GR,t<7.6?t*.6:-t*.6,3);
 k.gebouw(-4.9,-1.5,2.2,1.2,1.9);k.pop(-3.2,-.7,SK);k.boom(-6.4,-.6,.8);k.boom(2.4,-2.3,.8);k.boom(-2.2,-2.4,.8);for(const x of[4.3,5.2,6.1])rek(k,x,-1.6,t);
 // kluis: open kast met deur
 const open=Math.max(tus(t,2.8,5.4,.5),tus(t,9.6,12.2,.5)),in1=Z(t,3.3,4.1),uit1=Z(t,4,4.8),in2=Z(t,10,10.8),uit2=Z(t,10.7,11.5);
 k.blok(0,-1.4,0,3.2,1.5,2.1,N,{deco:[['front',.09,.1,.82,.8,'#0F2440',1]]});if(open<.98)0;
 const h=-open*1.9,dw=2.62,cx=-1.31+Math.cos(h)*dw/2,cy=-.62-Math.sin(h)*dw/2;k.blok(cx,cy,.2,dw,.12,1.7,BL,{a:-h,slag:0,voor:open>.5?.2:.4,deco:[['front',.05,.07,.9,.86,'#0370AB',1]]});if(open<.15){k.zet(3,k.P(cx,cy,1)[2]+.5,()=>{const p=k.P(.25,-.55,1.05),g=k.g;g.strokeStyle=AM;g.lineWidth=k.S*.09;g.beginPath();g.arc(p[0],p[1],k.S*.32,0,7);g.stroke();for(let i=0;i<3;i++){const a=i*2.094+t*(t%7<1?2:0);g.beginPath();g.moveTo(p[0],p[1]);g.lineTo(p[0]+Math.cos(a)*k.S*.5,p[1]+Math.sin(a)*k.S*.5);g.stroke()}})}
 // de zin als blokken
 const al=Z(t,.2,.8)*(1-Z(t,14.8,15.3)),ant=t>8.2,x=t<2.6?mix(-4.6,-3.4,0):0;let mx=mix(-3.4,0,Z(t,2,3));mx=mix(mx,3.4,Z(t,6,7.4));mx=mix(mx,0,Z(t,8.6,9.8));mx=mix(mx,-3.4,Z(t,12.2,13.4));
 const w1=ant?T('Samenvatting brief','Letter summary'):T('Vat brief samen van','Summarise letter from');woord(k,mx-1.3,1.3,0,2.5,w1,'#FFFFFF',N,al*(1-tus(t,8,8.4,.2)));
 const naam=(p,a=1)=>woord(k,p[0],p[1],p[2],2.3,'Johanna de Vries',AM,'#4A2F00',a*al,{voor:p[1]<.6?-.2:.6}),pers=(p,a=1)=>woord(k,p[0],p[1],p[2],2.3,T('[PERSOON]','[PERSON]'),LG,'#0B4A2C',a*al,{voor:p[1]<.6?-.2:.6});const plek=[mx+1.25,1.3,0],kl_=[0,-1,.4];
 if(t<3.3)naam(plek);else if(t<4.2)naam(boog(plek,kl_,in1,1.2),1-Z(t,3.95,4.15));if(t>4&&t<10)pers(boog(kl_,plek,uit1,1.2),Z(t,4,4.25));else if(t>=10&&t<10.9)pers(boog(plek,kl_,in2,1.2),1-Z(t,10.65,10.85));if(t>10.7)naam(boog(kl_,plek,uit2,1.2),Z(t,10.7,10.95));
 k.baken(3.6,1.3,tus(t,7.3,8.7))}}}
})();
