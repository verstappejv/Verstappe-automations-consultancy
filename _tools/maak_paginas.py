# Bouwt de losse dienst- en projectpagina's, in het Nederlands en in het Engels.
# Draaien (in deze volgorde):
#   py -X utf8 _tools/make_en.py        (maakt en/index.html, de bron voor de Engelse opmaak)
#   py -X utf8 _tools/maak_paginas.py
# Een nieuw project toevoegen: zet een blok bij PROJECTEN, zet de Engelse teksten in paginas_en.py en draai opnieuw.
import json, os, re, sys

from paginas_en import EN

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
TAAL = 'nl'      # wordt onderaan per taal gezet
ONTBREEKT = []   # Nederlandse teksten zonder Engelse vertaling


def lees(taal):
    src = open(root + taal + '/index.html', encoding='utf-8').read()
    head, rest = src.split('</head>', 1)
    return dict(
        head=head,
        top=rest[:rest.index('<section class="hero"')],
        contact=rest[rest.index('<section class="alt pad contact"'):rest.index('</footer>') + len('</footer>')],
        menu_js=rest[rest.index('</footer>') + len('</footer>'):rest.index('<script src="https://cdn.jsdelivr.net/npm/lenis')],
        consent=rest[rest.index('<div class="consent"'):rest.index('<!-- Cloudflare Web Analytics -->')],
        touch_js=rest[rest.index('<!-- End Cloudflare Web Analytics -->') + len('<!-- End Cloudflare Web Analytics -->'):])


BRON = {'nl': lees('nl'), 'en': lees('en')}


def _(s):
    """Geeft de tekst in de taal van de pagina die nu gebouwd wordt."""
    if TAAL == 'nl':
        return s
    if s not in EN:
        if s not in ONTBREEKT:
            ONTBREEKT.append(s)
        return s
    return EN[s]


def href(pad):
    """Adres van een pagina in de huidige taal. pad = het Nederlandse pad, '' = de homepage."""
    if pad == '':
        return '/nl/' if TAAL == 'nl' else '/en/'
    return '/' + (pad if TAAL == 'nl' else PAD_EN[pad])


