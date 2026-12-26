(()=>{const T=(nl,en)=>document.documentElement.lang==='en'?en:nl,{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',RD='#E5484D',N='#1E3A5F',GY='#9FB6CC',VI='#BFE3F7';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const st=(id,t,bij)=>t.map((t,i)=>({t,bij:bij[i]}));
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
// vel papier plat op tafel; r = regels [u,v,breedte,kleur], alles groeit met p
const plat=(k,x,y,z,w,d,r,p=1,o={})=>k.blok(x,y,z,w,d,.05,o.kleur||'#FFFFFF',{...o,slag:o.slag??1,deco:r.map((q,i)=>['top',q[0],q[1],q[2]*kl(p*r.length-i),q[4]||.035,q[3]])});
const rek=(k,x,y,t,h=2.2,o={})=>k.blok(x,y,0,.8,.9,h,'#31557F',{...o,deco:[0,1,2,3,4].map(i=>['zij',.14,.1+i*.17,.12+.55*((Math.sin(t*2.4+i*1.7+x)+1)/2),.07,i%2?SK:LG,1])});

// Opleverrapport B: het bureau
{const R=[[.12,.1,.5,BL,.06],[.12,.24,.72,'#4B6B8C'],[.12,.33,.6,'#4B6B8C'],[.12,.42,.7,'#4B6B8C'],[.12,.51,.4,'#4B6B8C'],[.12,.66,.66,'#4B6B8C'],[.12,.75,.5,'#4B6B8C']];
S['opleverrapport']={duur:14.5,maat:[12.6,6.2],pitch:.74,yaw:-.24,stil:6.4,stappen:st('opleverrapport',[0,3,5.4,8,11],[[-4.3,-2,.6],[-.6,-1.75,.7],[-.6,2.6,.0],[3.6,-1.9,2.85],[3.1,3.1,-.1]]),
teken(k,t){k.eiland(0,0,13,6.6,.35,false);
 k.blok(-4.3,.15,0,2.6,3.6,.12,'#C98F52');k.blok(-4.3,-1.5,.12,.9,.3,.14,'#8CA3BA',{slag:0,voor:.3});
 const sch=Z(t,.3,2.7),weg=Z(t,3,4.3),uit=Z(t,13.9,14.4);if(t<3)plat(k,-4.3,.3,.12,2.2,3,R,sch*(1-uit),{voor:.2});else plat(k,-4.3,.3,.12,2.2,3,[],1,{voor:.2,kleur:'#EAF1F8'});
 if(t<2.9){const i=Math.min(6,Math.floor(sch*7)),f=kl(sch*7-i),r=R[i],x=-5.4+2.2*(r[0]+r[2]*f),y=-1.2+3*(r[1]+.02);k.lijn([[x,y,.2],[x+.35,y+.12,1.2]],AM,.13,3.8);k.lijn([[x,y,.18],[x+.04,y+.01,.32]],N,.09,3.81)}
 // bakje met scanner
 k.blok(-.6,.3,0,2.7,3.5,.16,BL,{top:'#0B4E7C'});for(const x of[-2.02,.82])k.blok(x,.3,0,.14,3.5,.42,BL,{slag:0,top:SK});
 if(t>=3){const q=boog([-4.3,.3,.2],[-.6,.3,.18],weg,2),al=1-Z(t,13.4,14);plat(k,q[0],q[1],q[2],2.2,3,R,1,{al,voor:.6,slag:0,zweef:1})}
 const sc=tus(t,5.4,7.9);if(sc>0){const y=mix(-1.2,1.8,(1-Math.cos((t-5.4)*2.5))/2);k.blok(-.6,y,.5,2.9,.16,.12,SK,{slag:0,zweef:1,voor:2.5,al:sc});k.zet(3.9,0,()=>k.poly([[-1.8,y-.3,.24],[.6,y-.3,.24],[.6,y+.3,.24],[-1.8,y+.3,.24]],`rgba(56,189,248,${.4*sc})`))}
 // scherm met de bestelling
 const vul=i=>Z(t,8.3+i*.45,8.8+i*.45)*(1-uit),L=[.55,.72,.6,.68];k.blok(3.6,-1.9,.0,1,.5,.12,'#8CA3BA');k.blok(3.6,-1.95,.1,.2,.14,.4,'#8CA3BA',{slag:0});k.blok(3.6,-1.9,.45,3.5,.14,2.1,N,{voor:.2,slag:0,deco:[['front',.03,.05,.94,.9,'#F6FAFE',1],['front',.08,.12,.4,.09,BL,1],...L.flatMap((w,i)=>[['front',.08,.3+i*.135,.05,.08,vul(i)>.9?GR:'#D5E1EC',1],['front',.17,.32+i*.135,w*vul(i),.05,'#7C98B5',1]]),['front',.62,.83,.3*Z(t,10.3,10.8)*(1-uit),.09,GR,1]]});
 for(let i=0;i<4;i++){const f=Z(t,7.6+i*.45,8.4+i*.45);if(f>0&&f<1){const q=boog([-.6,-.6+i*.5,.4],[2.6,-1.7,1.9-i*.28],f,1);k.blok(...q,.7,.12,.1,SK,{slag:0,zweef:1,voor:3,gloed:.2})}}
 // doos naar de leverancier
 const rij=Z(t,12.6,14),o=1-uit;k.bus(mix(5.1,6.4,rij),1.7,0);const d=Z(t,11,11.5),in_=Z(t,11.9,12.6);if(d>0&&in_<1){const q=boog([3,1.7,0],[4.8,1.7,.5],in_,.9);k.blok(q[0],q[1],q[2]+(1-d)*1.6,.95,.95,.75,'#D8A868',{al:d,slag:in_>0?0:1,voor:.6,deco:[['top',.42,0,.16,1,'#B98847'],['front',.42,0,.16,.4,'#B98847'],['front',.6,.55,.28,.25,'#FFFFFF']]})}}}}
})();
