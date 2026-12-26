(()=>{const T=(nl,en)=>document.documentElement.lang==='en'?en:nl,{pad,Z,kl,mix}=Kaart,S=window.SCENES=window.SCENES||{},BL='#0284C7',SK='#38BDF8',LS='#7FD3FA',GR='#22A06B',LG='#8BDDB4',AM='#F1A93B',LA='#F7C46A',N='#1E3A5F',GY='#9FB6CC',VI='#BFE3F7';
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const st=(t,bij)=>t.map((t,i)=>({t,bij:bij[i]}));
const tus=(t,a,b,f=.4)=>Z(t,a,a+f)*(1-Z(t,b-f,b));
const velden=(c='#7FD3FA')=>[['front',.12,.14,.76,.12,VI],['front',.12,.34,.76,.12,c],['front',.12,.54,.76,.12,VI],['front',.12,.74,.76,.12,LS]];
// verloop: rij van [tijd, waarde]; tussen gelijke waarden staat het stil
const loop=(t,r)=>{let i=0;while(i<r.length-2&&t>r[i+1][0])i++;return mix(r[i][1],r[i+1][1],Z(t,r[i][0],r[i+1][0]))};

// E: de factuur valt uiteen
{const FX=-4.5,Y=-.8,MX=-.15,SX=4.75,F=[[T('Leverancier','Supplier'),T('Voorbeeld BV','Example Ltd')],[T('Datum','Date'),T('12 mei','12 May')],[T('Btw','VAT'),T('€ 210','€210')],[T('Totaal','Total'),T('€ 1.210','€1,210')]],op=[[0,2.02],[0,1.42],[0,.82],[0,.22]],rij=i=>2.55-i*.72;
const blokje=(k,x,y,z,i,kleur,ink,al=1,voor=1)=>{if(al<=.02)return;k.blok(x,y,z,2.35,.22,.54,kleur,{al,slag:0,zweef:1,voor,gloed:.12});if(al>.6)k.schrift([x-1.175,y+.115,z+.54],[1,0,0],[0,0,-1],2.35,.54,F[i][1],ink,3,k.P(x,y,z+.27)[2]+voor+.02)};
S['documentverwerking']={duur:16,maat:[14,5.2],yaw:-.24,pitch:.46,hoog:3.7,dx:.045,dy:.07,stil:6.4,stappen:st([0,2.7,5.3,7.7,11,13.6],[[FX,Y,3.4],[MX-.75,Y,3.62],[1.75,Y,3.62],[-2.1,2.05,1.3],[SX,Y,3.85],[4.7,3,-.3]]),
teken(k,t){k.eiland(0,.2,14.4,6.2);const uit=1-Z(t,15.2,15.8);
 // alles tot en met de beslissing blijft binnen de eigen omgeving
 k.zet(1.2,0,()=>{const g=k.g,h=[];for(const[x,y,a]of[[1.95,2.65,0],[-6.35,2.65,1],[-6.35,-1.35,2],[1.95,-1.35,3]])for(let i=0;i<=6;i++){const q=(a+i/6)*Math.PI/2;h.push(k.P(x+Math.cos(q)*.4,y+Math.sin(q)*.4,.01))}g.save();g.beginPath();h.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.closePath();g.fillStyle='rgba(56,189,248,.13)';g.fill();g.setLineDash([k.S*.16,k.S*.13]);g.lineWidth=k.S*.05;g.strokeStyle=SK;g.stroke();g.restore()});k.schrift([-6.35,2.28,.01],[1,0,0],[0,1,0],4,.68,T('Binnen uw eigen omgeving','Within your own environment'),'#BFE3F7',1.3,0,650);
 // de factuur
 k.blok(FX,Y,.05,3,.12,3.2,'#FFFFFF',{gloed:.3,deco:[['front',.62,.07,.28,.05,BL,1],...[0,1,2,3].flatMap(j=>[['front',.1,.25+j*.185,[.5,.4,.46,.34][j],.03,GY,1],['front',.76,.25+j*.185,.14,.03,GY,1]])]});k.schrift([FX-1.3,Y+.07,3.18],[1,0,0],[0,0,-1],1.35,.46,T('Factuur','Invoice'),N,3,k.P(FX,Y,2)[2]+.05);
 const s=tus(t,.6,2.6);if(s>0){const z=.15+2.8*(1-(1-Math.cos((t-.6)*3.1))/2);k.zet(3.5,0,()=>k.poly([[FX-1.55,Y+.08,z],[FX+1.55,Y+.08,z],[FX+1.55,Y+.08,Math.min(3.25,z+.45)],[FX-1.55,Y+.08,Math.min(3.25,z+.45)]],`rgba(56,189,248,${.28*s})`));k.lijn([[FX-1.7,Y+.12,z],[FX+1.7,Y+.12,z]],SK,.08,3.6)}
 // bord met vaste velden
 k.blok(MX,Y-.2,.1,3,.1,3.35,N,{deco:[0,1,2,3].map(i=>['front',.08,.08+i*.215,.84,.17,'#2C5480',1])});for(let i=0;i<4;i++)if(t<3+i*.35||t>11.1)k.schrift([MX-1.2,Y-.14,rij(i)+.52],[1,0,0],[0,0,-1],2.4,.5,F[i][0],'#8FC7EA',3,k.P(MX,Y,1.8)[2]+.02,500);
 // systeem met vier vakken en het logboek
 k.blok(SX,Y-.25,0,3,1,3.4,k.k.wit,{deco:[0,1,2,3].map(i=>['front',.08,.09+i*.212,.84,.17,'#173252',1])});
 for(let i=0;i<5;i++)k.blok(4.7,2,i*.17,1.3,.9,.14,i%2?SK:k.k.wit,{a:(i%3-1)*.06,slag:i?0:1});if(t>14)k.blok(4.7,2,.85,1.3,.9,.14,GR,{slag:0,al:Z(t,14,14.5)*uit});if(t>13.7&&t<14.4)k.bol(...boog([SX,Y+.4,1.6],[4.7,2,1],Z(t,13.7,14.3),.8),.13,SK,{gloed:1,voor:2});
 // medewerker
 k.blok(-.9,2.1,0,1.5,.7,.5,k.k.wit);k.pop(-2.1,2.05,AM);
 // de velden zelf
 for(let i=0;i<4;i++){const o=[FX+op[i][0],Y+.2,op[i][1]],m=[MX,Y,rij(i)],z=[SX,Y+.35,rij(i)],a=Z(t,2.8+i*.35,3.9+i*.35),ok=t>5.7+i*.35,tw=i===3,n=[1.1,2.1,.12],naar=tw?Z(t,7.7,8.7)*(1-Z(t,9.8,10.8)):0,v=Z(t,11.1+i*.25,12.1+i*.25);let q=a<1?boog(o,m,a,.5):m;if(naar>0)q=boog(m,n,naar,.7);if(v>0)q=boog(m,z,v,.6);
  const goed=t>9.4,kleur=tw&&ok?(goed?LG:LA):a>.4?VI:'#F2F7FC';blokje(k,...q,i,kleur,tw&&ok?(goed?'#0B4A2C':'#4A2F00'):N,Z(t,.1,.5)*uit,1+(naar>0?1:0));
  if(ok&&t<11.2)k.bol(MX+1.75,Y,rij(i)+.27,.16,tw&&!goed?AM:GR,{gloed:.8,voor:1,al:1})}
 k.baken(1.1,2.1,tus(t,7.9,9.6),AM)}}}
})();