CSS = """
.hero.sub{min-height:0;display:block;padding:150px 0 64px}
.hero.sub h1{max-width:820px;font-size:clamp(34px,5vw,60px)}
.hero.sub p{max-width:640px}
.crumb{position:relative;font-size:13px;color:var(--muted)}
.crumb a{color:var(--muted);text-decoration:underline;text-underline-offset:3px}
.sec{padding:84px 0}
.sec.alt{background:var(--surface);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.sec h2{max-width:760px}
.sub2{color:var(--muted);font-size:17px;line-height:1.6;margin-top:14px;max-width:620px}
.ic{width:72px;height:72px;border-radius:20px;display:grid;place-items:center;color:var(--blue);background:rgba(2,132,199,.08);border:1px solid rgba(2,132,199,.22);transition:background .5s,color .5s,transform .5s var(--ease),box-shadow .5s}
.ic svg{width:32px;height:32px;fill:none;stroke:currentColor;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round}
.ic.sm{width:48px;height:48px;border-radius:14px}.ic.sm svg{width:22px;height:22px}
.flow{--n:3;--t:7s;position:relative;display:grid;grid-template-columns:repeat(var(--n),1fr);margin-top:52px}
.flow .rail{position:absolute;top:35px;height:2px;left:calc(50%/var(--n));right:calc(50%/var(--n));background:var(--line);overflow:hidden}
.flow .rail i{position:absolute;top:0;left:0;height:2px;width:70px;margin-left:-70px;background:linear-gradient(90deg,transparent,var(--sky),var(--blue));animation:rail var(--t) linear infinite}
@keyframes rail{0%{left:0}100%{left:calc(100%*var(--n)/(var(--n) - 1) + 70px)}}
.node{position:relative;display:flex;flex-direction:column;align-items:center;text-align:center;padding:0 10px}
.node .ic{background:var(--bg);animation:lit var(--t) linear infinite;animation-delay:calc(var(--t)/var(--n)*var(--i))}
.sec.alt .node .ic{background:var(--surface)}
@keyframes lit{0%{background:var(--navy);color:#fff;transform:scale(1.1);box-shadow:0 10px 30px rgba(2,132,199,.28)}14%{background:var(--navy);color:#fff;transform:scale(1.1);box-shadow:0 10px 30px rgba(2,132,199,.28)}22%,100%{transform:none;box-shadow:none}}
html[data-theme=dark] .node .ic{animation-name:litd}
@keyframes litd{0%,14%{background:var(--sky);color:#0b1220;transform:scale(1.1)}22%,100%{transform:none}}
.node b{display:block;font-size:17px;font-weight:600;margin-top:18px;color:var(--ink)}
.node span{display:block;font-size:14.5px;color:var(--muted);line-height:1.5;margin-top:6px;max-width:230px}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:34px}
.chip{display:inline-flex;align-items:center;gap:10px;height:46px;padding:0 18px 0 12px;border:1px solid var(--line);border-radius:999px;background:var(--bg);font-size:15px;font-weight:500;color:var(--ink)}
.chip svg{width:20px;height:20px;fill:none;stroke:var(--blue);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:18px;margin-top:48px}
.tiles.t2{grid-template-columns:repeat(2,1fr);max-width:820px}
.tile{border:1px solid var(--line);border-radius:20px;background:var(--bg);padding:28px;transition:transform .5s var(--ease),border-color .5s,box-shadow .5s}
.tile:hover{transform:translateY(-4px);border-color:rgba(2,132,199,.4);box-shadow:0 18px 40px rgba(30,58,95,.08)}
.tile:hover .ic{background:var(--navy);color:var(--bg)}
.tile b{display:block;font-size:19px;font-weight:600;margin-top:20px;color:var(--ink)}
.tile span{display:block;font-size:15px;color:var(--muted);line-height:1.55;margin-top:8px}
a.tile{display:block;text-decoration:none}
.tile .go{display:inline-flex;align-items:center;gap:8px;margin-top:18px;color:var(--blue);font-weight:500;font-size:15px}
.tile .go svg{width:18px;height:18px}
.ba{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:48px}
.ba>div{border:1px solid var(--line);border-radius:20px;background:var(--bg);padding:26px}
.ba .lab{font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--muted)}
.ba .row{display:flex;align-items:flex-start;gap:6px;margin-top:22px}
.ba .it{flex:1;display:flex;flex-direction:column;align-items:center;text-align:center;font-size:14px;color:var(--muted);gap:10px}
.ba .ar{margin-top:14px;color:var(--line);flex:none}.ba .ar svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.ba .old .ic{color:#b45309;background:rgba(217,119,6,.08);border-color:rgba(217,119,6,.25)}
.ba .new{border-color:rgba(2,132,199,.4)}.ba .new .lab{color:var(--blue)}
.faq{max-width:820px;margin-top:8px}
.faq details{border-bottom:1px solid var(--line)}
.faq summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:20px;padding:24px 0;font-size:19px;font-weight:600;color:var(--ink)}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"";flex:none;width:12px;height:12px;border-right:2px solid var(--blue);border-bottom:2px solid var(--blue);transform:rotate(45deg);transition:transform .4s var(--ease);margin-right:6px}
.faq details[open] summary:after{transform:rotate(-135deg)}
.faq p{color:var(--muted);line-height:1.7;font-size:16.5px;padding:0 40px 26px 0}
.hero.sub.pj{padding:132px 0 44px}
.hero.sub.pj h1{font-size:clamp(28px,3.4vw,42px);max-width:760px}
.sec.tight{padding:56px 0 64px}
.lab{display:block;font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:var(--blue)}
.sec.tight .flow{margin-top:26px}.sec.tight .ba{margin-top:16px}.sec.tight .chips{margin-top:14px}
.sec.tight .lab.gap{margin-top:44px}
.pblock{border:1px solid var(--line);border-radius:22px;background:var(--bg);padding:32px 32px 36px;margin-top:22px}
.pblock h2{font-size:clamp(21px,2.2vw,26px);margin-top:0}
.pblock>p{color:var(--muted);font-size:16px;line-height:1.6;margin-top:8px;max-width:640px}
.pblock .flow{margin-top:34px}.pblock .node .ic{background:var(--bg)}
.pblock .go{display:inline-flex;align-items:center;gap:8px;margin-top:30px;color:var(--blue);font-weight:500;font-size:15px}.pblock .go svg{width:18px;height:18px}
.phs{display:flex;flex-wrap:wrap;gap:8px;margin-top:40px}
.phs button{font:inherit;font-size:14.5px;font-weight:500;display:inline-flex;align-items:center;gap:10px;height:44px;padding:0 18px 0 8px;border-radius:999px;border:1px solid var(--line);background:var(--bg);color:var(--muted);cursor:pointer;transition:background .4s,color .4s,border-color .4s}
.phs button i{font-style:normal;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;background:var(--surface);border:1px solid var(--line);font-size:13px;font-weight:600;transition:inherit}
.phs button.on{background:var(--navy);color:var(--bg);border-color:var(--navy)}.phs button.on i{background:var(--bg);color:var(--navy);border-color:var(--bg)}
.bpbox{position:relative;margin-top:18px;border:1px solid var(--line);border-radius:22px;background:var(--bg);overflow:hidden}
.bpscroll{overflow-x:auto;padding:18px 14px 6px;scrollbar-width:thin}
.bp{display:block;width:100%;min-width:820px;height:auto;--am:#d97706;--aml:rgba(217,119,6,.12);--bl:var(--blue);--bll:rgba(2,132,199,.12)}
.bp text{font-family:Inter,system-ui,sans-serif;fill:var(--ink)}
.bp .pool{fill:none;stroke:var(--line);stroke-width:1.5}
.bp .lane{font-size:12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;fill:var(--muted)}
.bp .vb{font-size:10.5px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;fill:var(--muted)}
.bp .g{opacity:0;transform:translateY(8px);transition:opacity .7s var(--ease),transform .7s var(--ease)}
.bp.st1 .g1,.bp.st2 .g2,.bp.st3 .g3{opacity:1;transform:none}
.bp .task rect{fill:var(--bg);stroke:var(--navy);stroke-width:1.8;transition:fill .6s,stroke .6s}
.bp .task text{font-size:13.5px;font-weight:500;text-anchor:middle}
.bp .ev{fill:var(--bg);stroke:var(--navy);stroke-width:1.8}.bp .ev.end{stroke-width:4.5}
.bp .gw{fill:var(--bg);stroke:var(--navy);stroke-width:1.8}
.bp .fl{fill:none;stroke:var(--navy);stroke-width:1.6;transition:stroke .6s,opacity .6s}
.bp .ah{fill:var(--navy);transition:fill .6s,opacity .6s}
.bp .sm{font-size:11.5px;fill:var(--muted);text-anchor:middle}
.bp .mk{fill:none;stroke:var(--navy);stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}
.bp .bd{opacity:0;transition:opacity .5s}
.bp .bd rect{fill:var(--am)}.bp .bd text{fill:#fff;font-size:11.5px;font-weight:600;text-anchor:middle}
.bp.st4 .tB rect{stroke:var(--am);fill:var(--aml)}.bp.st4 .b4{opacity:1}
.bp.st5 .loop{stroke:var(--am)}.bp.st5 .loopa{fill:var(--am)}.bp.st5 .b5{opacity:1}
.bp.st6 .tC rect{stroke:var(--am);fill:var(--aml)}.bp.st6 .b6{opacity:1}
.bp .m7{opacity:0;transition:opacity .6s}
.bp.st7 .tB rect,.bp.st7 .tC rect{stroke:var(--bl);fill:var(--bll)}
.bp.st7 .loop{stroke:var(--muted);stroke-dasharray:4 5;opacity:.45}.bp.st7 .loopa{fill:var(--muted);opacity:.45}.bp.st7 .nee{opacity:.45}
.bp.st7 .bd{opacity:0}.bp.st7 .m7{opacity:1}.bp.st7 .m0{opacity:0}
.bp .m7 path,.bp .m7 circle{fill:none;stroke:var(--bl);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
.bp .tok{opacity:0;fill:var(--sky);offset-path:path('M90 105 H220 V265 H956');offset-distance:0%}
.bp.st8 .tok{opacity:1;animation:tok 3.4s cubic-bezier(.45,0,.4,1) forwards}
@keyframes tok{0%{offset-distance:0%;opacity:1}92%{opacity:1}100%{offset-distance:100%;opacity:0}}
.bpcap{display:flex;gap:18px;align-items:center;border-top:1px solid var(--line);padding:20px 26px;min-height:92px}
.bpcap .num{flex:none;width:44px;height:44px;border-radius:50%;display:grid;place-items:center;background:var(--navy);color:var(--bg);font-weight:600}
.bpcap b{display:block;font-size:17px;font-weight:600;color:var(--ink)}
.bpcap span{display:block;color:var(--muted);font-size:15.5px;line-height:1.5;margin-top:3px}
.bpcap .tx{transition:opacity .35s}.bpcap .tx.out{opacity:0}
.bpbar{position:absolute;left:0;bottom:0;height:3px;background:linear-gradient(90deg,var(--sky),var(--blue));width:0;transition:width .6s var(--ease)}
.fnd{display:grid;grid-template-columns:minmax(0,1.15fr) 200px minmax(0,.85fr);align-items:center;margin-top:52px;max-width:1080px}
.fnd .fl{display:grid;gap:18px}
.fc{height:88px;display:flex;align-items:center;gap:18px;padding:0 22px;border:1px solid var(--line);border-left-width:5px;border-radius:16px;background:var(--bg);opacity:0;transform:translateX(-18px);transition:opacity .7s var(--ease),transform .7s var(--ease)}
.fnd.in .fc{opacity:1;transform:none}.fnd.in .fc:nth-child(2){transition-delay:.12s}.fnd.in .fc:nth-child(3){transition-delay:.24s}
.fc.c1{border-left-color:#38BDF8}.fc.c2{border-left-color:#0284C7}.fc.c3{border-left-color:var(--mk)}
.fc.c1 .ic{color:#38BDF8}.fc.c3 .ic{color:var(--mk)}
.fc b{display:block;font-size:19px;font-weight:600;color:var(--ink)}.fc span{display:block;font-size:14.5px;color:var(--muted);margin-top:2px}
.fs{width:200px;height:300px;display:block}
.fs path{fill:none;stroke-width:6;stroke-linecap:round;stroke-dasharray:100;stroke-dashoffset:100;transition:stroke-dashoffset 1.1s cubic-bezier(.65,0,.35,1) .45s}
.fs polygon{opacity:0;transition:opacity .4s 1.5s}
.fnd.in .fs path{stroke-dashoffset:0}.fnd.in .fs polygon{opacity:1}
.fr{border-radius:22px;padding:34px 30px;background:linear-gradient(140deg,#1E3A5F,#162c49);color:#fff;opacity:0;transform:scale(.94);transition:opacity .7s 1.5s,transform .7s var(--ease) 1.5s;box-shadow:0 24px 50px rgba(30,58,95,.22)}
.fnd.in .fr{opacity:1;transform:none}
.fr small{display:block;font-size:12px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#8fd0f7}
.fr b{display:block;font-size:clamp(20px,2vw,25px);font-weight:600;line-height:1.25;margin-top:10px;letter-spacing:-.01em}
.priv{background:linear-gradient(140deg,#162c49,#1E3A5F 60%,#1f4a78);color:#fff;--mk:#fff;--line:rgba(255,255,255,.16)}
html[data-theme=dark] .priv{background:linear-gradient(140deg,#0f1b2e,#12233d);border-top:1px solid #223047;border-bottom:1px solid #223047}
.priv .eyebrow{color:#8fd0f7}.priv h2{color:#fff}
.pgrid{display:grid;grid-template-columns:1fr 1fr;gap:64px;align-items:center}
.plist{list-style:none;margin-top:30px;display:grid;gap:16px}
.plist li{display:flex;gap:14px;align-items:flex-start;font-size:17px;line-height:1.5;color:#e6eef7}
.plist svg{flex:none;width:24px;height:24px;margin-top:1px;fill:none;stroke:#38BDF8;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.pdemo{position:relative;display:grid;justify-items:center;gap:0}
.pdemo .vb{position:absolute;right:0;top:-26px;font-size:10.5px;font-weight:600;letter-spacing:.14em;text-transform:uppercase;color:#8fd0f7}
.pm{width:100%;border-radius:16px;padding:18px 20px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.16);font-size:16.5px;line-height:1.5;color:#fff}
.pm small{display:block;font-size:11.5px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:#8fd0f7;margin-bottom:6px}
.pm mark{color:#fff;border-radius:6px;padding:1px 7px;font-weight:600}
.pm .nm{background:rgba(217,119,6,.55)}.pm .ph{background:rgba(56,189,248,.35);animation:phb 4s ease-in-out infinite}
@keyframes phb{0%,35%{background:rgba(56,189,248,.15)}55%{background:rgba(56,189,248,.7)}100%{background:rgba(56,189,248,.35)}}
.pline{position:relative;width:2px;height:34px;background:rgba(255,255,255,.2);overflow:hidden}
.pline i{position:absolute;left:0;width:2px;height:14px;top:-14px;background:#38BDF8;animation:pl 4s linear infinite}
.pline.l2 i{animation-delay:.9s}
@keyframes pl{0%{top:-14px}25%,100%{top:34px}}
.pshield{width:68px;height:68px;border-radius:50%;display:grid;place-items:center;background:#38BDF8;color:#0f2540;box-shadow:0 0 0 0 rgba(56,189,248,.5);animation:psh 4s ease-out infinite}
.pshield svg{width:32px;height:32px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
@keyframes psh{0%,18%{box-shadow:0 0 0 0 rgba(56,189,248,.55)}45%,100%{box-shadow:0 0 0 20px rgba(56,189,248,0)}}
.tiles.t3 .tile{padding:24px}
.hero.sub p.crumb{font-size:13.5px;line-height:1.4}
.priv .go{display:inline-flex;align-items:center;gap:8px;margin-top:30px;color:#fff;font-weight:500;font-size:15.5px;border-bottom:1px solid rgba(255,255,255,.4);padding-bottom:3px}
.priv .go svg{width:18px;height:18px}
.fqs{padding:64px 0 84px;text-align:center;scroll-margin-top:90px}
.fq>summary{list-style:none;display:inline-flex;align-items:center;gap:12px;height:54px;padding:0 28px;border-radius:999px;border:1px solid var(--line);background:var(--bg);font-size:16px;font-weight:600;color:var(--ink);cursor:pointer;transition:border-color .4s,background .4s,color .4s,box-shadow .4s}
.fq>summary::-webkit-details-marker{display:none}
.fq>summary:hover{border-color:var(--navy);box-shadow:0 10px 26px rgba(30,58,95,.08)}
.fq>summary svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;transition:transform .4s var(--ease)}
.fq>summary i{font-style:normal;display:grid;place-items:center;min-width:24px;height:24px;border-radius:999px;background:var(--surface);border:1px solid var(--line);font-size:12.5px;color:var(--muted)}
.fq[open]>summary{background:var(--navy);color:var(--bg);border-color:var(--navy)}
.fq[open]>summary svg{transform:rotate(180deg)}
.fq .faq{margin:30px auto 0;text-align:left;animation:fqin .6s var(--ease)}
@keyframes fqin{from{opacity:0;transform:translateY(10px)}}
.moms{display:grid;grid-template-columns:repeat(3,1fr);gap:20px;margin-top:48px}
.mom{border:1px solid var(--line);border-radius:22px;background:var(--bg);overflow:hidden;display:flex;flex-direction:column;transition:transform .5s var(--ease),border-color .5s,box-shadow .5s}
.mom:hover{transform:translateY(-4px);border-color:rgba(2,132,199,.4);box-shadow:0 18px 40px rgba(30,58,95,.08)}
.mom .vis{height:156px;display:grid;place-items:center;background:linear-gradient(180deg,rgba(2,132,199,.08),rgba(2,132,199,0));border-bottom:1px solid var(--line)}
.mom .vis svg{width:210px;height:116px;fill:none;stroke-linecap:round;stroke-linejoin:round}
.mom .mb{padding:24px 26px 26px;display:flex;flex-direction:column;flex:1}
.mom .nr{font-size:12px;font-weight:600;letter-spacing:.14em;color:var(--blue)}
.mom h3{font-size:22px;font-weight:600;letter-spacing:-.01em;margin-top:6px;color:var(--ink)}
.mom .mb>p{color:var(--muted);font-size:15.5px;line-height:1.55;margin-top:10px}
.v-g rect{transform-box:fill-box;transform-origin:bottom;animation:vg 5s var(--ease) infinite}
.v-g rect:nth-of-type(2){animation-delay:.14s}.v-g rect:nth-of-type(3){animation-delay:.28s}.v-g rect:nth-of-type(4){animation-delay:.42s}
@keyframes vg{0%,8%{transform:scaleY(.28)}42%,86%{transform:scaleY(1)}100%{transform:scaleY(.28)}}
.v-g .tr{stroke-dasharray:100;animation:vgl 5s var(--ease) infinite}
@keyframes vgl{0%,20%{stroke-dashoffset:100}58%,86%{stroke-dashoffset:0}100%{stroke-dashoffset:100}}
.v-t .dot{offset-path:path('M36 60 C 80 14, 130 106, 174 60');animation:vt 4.6s cubic-bezier(.6,0,.3,1) infinite}
@keyframes vt{0%,10%{offset-distance:0%}68%,90%{offset-distance:100%;opacity:1}100%{offset-distance:100%;opacity:0}}
.v-t .b{animation:vtb 4.6s linear infinite}
@keyframes vtb{0%,62%{fill-opacity:0}72%,92%{fill-opacity:.18}100%{fill-opacity:0}}
.v-v .on{animation:vv 5s var(--ease) infinite}.v-v .off{animation:vvo 5s var(--ease) infinite}
@keyframes vv{0%,22%{opacity:0;transform:translateY(-8px)}44%,88%{opacity:1;transform:none}100%{opacity:0}}
@keyframes vvo{0%,22%{opacity:1}44%,88%{opacity:0}100%{opacity:1}}
.st{display:grid;grid-template-columns:repeat(3,1fr);border:1px solid var(--line);border-radius:22px;background:var(--bg);overflow:hidden;margin-top:48px}
.stc{padding:28px 28px 30px;border-right:1px solid var(--line)}.stc:nth-child(3){border-right:0}
.sth{display:flex;align-items:center;gap:14px}.sth b{font-size:19px;font-weight:600;color:var(--ink)}
.stv{display:block;width:100%;max-width:250px;height:auto;margin:22px 0 6px;fill:none;stroke-linecap:round;stroke-linejoin:round}
.stv text{font-family:Inter,system-ui,sans-serif;font-size:11px;font-weight:600;fill:var(--ink);stroke:none;text-anchor:middle}
.stc ul{list-style:none;margin-top:14px;display:grid;gap:10px}
.stc li{display:flex;gap:10px;align-items:center;font-size:15.5px;color:var(--ink)}
.stc li svg{flex:none;width:20px;height:20px;fill:none;stroke:var(--blue);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.stf{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;border-top:1px solid var(--line);padding:18px 28px;background:var(--surface);color:var(--ink);font-weight:500;font-size:15.5px;transition:background .4s}
.stf>span{display:inline-flex;align-items:center;gap:10px}.stf svg{width:20px;height:20px;fill:none;stroke:var(--blue);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.stf .go{color:var(--blue)}.stf:hover .go svg{transform:translateX(4px)}.stf .go svg{transition:transform .4s var(--ease)}
.s-o .dot{animation:so 3.6s linear infinite}
@keyframes so{0%{transform:translateX(0);opacity:0}8%{opacity:1}92%{opacity:1}100%{transform:translateX(168px);opacity:0}}
.s-f rect{animation:sf 4.5s linear infinite}.s-f rect:nth-of-type(2){animation-delay:1.1s}.s-f rect:nth-of-type(3){animation-delay:2.2s}
@keyframes sf{0%,4%{fill:rgba(2,132,199,0)}10%,30%{fill:rgba(2,132,199,.2)}40%,100%{fill:rgba(2,132,199,0)}}
.s-d .ln{stroke-dasharray:100;animation:sd 5s var(--ease) infinite}
@keyframes sd{0%,6%{stroke-dashoffset:100}55%,90%{stroke-dashoffset:0}100%{stroke-dashoffset:100}}
.licht{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin-top:16px}
.licht>div{display:flex;gap:16px;align-items:center;border:1px solid var(--line);border-radius:18px;background:var(--bg);padding:20px 22px}
.licht i{flex:none;width:30px;height:30px;border-radius:50%;background:var(--c);box-shadow:0 0 0 0 var(--c);animation:li 4.5s ease-out infinite}
.licht>div:nth-child(2) i{animation-delay:1.5s}.licht>div:nth-child(3) i{animation-delay:3s}
@keyframes li{0%{box-shadow:0 0 0 0 var(--c)}30%,100%{box-shadow:0 0 0 14px transparent}}
.licht b{display:block;font-size:17px;font-weight:600;color:var(--ink)}.licht span{display:block;font-size:14.5px;color:var(--muted);margin-top:2px;line-height:1.45}
@media (max-width:900px){.moms,.st,.licht{grid-template-columns:1fr}.stc{border-right:0;border-bottom:1px solid var(--line)}.stc:nth-child(3){border-bottom:0}.fqs{padding:48px 0 64px}}
@media (prefers-reduced-motion:reduce){.v-g rect,.v-g .tr,.v-t .dot,.v-t .b,.v-v .on,.v-v .off,.s-o .dot,.s-f rect,.s-d .ln,.licht i,.fq .faq{animation:none}.v-v .off{opacity:0}.v-t .dot{offset-distance:100%}}
@media (max-width:900px){.fnd{grid-template-columns:1fr;gap:18px}.fs{display:none}.fc{height:auto;padding:16px 18px}.pgrid{grid-template-columns:1fr;gap:54px}.pblock{padding:22px 18px 26px}.bpcap{padding:16px 16px;min-height:112px}}
@media (prefers-reduced-motion:reduce){.fc,.fr,.fnd .fs polygon{opacity:1;transform:none}.fs path{stroke-dashoffset:0}.pm .ph,.pline i,.pshield{animation:none}.bp .g{transition:none}}
@media (max-width:900px){.tiles,.tiles.t2,.ba{grid-template-columns:1fr}
.flow{grid-template-columns:1fr;gap:26px}.flow .rail{display:none}.node{flex-direction:row;align-items:center;text-align:left;gap:18px;padding:0}.node b{margin-top:0}.node .ic{flex:none}.sec{padding:64px 0}}
@media (prefers-reduced-motion:reduce){.flow .rail i,.node .ic{animation:none}}
"""

