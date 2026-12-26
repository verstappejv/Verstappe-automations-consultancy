(()=>{const T=(nl,en)=>document.documentElement.lang==='en'?en:nl,{pad,Z,kl,mix}=Kaart,BL='#0284C7',SK='#38BDF8',GR='#22A06B',AM='#F1A93B',RD='#E5484D',N='#1E3A5F';
const S=window.SCENES=window.SCENES||{};
const boog=(a,b,k,h)=>[mix(a[0],b[0],k),mix(a[1],b[1],k),mix(a[2],b[2],k)+Math.sin(k*Math.PI)*h];
const veld=(...r)=>r.map((k,i)=>['front',.12,.14+i*.2,.76,.12,k]);

// 3. Kennisassistent: een bibliotheek, een veld met stukjes en een antwoord
{const kast=[[-6,-1.9],[-4.4,-1.9],[-2.8,-1.9]],raster=[];for(let r=0;r<5;r++)for(let c=0;c<8;c++)raster.push([-.5+c*.56,-1.65+r*.56]);const raak=[10,21,27],BO=['#38BDF8','#F2F7FC','#0284C7','#F1A93B','#7FD3FA','#5B7FA6'];
S.kennisassistent={duur:14.5,maat:[14.8,6.8],stil:10.3,stappen:[{t:0,bij:[-4.4,-1.9,2.75]},{t:2.4,bij:[-2.1,2.35,0]},{t:5,bij:[1.5,-2.1,1.55]},{t:7.4,bij:[5.6,2.1,1.6]},{t:10.2,bij:[5.1,-1.3,2.45]}],
teken(k,t){k.eiland(0,0,14.8,7);
 kast.forEach(([x,y],i)=>{k.blok(x,y-.26,0,1.4,.12,2.3,'#365B84');for(const z of[0,.76,1.52,2.24])k.blok(x,y,z,1.4,.62,.07,'#7C98B5',{slag:z?0:1});for(let r=0;r<3;r++)for(let b=0;b<7;b++){const h=.42+((b*7+r*3+i*5)%5)*.045,pak=b===3&&r===1,u=pak?Z(t,.5+i*.4,1.3+i*.4)*(1-Z(t,3.6,4)):0;if(pak&&t>1.2+i*.4&&t<4.2)continue;k.blok(x-.58+b*.19,y+.05,.07+r*.76,.15,.44,h,BO[(b+r*2+i)%6],{slag:0,voor:.12})}});
 // tafel waar documenten in stukken gaan
 k.blok(-1.75,.9,0,1.5,1.3,.4,BL,{top:'#35A5DE'});
 kast.forEach(([x,y],i)=>{const a=1.2+i*.4;if(t>a&&t<3.7+i*.3){const s=boog([x,y+.4,1],[-1.75,.9+(i-1)*.12,.45+i*.02],Z(t,a,a+1.3),1.1),v=1-Z(t,3.1+i*.3,3.6+i*.3);k.vel(...s,{s:.9,al:v,voor:.6})}});
 // zoekindex
 k.blok(1.46,-.53,0,4.9,3.2,.12,N,{laag:2.5,slag:0});const vast=Z(t,13.7,14.3);
 raster.forEach(([x,y],i)=>{const a=3.3+i*.045,f=t<13.9?Z(t,a,a+.8):1-vast,hit=raak.includes(i),h=Z(t,8.2,8.7)*(1-Z(t,13.4,13.9));if(f<=0)return;const p=f<1&&t<13?boog([-1.75,.9,.5],[x,y,.12],f,1.3):[x,y,.12];const weg=hit?Z(t,9.6+raak.indexOf(i)*.15,10.5+raak.indexOf(i)*.15):0;const q=weg>0&&t<13.4?boog([x,y,1],[5.1,-1.3,1.1],weg,.8):[p[0],p[1],p[2]+(hit?h*.55:0)];if(weg>=1&&t<13.4)return;k.blok(q[0],q[1],q[2],.36,.36,.24,hit&&h>.2?AM:['#7FD3FA','#38BDF8','#BFE3F7'][i%3],{slag:0,zweef:1,voor:.1+(hit?h*.6:0),al:t>13?1-vast:1,gloed:hit?h*.2:0})});
 // zoekstraal
 const z=Z(t,8,8.3)*(1-Z(t,9.3,9.6));if(z>0)raak.forEach(i=>{const[x,y]=raster[i];k.zet(3.7,0,()=>{const a=k.P(5.6,2.1,1.2),b=k.P(x,y,.7),g=k.g;g.strokeStyle=`rgba(241,169,59,${.85*z})`;g.lineWidth=2.5;g.setLineDash([7,7]);g.lineDashOffset=-t*40;g.beginPath();g.moveTo(a[0],a[1]);g.quadraticCurveTo((a[0]+b[0])/2,Math.min(a[1],b[1])-k.S*1.1,b[0],b[1]);g.stroke();g.setLineDash([])})});
 // medewerker en antwoord
 k.pop(5.6,2.1,SK);k.blok(5.1,-1.3,0,1.5,1,.35,BL,{top:'#35A5DE'});const an=Z(t,10.4,11.1)*(1-Z(t,13.6,14.2));if(an>0)k.vel(5.1,-1.3,.36,{s:1.45*mix(.7,1,an),al:an,voor:.6,deco:[['front',.12,.12,.5,.1,BL],['front',.12,.32,.76,.06,'#9FB6CC'],['front',.12,.45,.76,.06,'#9FB6CC'],['front',.12,.58,.55,.06,'#9FB6CC'],['front',.12,.76,.42,.13,AM]]});
 if(t>7.4&&t<9.6)k.tekst={p:[5.6,2.1,1.6],t:T('Wat is de retourtermijn?','What is the return period?')};if(an>.6)k.tekst={p:[5.1,-1.3,3.2],t:T('14 dagen, zie pagina 3','14 days, see page 3'),c:'goud'};
 k.boom(-6.6,2.5);k.boom(-5.7,2.8,.75);k.boom(-4,2.5,.9);k.boom(2.7,2.7,.8);k.boom(6.8,-2.8,.8)}}}
})();