PAGE_JS = """<script>
(function(){
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelector('.hero').classList.add('in');
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.12});
document.querySelectorAll('.rv').forEach(function(el){io.observe(el)});
var fq=document.querySelector('details.fq');
if(fq&&location.hash==='#'+fq.id){fq.open=true;setTimeout(function(){fq.scrollIntoView({behavior:reduce?'auto':'smooth',block:'start'})},200)}
if(fq)fq.addEventListener('toggle',function(){history.replaceState(null,'',fq.open?'#'+fq.id:location.pathname)});
(function(){var box=document.getElementById('bpbox');if(!box)return;
var svg=box.querySelector('.bp'),sc=box.querySelector('.bpscroll'),tx=box.querySelector('.tx'),num=box.querySelector('.num'),bar=box.querySelector('.bpbar'),ph=[].slice.call(document.querySelectorAll('.phs button'));
var S=JSON.parse(box.getAttribute('data-steps')),cur=-1,timer=null,seen=false;
function go(i){cur=i;for(var k=1;k<=S.length;k++)svg.classList.toggle('st'+k,k<=i+1);
var s=S[i];ph.forEach(function(b,j){b.classList.toggle('on',j===s.p);b.setAttribute('aria-pressed',j===s.p?'true':'false')});
tx.classList.add('out');setTimeout(function(){tx.innerHTML='<b>'+s.h+'</b><span>'+s.t+'</span>';num.textContent=s.p+1;tx.classList.remove('out')},reduce?0:220);
bar.style.width=((i+1)/S.length*100)+'%';
if(sc.scrollWidth>sc.clientWidth+4)sc.scrollTo({left:Math.max(0,s.x/1000*svg.getBoundingClientRect().width-sc.clientWidth/2),behavior:reduce?'auto':'smooth'})}
function next(){if(cur>=S.length-1){timer=setTimeout(function(){for(var k=1;k<=S.length;k++)svg.classList.remove('st'+k);cur=-1;timer=setTimeout(next,700)},5200);return}go(cur+1);timer=setTimeout(next,cur===S.length-1?100:3000)}
ph.forEach(function(b,j){b.addEventListener('click',function(){clearTimeout(timer);for(var i=0;i<S.length;i++)if(S[i].p===j){go(i);break}if(!reduce)timer=setTimeout(next,3600)})});
if(reduce){go(S.length-1);return}
new IntersectionObserver(function(es,o){es.forEach(function(e){if(e.isIntersecting&&!seen){seen=true;o.disconnect();next()}})},{threshold:.35}).observe(box);
})();
var hdr=document.getElementById('hdr'),last=0,tt=document.getElementById('totop');
function onScroll(){var y=window.scrollY,mx=document.documentElement.scrollHeight-innerHeight;document.getElementById('pring').style.strokeDashoffset=170-170*Math.min(1,y/mx);tt.classList.toggle('show',y>innerHeight*.8);hdr.classList.toggle('scrolled',y>10);document.body.classList.toggle('past-top',y>40);hdr.classList.toggle('hide',y>last&&y>400);last=y}
addEventListener('scroll',onScroll,{passive:true});onScroll();
document.querySelectorAll('a[href^="#"]').forEach(function(a){a.addEventListener('click',function(e){var el=document.querySelector(a.getAttribute('href'));if(!el)return;e.preventDefault();window.closeMenu&&window.closeMenu();el.scrollIntoView({behavior:reduce?'auto':'smooth'})})});
if(matchMedia('(hover:hover) and (pointer:fine)').matches){var cur=document.getElementById('cur'),ring=document.getElementById('ring'),mx=innerWidth/2,my=innerHeight/2,rx=mx,ry=my;addEventListener('pointermove',function(e){mx=e.clientX;my=e.clientY;cur.style.transform='translate3d('+mx+'px,'+my+'px,0)'});(function loop(){rx+=(mx-rx)*.16;ry+=(my-ry)*.16;ring.style.transform='translate3d('+rx+'px,'+ry+'px,0)';requestAnimationFrame(loop)})();document.querySelectorAll('a,button,.tile,summary').forEach(function(el){el.addEventListener('pointerenter',function(){ring.classList.add('big')});el.addEventListener('pointerleave',function(){ring.classList.remove('big')})})}
})();
</script>
"""

I = {
 'zoek': '<circle cx="11" cy="11" r="6"/><path d="m16 16 4.5 4.5"/>',
 'kies': '<path d="M3 12h6c3 0 3-6 7-6h5M9 12c3 0 3 6 7 6h5M9 12h12"/>',
 'bouw': '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
 'ai': '<path d="M11 3l1.8 4.7L17.5 9.5l-4.7 1.8L11 16l-1.8-4.7L4.5 9.5l4.7-1.8z"/><path d="M18.5 14.5l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/>',
 'link': '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
 'schrap': '<circle cx="6" cy="7" r="2.5"/><circle cx="6" cy="17" r="2.5"/><path d="M8 8.5 20 18M8 15.5 20 6"/>',
 'lamp': '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.3 1 2.1h5c0-.8.4-1.6 1-2.1A6 6 0 0 0 12 3z"/>',
 'meter': '<path d="M4 17a8 8 0 1 1 16 0"/><path d="m12 17 4-6"/>',
 'schild': '<path d="M12 3 4.5 6v5.5c0 4.6 3.1 7.9 7.5 9.5 4.4-1.6 7.5-4.9 7.5-9.5V6z"/><path d="m8.8 12 2.2 2.2 4.2-4.4"/>',
 'gesprek': '<path d="M4 5h16v11H9l-5 4z"/>',
 'bliksem': '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 'wissel': '<path d="M4 8h14l-3-3M20 16H6l3 3"/>',
 'terug': '<path d="M19.5 10A8 8 0 0 0 5.2 7.2"/><path d="M4.5 3.5v4h4"/><path d="M4.5 14a8 8 0 0 0 14.3 2.8"/><path d="M19.5 20.5v-4h-4"/>',
 'groei': '<path d="m3 17 6-6 4 4 8-8"/><path d="M14 7h7v7"/>',
 'leeg': '<circle cx="12" cy="8" r="3.5" stroke-dasharray="2.5 2.5"/><path d="M5 20c0-4 3-6 7-6s7 2 7 6" stroke-dasharray="2.5 2.5"/>',
 'roer': '<circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2.2"/><path d="M12 2v7.8M12 14.2V22M2 12h7.8M14.2 12H22"/>',
 'duo': '<circle cx="8" cy="9" r="3"/><path d="M2 20c0-3.5 2.5-5.5 6-5.5s6 2 6 5.5"/><circle cx="17.5" cy="10" r="2.4"/><path d="M17 14.6c2.8 0 5 1.6 5 4.6"/>',
 'stroom': '<rect x="3" y="3" width="6" height="6" rx="1"/><rect x="15" y="15" width="6" height="6" rx="1"/><path d="M6 9v4a2 2 0 0 0 2 2h7"/>',
 'bon': '<path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
 'staven': '<path d="M5 20V11M10.5 20V5M16 20v-7M21 20H2"/>',
 'rapport': '<rect x="6" y="4" width="12" height="17" rx="2"/><path d="M9 4h6v3H9zM9 11h6M9 15h4"/>',
 'mail': '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
 'scan': '<path d="M4 8V5h3M20 8V5h-3M4 16v3h3M20 16v3h-3M3 12h18"/>',
 'print': '<path d="M7 8V3h10v5M7 17H4v-7h16v7h-3"/><path d="M7 14h10v7H7z"/>',
 'pen': '<path d="m4 20 1-4L16 5l3 3L8 19z"/>',
 'slot': '<rect x="5" y="11" width="14" height="10" rx="2.2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/><path d="M12 15v2.2"/>',
 'wagen': '<path d="M2 7h11v9H2zM13 10h4l3 3v3h-7z"/><circle cx="6" cy="17.5" r="1.8"/><circle cx="16.5" cy="17.5" r="1.8"/>',
}
EYE = '<svg class="em" viewBox="0 0 150 140"><use href="#mark"/></svg>'
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def ic(k, sm=False):
    return '<div class="ic%s"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></div>' % (' sm' if sm else '', I[k])


def sec(eyebrow, h2, body, alt=False, sub=''):
    return ('<section class="sec%s"><div class="wrap"><p class="eyebrow rv">%s%s</p><h2 class="rv">%s</h2>%s%s</div></section>\n'
            % (' alt' if alt else '', EYE, _(eyebrow), _(h2), ('<p class="sub2 rv">%s</p>' % _(sub)) if sub else '', body))


def flow(items, t=7):
    n = len(items)
    return ('<div class="flow rv" style="--n:%d;--t:%ds"><div class="rail"><i></i></div>' % (n, t)
            + ''.join('<div class="node" style="--i:%d">%s<div><b>%s</b>%s</div></div>' % (i, ic(k), _(b), ('<span>%s</span>' % _(s)) if s else '')
                      for i, (k, b, s) in enumerate(items)) + '</div>')


def chips(items):
    return '<div class="chips rv">' + ''.join('<span class="chip"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg>%s</span>' % (I[k], _(t)) for k, t in items) + '</div>'


def faq(items):
    return '<div class="faq">' + ''.join('<details%s><summary>%s</summary><p>%s</p></details>' % (' open' if i == 0 else '', _(q), _(a)) for i, (q, a) in enumerate(items)) + '</div>'


def bpmn():
    fasen = ['In kaart brengen', 'Kiezen wat past', 'Bouwen en overdragen']
    steps = [dict(p=f, x=x, h=_(fasen[f]), t=_(t)) for f, x, t in [
        (0, 160, 'Elke stap krijgt een plek: wie doet wat en waar?'),
        (0, 440, 'Ook de stappen die nooit zijn opgeschreven.'),
        (0, 780, 'Beslismomenten en lussen worden zichtbaar.'),
        (1, 390, 'Handwerk: hier wordt overgetypt.'),
        (1, 550, 'Dubbel werk: dezelfde stap, nog een keer.'),
        (1, 570, 'Wachttijd: werk ligt stil tot iemand tijd heeft.'),
        (2, 480, 'Per knelpunt de eenvoudigste oplossing die werkt.'),
        (2, 700, 'Het proces loopt door. Het team neemt het over.'),
    ]]
    ah = lambda x, y, c='ah': '<path class="%s" d="M%d %d l-9 -4.5 v9z"/>' % (c, x, y)
    task = lambda cls, x, y, w, label: '<g class="task %s"><rect x="%d" y="%d" width="%d" height="60" rx="10"/><text x="%d" y="%d">%s</text></g>' % (cls, x, y, w, x + w / 2, y + 40, _(label))

    def badge(cls, x, y, w, label):
        label = _(label)
        w = max(w, round(26 + 6.9 * len(label)))  # het label past ook in een langere vertaling
        return '<g class="bd %s"><rect x="%d" y="%d" width="%d" height="22" rx="11"/><text x="%d" y="%d">%s</text></g>' % (cls, x - w / 2, y, w, x, y + 15, label)
    person = '<g class="mk m0"><circle cx="166" cy="87" r="2.8"/><path d="M161 96c0-3.4 2.2-4.8 5-4.8s5 1.4 5 4.8"/></g>'
    gear = lambda x, y: '<g class="m7"><circle cx="%d" cy="%d" r="3"/><path d="M%d %dv-3M%d %dv3M%d %dh-3M%d %dh3M%d %dl-2-2M%d %dl2 2M%d %dl-2 2M%d %dl2-2"/></g>' % (
        x, y, x, y - 5, x, y + 5, x - 5, y, x + 5, y, x - 3.6, y - 3.6, x + 3.6, y + 3.6, x - 3.6, y + 3.6, x + 3.6, y - 3.6)
    svg = ('<svg class="bp" viewBox="0 0 1000 370" role="img" aria-label="%s">' % _('Voorbeeld van een proces in BPMN: formulier invullen, overtypen, controleren, akkoord en verwerken')
           + '<rect class="pool" x="10" y="24" width="980" height="326" rx="12"/><path class="pool" d="M46 24v326M10 187h980"/>'
           + '<text class="lane" transform="translate(33 106) rotate(-90)" text-anchor="middle">%s</text>' % _('Werkvloer')
           + '<text class="lane" transform="translate(33 268) rotate(-90)" text-anchor="middle">%s</text>' % _('Kantoor')
           + '<text class="vb" x="988" y="15" text-anchor="end">%s</text>' % _('Voorbeeld')
           + '<g class="g g1"><circle class="ev" cx="90" cy="105" r="15"/><path class="fl" d="M105 105H140"/>' + ah(149, 105)
           + task('tA', 150, 75, 140, 'Formulier invullen') + person + '</g>'
           + '<g class="g g2"><path class="fl" d="M220 135V265H310"/>' + ah(319, 265) + task('tB', 320, 235, 140, 'Overtypen') + gear(337, 249)
           + '<path class="fl" d="M460 265H490"/>' + ah(499, 265) + task('tC', 500, 235, 140, 'Controleren') + gear(517, 249) + '</g>'
           + '<g class="g g3"><path class="fl" d="M640 265H674"/>' + ah(683, 265)
           + '<path class="gw" d="M710 238l27 27-27 27-27-27z"/><path class="mk" d="M702 257l16 16M718 257l-16 16"/><text class="sm" x="710" y="312">%s</text>' % _('Akkoord?')
           + '<path class="fl loop" d="M710 238V207H390V226"/><path class="ah loopa" d="M390 235l-4.5-9h9z"/><text class="sm nee" x="726" y="224">%s</text>' % _('nee')
           + '<path class="fl" d="M737 265H770"/>' + ah(779, 265) + '<text class="sm" x="756" y="257">%s</text>' % _('ja')
           + task('tD', 780, 235, 130, 'Verwerken') + '<path class="fl" d="M910 265H932"/>' + ah(941, 265) + '<circle class="ev end" cx="956" cy="265" r="13"/></g>'
           + badge('b4', 390, 304, 82, 'handwerk') + badge('b5', 550, 196, 96, 'dubbel werk') + badge('b6', 570, 304, 82, 'wachttijd')
           + '<circle class="tok" r="7"/></svg>')
    phs = '<div class="phs rv" role="group" aria-label="%s">' % _('Fasen') + ''.join(
        '<button type="button" aria-pressed="false"><i>%d</i>%s</button>' % (i + 1, _(n)) for i, n in enumerate(fasen)) + '</div>'
    return (phs + '<div class="bpbox rv" id="bpbox" data-steps=\'%s\'><div class="bpscroll">%s</div>'
            '<div class="bpcap" aria-live="polite"><div class="num">1</div><div class="tx"><b>%s</b><span>%s</span></div></div>'
            '<div class="bpbar"></div></div>' % (json.dumps(steps, ensure_ascii=False).replace("'", '&#39;'), svg, steps[0]['h'], steps[0]['t']))


def fund():
    rows = [('c1', 'lamp', 'Slimmer', 'Systemen die met elkaar praten'), ('c2', 'meter', 'Efficiënter', 'Werk dat niet ligt te wachten'),
            ('c3', 'schild', 'Veiliger', 'Privacy en gegevens beschermd')]
    return ('<div class="fnd rv"><div class="fl">' + ''.join('<div class="fc %s">%s<div><b>%s</b><span>%s</span></div></div>' % (c, ic(k, True), _(b), _(s)) for c, k, b, s in rows)
            + '</div><svg class="fs" viewBox="0 0 200 300" aria-hidden="true"><path pathLength="100" d="M4 44C100 44 90 150 150 150" stroke="#38BDF8"/>'
            '<path pathLength="100" d="M4 256C100 256 90 150 150 150" style="stroke:var(--mk)"/><path pathLength="100" d="M4 150H176" stroke="#0284C7"/>'
            '<polygon points="172,136 198,150 172,164" style="fill:var(--mk)"/></svg>'
            + '<div class="fr"><small>%s</small><b>%s</b></div></div>' % (_('Uw bedrijfsproces'), _('Eén proces dat op alle drie klopt')))


CHK = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8.2 12.2 2.6 2.6 5-5.2"/></svg>'


def pdemo(terug=False):
    lijn = '<div class="pline%s"><i></i></div>'
    naam = '<mark class="nm">Johanna de Vries</mark>'   # verzonnen naam
    bericht = lambda wie, tekst: '<div class="pm"><small>%s</small>%s</div>' % (_(wie), tekst)
    h = ('<div class="pdemo rv"><span class="vb">%s</span>' % _('Voorbeeld')
         + bericht('Medewerker typt', _('Vat de brief van %s samen.') % naam)
         + lijn % '' + '<div class="pshield"><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg></div>' % I['slot'] + lijn % ' l2'
         + bericht('AI ontvangt', _('Vat de brief van %s samen.') % ('<mark class="ph">%s</mark>' % _('[PERSOON]'))))
    if terug:
        h += lijn % ' l2' + bericht('Medewerker leest', _('%s vraagt om uitstel van betaling.') % naam)
    return h + '</div>'


def priv(titel='AI gebruiken met minder privacyrisico', punten=None, link=True, terug=False):
    punten = punten or ['Welke gegevens gaan in welke AI-tool?', 'Wie ziet welke gegevens en is dat nodig?',
                        'Herkende persoonsgegevens vervangen voordat een vraag weggaat']
    go = '<a class="go rv" href="%s">%s %s</a>' % (href('projecten/privacylaag/'), _('Bekijk de privacylaag'), ARROW) if link else ''
    return ('<section class="sec priv"><div class="wrap pgrid"><div><p class="eyebrow rv">%s%s</p>'
            '<h2 class="rv">%s</h2><ul class="plist rv">%s</ul>%s</div>%s</div></section>\n'
            % (EYE, _('Privacy &amp; dataveiligheid'), _(titel), ''.join('<li>%s<span>%s</span></li>' % (CHK, _(t)) for t in punten), go, pdemo(terug)))


def momenten():
    v_groei = ('<svg class="v-g" viewBox="0 0 210 116" aria-hidden="true"><path d="M30 98h150" stroke="var(--line)" stroke-width="2"/>'
               '<rect x="44" y="72" width="20" height="26" rx="4" fill="#38BDF8"/><rect x="78" y="58" width="20" height="40" rx="4" fill="#38BDF8"/>'
               '<rect x="112" y="42" width="20" height="56" rx="4" fill="#0284C7"/><rect x="146" y="24" width="20" height="74" rx="4" style="fill:var(--mk)"/>'
               '<path class="tr" pathLength="100" d="M40 60 78 44 112 30 168 10" style="stroke:var(--mk)" stroke-width="2.5"/></svg>')
    v_trans = ('<svg class="v-t" viewBox="0 0 210 116" aria-hidden="true"><path d="M36 60 C 80 14, 130 106, 174 60" stroke="var(--line)" stroke-width="2.5" stroke-dasharray="3 7"/>'
               '<circle cx="36" cy="60" r="17" stroke="var(--muted)" stroke-width="2.5" stroke-dasharray="4 5" style="fill:var(--bg)"/>'
               '<circle class="b" cx="174" cy="60" r="17" stroke="#0284C7" stroke-width="3" fill="#0284C7" fill-opacity="0"/>'
               '<circle class="dot" r="8" fill="#38BDF8"/></svg>')
    pers = lambda x, extra: ('<g %s><circle cx="%d" cy="42" r="10"/><path d="M%d 84c0-14 8-20 18-20s18 6 18 20"/></g>' % (extra, x, x - 18))
    v_vac = ('<svg class="v-v" viewBox="0 0 210 116" aria-hidden="true">' + pers(48, 'stroke="var(--muted)" stroke-width="2.5" opacity=".55"') + pers(162, 'stroke="var(--muted)" stroke-width="2.5" opacity=".55"')
             + pers(105, 'class="off" stroke="#d97706" stroke-width="2.5" stroke-dasharray="4 5"') + pers(105, 'class="on" stroke="#0284C7" stroke-width="3.2"') + '</svg>')
    rows = [(v_groei, 'Groei', 'De organisatie groeit sneller dan de structuur. Werk leunt op mensen en losse lijstjes.'),
            (v_trans, 'Transitie', 'Een verandering die tijdelijk extra leiding vraagt.'),
            (v_vac, 'Leiderschapsvacuüm', 'Een stoel die tijdelijk leeg is.')]
    return '<div class="moms">' + ''.join(
        '<article class="mom rv"><div class="vis">%s</div><div class="mb"><span class="nr">0%d</span><h3>%s</h3><p>%s</p></div></article>' % (v, i + 1, _(t), _(speelt))
        for i, (v, t, speelt) in enumerate(rows)) + '</div>'


def sturing():
    box = lambda x: '<rect x="%d" y="18" width="46" height="30" rx="8" style="stroke:var(--mk);fill:var(--bg)" stroke-width="2"/>' % x
    v_ops = ('<svg class="stv s-o" viewBox="0 0 250 66" aria-hidden="true"><path d="M30 33h190" stroke="var(--line)" stroke-width="2"/>'
             + box(6) + box(102) + box(198) + '<circle class="dot" cx="42" cy="33" r="5.5" fill="#38BDF8"/></svg>')
    pil = lambda x, t: ('<rect x="%d" y="18" width="70" height="30" rx="15" stroke="#0284C7" stroke-width="2" fill="rgba(2,132,199,0)"/><text x="%d" y="37">%s</text>' % (x, x + 35, _(t)))
    v_fin = ('<svg class="stv s-f" viewBox="0 0 250 66" aria-hidden="true"><path d="M70 33h30M160 33h30" stroke="var(--line)" stroke-width="2"/>'
             + pil(4, 'Order') + pil(90, 'Factuur') + pil(176, 'Betaling') + '</svg>')
    v_dat = ('<svg class="stv s-d" viewBox="0 0 250 66" aria-hidden="true"><path d="M10 6v52h232" stroke="var(--line)" stroke-width="2"/>'
             '<path class="ln" pathLength="100" d="M18 48 60 40 100 44 142 26 184 30 236 10" stroke="#0284C7" stroke-width="3"/>'
             '<circle cx="142" cy="26" r="4" fill="#38BDF8"/><circle cx="236" cy="10" r="4" style="fill:var(--mk)"/></svg>')
    v = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>'
    cols = [('stroom', 'Operations', v_ops, ['Heldere workflows', 'Duidelijke verantwoordelijkheden', 'Voorspelbare operatie']),
            ('bon', 'Finance &amp; Order-to-Cash', v_fin, ['Snellere facturatie', 'Minder openstaande posten', 'Gezondere cashflow']),
            ('staven', 'Data &amp; sturing', v_dat, ['Financiële analyses', 'Heldere dashboards', 'Sturen op feiten'])]
    return ('<div class="st rv">' + ''.join(
        '<div class="stc"><div class="sth">%s<b>%s</b></div>%s<ul>%s</ul></div>' % (ic(k, True), _(t), vis, ''.join('<li>%s%s</li>' % (v, _(x)) for x in pts))
        for k, t, vis, pts in cols)
        + '<a class="stf" href="%s"><span><svg viewBox="0 0 24 24" aria-hidden="true">%s</svg>%s</span><span class="go">%s %s</span></a></div>'
        % (href('ai-consultancy/'), I['bliksem'], _('Automatiseren waar het loont'), _('AI-consultancy'), ARROW))


def werkwijze():
    return flow([('gesprek', 'Kennismaking', '30 minuten, vrijblijvend'), ('zoek', 'Analyse', 'Organisatie, processen, knelpunten'),
                 ('bliksem', 'Uitvoering', 'Sturen op concrete doelen'), ('wissel', 'Overdracht', 'Aan opvolger of team'),
                 ('terug', 'Reflectie', 'Samen terugblikken')], 10)


def licht():
    rij = lambda kleur, naam, regel: '<div style="--c:%s"><i></i><div><b>%s</b><span>%s</span></div></div>' % (kleur, _(naam), _(regel))
    return ('<div class="licht rv">' + rij('#16a34a', 'Groen', 'Mag') + rij('#d97706', 'Oranje', 'Alleen in de goedgekeurde omgeving')
            + rij('#dc2626', 'Rood', 'Nooit') + '</div>')


# Een project toevoegen: kopieer een blok. 'soort' komt niet in beeld (Joep wil geen label en overal "Eerst en nu").
# Verplicht: slug, slug_en (Engels adres), naam, soort, title, desc, h1, intro, kaart, stations, faq.
# Naar keuze: eerst + nu (twee rijen), tech (regel met techniek), extra (lijst van (label, functie die html geeft)), na (html onder het blok).
PROJECTEN = [
 dict(
  slug='opleverrapport-naar-bestelling', slug_en='completion-report-to-order', naam='Opleverrapport naar bestelling', soort='Uit de praktijk',
  title='Opleverrapport automatisch verwerken tot bestelling',
  desc='Projectvoorbeeld: opleverrapporten van monteurs worden automatisch uitgelezen, waarna de bestelling klaarstaat voor de leverancier. Zonder overtypen.',
  h1='Van <em>opleverrapport</em> naar automatische bestelling',
  intro='Het rapport van de monteur wordt automatisch uitgelezen. De bestelling staat daarna klaar voor de leverancier.',
  kaart='Rapport van de monteur wordt automatisch een bestelling.',
  stations=[('rapport', 'Opleveren', 'Monteur levert de klus op'), ('mail', 'Binnenkomen', 'Rapport komt binnen per e-mail'),
            ('scan', 'Uitlezen', 'Tekstherkenning leest het rapport'), ('bon', 'Klaarzetten', 'Bestelling staat klaar'),
            ('wagen', 'Leverancier', 'Klaar om door te geven')],
  eerst=[('print', 'Printen'), ('pen', 'Invullen met pen'), ('scan', 'Inscannen')],
  nu=[('mail', 'E-mail'), ('scan', 'Automatisch uitgelezen'), ('bon', 'Bestelling klaar')],
  tech=[('mail', 'Koppeling met e-mail'), ('scan', 'Tekstherkenning (OCR)'), ('stroom', 'Power Automate of Google Apps Script')],
  faq=[
   ('Is hier AI voor nodig?', 'In dit project niet. Tekstherkenning (OCR) en een koppeling met de mail waren genoeg.'),
   ('Werkt dit ook voor andere formulieren?', 'De aanpak is dezelfde: eerst het formulier volgen van werkvloer tot eindpunt, daarna kiezen wat past. Of het bij uw formulier werkt, blijkt in een kennismaking.'),
   ('Hoe snel wordt een rapport verwerkt?', 'Het systeem draait continu in plaats van op vaste momenten. Elke oplevering wordt meteen verwerkt.'),
  ],
 ),
 dict(
  slug='documentverwerking-met-ai', slug_en='document-processing-with-ai', naam='Documentverwerking met AI', soort='Oplossing',
  title='Documentverwerking met AI: facturen, orders en formulieren zonder overtypen',
  desc='Documentverwerking met AI: facturen, orders en formulieren worden uitgelezen, gecontroleerd en verwerkt. Bij twijfel beslist een medewerker.',
  h1='<em>Documenten</em> verwerken met AI',
  intro='Facturen, orders en formulieren worden uitgelezen, gecontroleerd en verwerkt. Bij twijfel beslist een medewerker.',
  kaart='Facturen, orders en formulieren zonder overtypen.',
  stations=[('scan', 'Uitlezen', 'Tekstherkenning haalt de tekst uit pdf of scan'), ('ai', 'Ordenen', 'Een taalmodel zet de tekst in vaste velden'),
            ('schild', 'Controleren', 'Tellen de bedragen op? Is de leverancier bekend?'), ('duo', 'Beslissen', 'Bij twijfel beslist een medewerker'),
            ('link', 'Verwerken', 'Via een koppeling het systeem in'), ('rapport', 'Vastleggen', 'Logboek van elke stap')],
  eerst=[('mail', 'Document binnen'), ('pen', 'Overtypen'), ('stroom', 'In het systeem')],
  nu=[('scan', 'Uitgelezen'), ('schild', 'Gecontroleerd'), ('stroom', 'In het systeem')],
  tech=[('scan', 'Tekstherkenning (OCR)'), ('ai', 'Taalmodel'), ('link', 'Koppeling met het systeem'), ('rapport', 'Logboek')],
  faq=[
   ('Beslist de AI zelf?', 'Nee. Bij twijfel gaat het document naar een medewerker. Die beslist.'),
   ('Welke gegevens haalt de AI uit een factuur?', 'Vaste velden zoals leverancier, factuurnummer, datum, bedrag en btw. Altijd in hetzelfde formaat.'),
   ('Is terug te zien wat er is gebeurd?', 'Ja. Het logboek legt vast wat de AI las, wat is gecontroleerd en wie heeft goedgekeurd.'),
  ],
 ),
 dict(
  slug='kennisassistent', slug_en='knowledge-assistant', naam='Kennisassistent', soort='Oplossing',
  title='Kennisassistent: antwoord uit eigen documenten, met bron',
  desc='Een kennisassistent geeft antwoord uit de eigen documenten van de organisatie en noemt de bron. Bestaande rechten blijven gelden.',
  h1='<em>Kennisassistent</em>: antwoord uit eigen documenten',
  intro='Een vraag stellen en antwoord krijgen uit de eigen documenten. Met de bron erbij.',
  kaart='Antwoord uit eigen documenten, met de bron erbij.',
  stations=[('rapport', 'Documenten', 'De eigen documenten als basis'), ('schrap', 'Opknippen', 'In kleine stukken'),
            ('zoek', 'Zoekindex', 'De betekenis van elk stuk vastgelegd'), ('gesprek', 'Vraag', 'Het systeem zoekt de relevante stukken'),
            ('ai', 'Antwoord', 'Uit die stukken, met de bron')],
  eerst=[('gesprek', 'Vraag'), ('zoek', 'Zoeken'), ('leeg', 'Niemand weet waar')],
  nu=[('gesprek', 'Vraag'), ('zoek', 'Relevante stukken'), ('rapport', 'Antwoord met bron')],
  tech=[('zoek', 'Zoekindex'), ('ai', 'Taalmodel'), ('schild', 'Bestaande rechten'), ('link', 'Servers in de EU')],
  faq=[
   ('Ziet iedereen alles?', 'Nee. De rechten op documenten blijven gelden.'),
   ('Worden de documenten gebruikt om AI te trainen?', 'Nee. De assistent werkt met diensten die servers in de EU hebben en gegevens niet gebruiken om te trainen.'),
   ('Waar komt het antwoord vandaan?', 'Uit de eigen documenten. Het taalmodel krijgt alleen de relevante stukken en noemt de bron.'),
  ],
 ),
 dict(
  slug='ai-spelregels', slug_en='ai-ground-rules', naam='AI-spelregels', soort='Oplossing',
  title='AI-spelregels: grip op AI op de werkvloer',
  desc='AI-spelregels voor het MKB: duidelijke afspraken, één goedgekeurde AI-werkplek en medewerkers die AI goed en veilig leren gebruiken.',
  h1='<em>AI-spelregels</em>: grip op AI op de werkvloer',
  intro='Medewerkers gebruiken AI al. Met spelregels, één goedgekeurde werkplek en training gebeurt dat veilig.',
  kaart='Afspraken, één goedgekeurde werkplek en training.',
  stations=[('rapport', 'Spelregels', 'Wat mag en wat niet, in een helder raamwerk'), ('schild', 'AI-werkplek', 'Eén goedgekeurde omgeving met zakelijke accounts'),
            ('link', 'Leverancier', 'Afspraken over waar gegevens blijven'), ('lamp', 'Training', 'AI goed en veilig leren gebruiken')],
  extra=[('De spelregels', licht)],
  eerst=[('ai', 'AI al in gebruik'), ('leeg', 'Geen afspraken')],
  nu=[('rapport', 'Spelregels'), ('schild', 'Eén werkplek'), ('lamp', 'Training')],
  tech=[('schild', 'Zakelijke accounts'), ('link', 'Inloggen met het bestaande account'), ('rapport', 'Afspraken met de leverancier')],
  faq=[
   ('Wordt AI verboden?', 'Nee. De spelregels maken duidelijk wat mag, wat alleen in de goedgekeurde omgeving mag en wat nooit mag.'),
   ('Waarom training?', 'De Europese AI-verordening vraagt organisaties te zorgen voor AI-geletterdheid. Medewerkers leren AI goed en veilig gebruiken.'),
   ('Moeten medewerkers nieuwe accounts aanmaken?', 'Nee. Inloggen gaat met het bestaande account.'),
  ],
 ),
 dict(
  slug='privacylaag', slug_en='privacy-layer', naam='Privacylaag voor AI', soort='Oplossing',
  title='Privacylaag voor AI: herkende persoonsgegevens vervangen',
  desc='Een privacylaag tussen medewerkers en de AI vervangt herkende persoonsgegevens voordat een vraag weggaat en zet namen in het antwoord weer terug.',
  h1='<em>Privacylaag</em> voor AI',
  intro='Een laag tussen medewerkers en de AI. Herkende persoonsgegevens worden vervangen voordat een vraag weggaat.',
  kaart='Herkende persoonsgegevens vervangen voordat een vraag weggaat.',
  icoon='slot',
  stations=[('gesprek', 'Vraag', 'Een medewerker typt een vraag'), ('zoek', 'Herkennen', 'De laag zoekt persoonsgegevens'),
            ('slot', 'Vervangen', 'Herkende gegevens worden een label'), ('ai', 'AI', 'Ontvangt de vraag met labels'),
            ('terug', 'Terugzetten', 'Namen komen terug in het antwoord')],
  eerst=[('gesprek', 'Vraag met naam'), ('ai', 'AI ontvangt de naam')],
  nu=[('gesprek', 'Vraag met naam'), ('slot', 'Naam vervangen'), ('ai', 'AI ontvangt een label')],
  na=lambda: priv('Wat de AI wel en niet ziet', ['Herkende persoonsgegevens worden vervangen door een label', 'Namen komen terug in het antwoord',
                                                 'Bij gevoelige dossiers kijkt een medewerker mee'], link=False, terug=True),
  faq=[
   ('Houdt de laag alles tegen?', 'Nee. De laag vervangt herkende persoonsgegevens. Bij gevoelige dossiers kijkt een medewerker mee.'),
   ('Wat gebeurt er met namen in het antwoord?', 'De laag zet de namen in het antwoord weer terug. De medewerker leest een gewoon antwoord.'),
   ('Welke gegevens staan in het voorbeeld?', 'Verzonnen gegevens. De naam in het voorbeeld bestaat niet.'),
  ],
 ),
]


def project_body(p):
    def row(items):
        ar = '<span class="ar"><svg viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span>'
        return '<div class="row">' + ar.join('<div class="it">%s%s</div>' % (ic(k, True), _(t)) for k, t in items) + '</div>'
    h = '<section class="sec alt tight"><div class="wrap"><span class="lab rv">%s</span>' % _('Zo werkt het') + flow(p['stations'], 10)
    for lab, maak in p.get('extra', []):
        h += '<span class="lab gap rv">%s</span>%s' % (_(lab), maak())
    if p.get('eerst'):
        h += ('<span class="lab gap rv">%s</span><div class="ba rv"><div class="old"><span class="lab" style="color:var(--muted)">%s</span>%s</div>'
              '<div class="new"><span class="lab">%s</span>%s</div></div>' % (_('Eerst en nu'), _('Eerst'), row(p['eerst']), _('Nu'), row(p['nu'])))
    if p.get('tech'):
        h += '<span class="lab gap rv">%s</span>' % _('Techniek') + chips(p['tech'])
    h += '</div></section>\n'
    if p.get('na'):
        h += p['na']()
    return h


# path = het Nederlandse adres, path_en = het Engelse. crumb = (naam, Nederlands pad of None voor de pagina zelf).
PAGES = [
 dict(
  path='ai-consultancy/', path_en='en/ai-consultancy/', crumb=[('AI-consultancy', None)],
  title='AI-consultancy voor het MKB', service='AI-consultancy',
  desc='AI-consultancy voor het MKB: eerst in kaart waar handwerk, dubbel werk en wachttijd zitten. Dan kiezen wat past: AI, een koppeling of een stap schrappen.',
  h1='<em>AI-consultancy</em> voor het MKB',
  intro='Waar levert AI tijd op en waar niet? Eerst het proces, dan het gereedschap.',
  faq=[
   ('Is AI altijd de oplossing?', 'Nee. Soms is AI het beste gereedschap. Soms volstaat een koppeling tussen twee systemen of kan een stap vervallen. Dat blijkt pas als het proces in kaart is.'),
   ('Hoe begint een opdracht?', 'Met een vrijblijvende kennismaking van 30 minuten. Daarna volgt een analyse van organisatie, processen en knelpunten.'),
   ('Wordt de oplossing ook gebouwd?', 'Ja. Welke techniek past, verschilt per organisatie. Na de bouw volgt de overdracht aan het team.'),
  ],
  body=lambda: (
   sec('Aanpak', 'Eerst het proces, dan het gereedschap', bpmn(), alt=True)
   + sec('Fundament', 'De drie fundaties', fund())
   + priv()
   + sec('Projecten', 'De werking in beeld', '<div class="tiles t3">' + ''.join(
         '<a class="tile rv" href="%s">%s<b>%s</b><span>%s</span><span class="go">%s %s</span></a>'
         % (href('projecten/%s/' % p['slug']), ic(p.get('icoon', p['stations'][0][0]), True), _(p['naam']), _(p['kaart']), _('Bekijk de werking'), ARROW)
         for p in PROJECTEN) + '</div>')
   + sec('Werkwijze', 'Van eerste gesprek tot overdracht', werkwijze(), alt=True)
  ),
 ),
 dict(
  path='interim-management/', path_en='en/interim-management/', crumb=[('Interim-management', None)],
  title='Interim-management voor het MKB', service='Interim-management',
  desc='Interim-management voor het MKB: tijdelijke leiding bij groei, transitie of een leiderschapsvacuüm. Koers bepalen, verantwoordelijkheid nemen en een sterkere organisatie overdragen.',
  h1='<em>Interim-management</em> voor het MKB',
  intro='Tijdelijke leiding wanneer de organisatie die nodig heeft. Koers bepalen, verantwoordelijkheid nemen en een sterkere organisatie overdragen.',
  faq=[
   ('Wat gebeurt er tijdens een opdracht?', 'Samen met de directie de koers bepalen, verantwoordelijkheid nemen voor de uitvoering en sturen op concrete doelen. Aan het eind wordt een sterkere organisatie overgedragen.'),
   ('Wanneer past interim-management?', 'Bij groei, een transitie of een leiderschapsvacuüm: momenten waarop de organisatie tijdelijk extra leiding nodig heeft.'),
   ('Wat gebeurt er als de opdracht afloopt?', 'De resultaten worden geborgd en overgedragen aan een vaste opvolger of het team. Na afronding volgt een gezamenlijke terugblik.'),
  ],
  body=lambda: (
   sec('Wanneer', 'Drie momenten', momenten(), alt=True)
   + sec('Sturing', 'Waar op gestuurd wordt', sturing())
   + sec('Werkwijze', 'Van eerste gesprek tot overdracht', werkwijze(), alt=True)
  ),
 ),
 dict(
  path='projecten/', path_en='en/projects/', crumb=[('Projecten', None)],
  title='Projecten', service=None,
  desc='Projecten en oplossingen van Verstappe Interim &amp; Consultancy, elk met een visuele uitleg van de werking.',
  h1='<em>Projecten</em>', intro='Elk project met de werking in beeld.', faq=[], pj=True,
  body=lambda: '<section class="sec alt tight"><div class="wrap">' + ''.join(
      '<article class="pblock rv"><h2>%s</h2><p>%s</p>%s<a class="go" href="%s">%s %s</a></article>'
      % (_(p['naam']), _(p['intro']), flow(p['stations'], 10), href('projecten/%s/' % p['slug']), _('Bekijk het hele project'), ARROW)
      for p in PROJECTEN) + '</div></section>\n',
 ),
] + [dict(path='projecten/%s/' % p['slug'], path_en='en/projects/%s/' % p['slug_en'], crumb=[('Projecten', 'projecten/'), (p['naam'], None)],
          title=p['title'], service=None, desc=p['desc'], h1=p['h1'], intro=p['intro'], faq=p['faq'], pj=True,
          body=(lambda p=p: project_body(p))) for p in PROJECTEN]

PAD_EN = {p['path']: p['path_en'] for p in PAGES}
SITE = 'https://verstappe.com'


def plain(t):
    return re.sub(r'<[^>]+>', '', t).replace('&amp;', '&').replace('&#39;', "'")


def build(p):
    b = BRON[TAAL]
    pad = p['path'] if TAAL == 'nl' else p['path_en']
    url, url_nl, url_en = SITE + '/' + pad, SITE + '/' + p['path'], SITE + '/' + p['path_en']
    title, desc = _(p['title']), _(p['desc'])
    h = b['head']
    h = re.sub(r'<title>.*?</title>', lambda m: '<title>%s | Verstappe Interim &amp; Consultancy</title>' % title, h, flags=re.S)
    h = re.sub(r'<meta name="description" content="[^"]*">', lambda m: '<meta name="description" content="%s">' % desc, h)
    h = re.sub(r'<meta property="og:title" content="[^"]*">', lambda m: '<meta property="og:title" content="%s">' % title, h)
    h = re.sub(r'<meta property="og:description" content="[^"]*">', lambda m: '<meta property="og:description" content="%s">' % desc, h)
    h = re.sub(r'<meta property="og:url" content="[^"]*">', '<meta property="og:url" content="%s">' % url, h)
    h = re.sub(r'<link rel="alternate" hreflang="[^"]*" href="[^"]*">\n', '', h)
    # elke pagina wijst naar zichzelf en naar dezelfde pagina in de andere taal
    assert len(re.findall(r'<link rel="canonical" href="[^"]*">', h)) == 1, 'canonical niet gevonden'
    h = re.sub(r'<link rel="canonical" href="[^"]*">',
               '<link rel="canonical" href="%s">\n<link rel="alternate" hreflang="nl" href="%s">\n<link rel="alternate" hreflang="en" href="%s">\n'
               '<link rel="alternate" hreflang="x-default" href="%s">' % (url, url_nl, url_en, url_nl), h)
    h = re.sub(r'<script type="application/ld\+json">.*?</script>\n?', '', h, flags=re.S)
    k = h.rindex('</style>')
    h = h[:k] + CSS + h[k:]

    home = href('')
    crumbs = [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + ('/' if TAAL == 'nl' else home)}]
    for i, (naam, cpad) in enumerate(p['crumb']):
        crumbs.append({'@type': 'ListItem', 'position': i + 2, 'name': plain(_(naam)), 'item': (SITE + href(cpad)) if cpad else url})
    graph = [{'@type': 'WebPage', '@id': url + '#pagina', 'url': url, 'name': plain(title), 'description': plain(desc), 'inLanguage': TAAL,
              'author': {'@id': SITE + '/#joep'}, 'publisher': {'@id': SITE + '/#bedrijf'}},
             {'@type': 'BreadcrumbList', 'itemListElement': crumbs}]
    if p['service']:
        graph.append({'@type': 'Service', 'name': _(p['service']), 'serviceType': _(p['service']), 'description': plain(desc),
                      'provider': {'@id': SITE + '/#bedrijf'}, 'areaServed': {'@type': 'Country', 'name': _('Nederland')}, 'url': url})
    h += '<script type="application/ld+json">' + json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False) + '</script>\n'

    deel = '/' + '/'.join(pad.split('/')[:1 if TAAL == 'nl' else 2]) + '/'
    assert b['top'].count('<a class="l" href="%s">' % deel) == 1, 'menu-item niet gevonden: ' + deel

    def fix(t):
        t = t.replace('../img/', '/img/')
        t = t.replace('href="privacy.html"', 'href="/en/privacy.html"')  # de Engelse homepage linkt relatief
        t = t.replace('href="#top" class="brand"', 'href="%s" class="brand"' % home)
        for a in ('expertise', 'werkwijze', 'over-mij', 'samenwerkingen'):
            t = t.replace('href="#%s"' % a, 'href="%s#%s"' % (home, a))
        # hoofdmenu: de huidige pagina markeren
        t = t.replace('<a class="l" href="%s" aria-current="page">' % home, '<a class="l" href="%s">' % home)
        t = t.replace('<a class="l" href="%s">' % deel, '<a class="l" href="%s" aria-current="%s">' % (deel, 'page' if len(p['crumb']) == 1 else 'true'))
        # taalknop: naar dezelfde pagina in de andere taal
        assert t.count('href="/nl/" hreflang="nl"') == t.count('href="/en/" hreflang="en"'), 'taalvlaggetjes niet gevonden'
        t = t.replace('href="/nl/" hreflang="nl"', 'href="/%s" hreflang="nl"' % p['path'])
        t = t.replace('href="/en/" hreflang="en"', 'href="/%s" hreflang="en"' % p['path_en'])
        return t
    crumb = ''
    if len(p['crumb']) > 1:
        crumb = ('<p class="crumb rv"><a href="%s">Home</a>' % home
                 + ''.join(' › ' + (('<a href="%s">%s</a>' % (href(cpad), _(naam))) if cpad else _(naam)) for naam, cpad in p['crumb']) + '</p>')
    hero = ('<section class="hero sub%s" id="top"><div class="grid"></div><div class="wrap">%s<h1 id="h1">%s</h1><p class="rv">%s</p>'
            '<div class="ctas rv"><a class="btn btn-primary mag" href="#agenda">%s %s</a></div></div></section>\n'
            % (' pj' if p.get('pj') else '', crumb, _(p['h1']), _(p['intro']), _('Plan een kennismaking'), ARROW))
    main = p['body']()
    if p['faq']:
        main += ('<section class="fqs"><div class="wrap"><details class="fq" id="%s"><summary>%s<i>%d</i>'
                 '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></summary>%s</details></div></section>\n'
                 % ('vragen' if TAAL == 'nl' else 'questions', _('Veelgestelde vragen'), len(p['faq']), faq(p['faq'])))
    out = h + '</head>' + fix(b['top']) + '<main>\n' + hero + main + '</main>\n' + fix(b['contact']) + b['menu_js'] + PAGE_JS + b['consent'] + b['touch_js']
    os.makedirs(root + pad, exist_ok=True)
    open(root + pad + 'index.html', 'w', encoding='utf-8', newline='\n').write(out)
    print('gemaakt:', pad)


for TAAL in ('nl', 'en'):
    for p in PAGES:
        build(p)

if ONTBREEKT:
    print('\nGEEN ENGELSE TEKST VOOR (zet ze in _tools/paginas_en.py):')
    for t in ONTBREEKT:
        print('  ' + t)
    sys.exit(1)
