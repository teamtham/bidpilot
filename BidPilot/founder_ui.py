"""Founder dashboard page: a direct build of the approved wireframe (v5).

The layout, wording and states follow docs/wireframe/founder-dashboard-wireframe.html.
All data comes from /api/state and every action goes through the existing
owner routes, so the outbound check and the approval gate are unchanged.
"""
import json

CSS = r"""
:root{--bg:#f2f4f3;--card:#ffffff;--ink:#17201d;--mute:#5d6a65;--line:#dde2df;--soft:#eef1ef;--teal:#0e6b5b;--teal-ink:#ffffff;--teal-soft:#dff0eb;--red:#b3261e;--red-soft:#fce9e7;--amber:#7a4e00;--amber-soft:#fff2cf;--green:#1b6b3d;--green-soft:#e0f3e7;--blue:#1f5a99;--blue-soft:#e1edf9;--j1:#7a97c4;--j2:#c9a45c;--j3:#be7f95;--shadow:0 1px 2px rgba(20,30,26,.06);--font:'Instrument Sans',system-ui,-apple-system,'Segoe UI',sans-serif;color-scheme:light}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font:14px/1.5 var(--font);padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));padding-block:0}
button,input,select,textarea{font:inherit;color:inherit}
button{cursor:pointer}
:focus-visible{outline:2px solid var(--teal);outline-offset:2px}
h1,h2,h3,h4,p{margin:0}
.top{display:flex;align-items:center;gap:16px;padding:12px 0;border-bottom:1px solid var(--line);flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:8px;font-weight:700;font-size:16px}
.logo small{font-weight:500;font-size:12px;color:var(--mute);margin-left:2px}
.logo i{width:22px;height:22px;background:url(data:image/svg+xml,%3Csvg%20xmlns=%27http://www.w3.org/2000/svg%27%20viewBox=%270%200%2024%2024%27%3E%3Cpath%20fill=%27%231e9e5a%27%20d=%27M22%202%202%209.5l8.2%203.3L13.5%2021z%27/%3E%3Cpath%20fill=%27none%27%20stroke=%27%23fff%27%20stroke-width=%271.4%27%20stroke-linecap=%27round%27%20d=%27M22%202%2010.2%2012.8%27/%3E%3C/svg%3E) center/contain no-repeat;display:block}
.tabs{display:flex;gap:4px}
.tab{border:0;background:transparent;padding:7px 12px;border-radius:6px;color:var(--mute);font-weight:500}
.tab[aria-current="page"]{background:var(--teal-soft);color:var(--teal);font-weight:600}
.tab:hover{color:var(--ink)}
.sp{flex:1}
.irsw{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:var(--card);border-radius:999px;padding:4px 10px 4px 6px;font-size:12px;font-weight:600;color:var(--mute);min-height:30px}
.irsw i{width:26px;height:16px;border-radius:999px;background:var(--line);position:relative;flex:none;transition:background .15s}
.irsw i:after{content:'';position:absolute;top:2px;left:2px;width:12px;height:12px;border-radius:50%;background:#fff;box-shadow:0 1px 2px rgba(0,0,0,.25);transition:left .15s}
.irsw[aria-checked="true"]{color:var(--teal);border-color:var(--teal)}
.irsw[aria-checked="true"] i{background:var(--teal)}
.irsw[aria-checked="true"] i:after{left:12px}
.pill{font-size:12px;border:1px solid var(--line);border-radius:999px;padding:3px 10px;color:var(--mute);background:var(--card)}
.btn{border:1px solid var(--line);background:var(--card);border-radius:6px;padding:8px 14px;font-weight:600;min-height:36px}
.btn:hover{border-color:var(--mute)}
.btn.pri{background:var(--teal);border-color:var(--teal);color:var(--teal-ink)}
.btn.pri:disabled{opacity:.5;cursor:not-allowed}
.btn.sm{padding:5px 10px;min-height:30px;font-size:13px}
.btn.danger{color:var(--red)}
.link{border:0;background:none;color:var(--teal);font-weight:600;padding:2px 0;text-decoration:underline;text-underline-offset:2px}
.railbtn{display:none}
.shell{display:grid;grid-template-columns:272px minmax(0,1fr);gap:24px;padding-block:20px 56px}
.shell.wide{grid-template-columns:minmax(0,1fr)}
.rail{display:flex;flex-direction:column;gap:8px;align-self:start;position:sticky;top:12px;max-height:calc(100vh - 24px);overflow:auto;padding-right:4px}
.rail h2{font-size:12px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.06em;margin:10px 0 2px;display:flex;justify-content:space-between}
.card-deal{display:flex;flex-direction:column;gap:3px;align-items:flex-start;text-align:left;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;box-shadow:var(--shadow);width:100%}
.card-deal b{font-weight:600}
.card-deal .sub{font-size:12px;color:var(--mute)}
.card-deal[aria-current="true"]{border-color:var(--teal);box-shadow:0 0 0 1px var(--teal)}
.chip{display:inline-block;font-size:12px;font-weight:600;border-radius:4px;padding:2px 8px;background:var(--soft);color:var(--mute);white-space:nowrap}
.chip.ok{background:var(--green-soft);color:var(--green)}.chip.warn{display:inline-block;border-radius:4px;padding:2px 8px;background:var(--amber-soft);color:var(--amber)}.chip.bad{background:var(--red-soft);color:var(--red)}.chip.info{background:var(--blue-soft);color:var(--blue)}.chip.est{background:#eee8fb;color:#5a3d9e}.chip.picked{background:#d6f0f2;color:#0a5f6d}
.week{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font-size:13px}
.meter{height:6px;border-radius:999px;background:var(--soft);margin:6px 0;overflow:hidden}
.meter i{display:block;height:100%;background:var(--teal)}
.main{display:flex;flex-direction:column;gap:16px;min-width:0}
.head{display:flex;justify-content:space-between;gap:12px;align-items:flex-start;flex-wrap:wrap}
.head h1{font-size:26px;line-height:1.2;font-weight:600}
.wants span{display:block;font-size:13px;color:var(--mute)}.wants b{display:block;font-size:22px;line-height:1.35}.wants q{display:block;margin-top:4px;font-size:13px;color:var(--mute)}
.wants b{font-style:italic}
.mail{margin-top:12px;border:1px solid var(--line);border-radius:8px;background:var(--card);padding:12px 14px;display:grid;gap:8px}
.mail-h{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap}.mail-h b{font-size:14px}.mail-h span{font-size:12px;color:var(--mute)}
.mail label{display:grid;gap:4px;font-size:12px;font-weight:600;color:var(--mute)}
.mail input{font:inherit;font-size:14px;font-weight:600;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px 10px;background:var(--card)}
.step .mail textarea{min-height:250px;font-size:14px;font-weight:400;color:var(--ink)}
.mail .mlink{font-size:13px;color:var(--mute)}.mail .mlink code{font-size:12px;background:var(--soft);padding:2px 6px;border-radius:4px}
.qw{display:inline-block;font-size:11px;font-weight:700;border-radius:4px;padding:2px 6px;background:#efe9fb;color:#5b3fa6;margin-left:6px}
.mailnote{margin-top:12px;font-size:13px;color:var(--mute);background:var(--soft);border-radius:8px;padding:10px 12px}
.mailsent{font-size:13px}.mailsent.bad{color:var(--red)}
.refwrap{margin-top:14px}.refwrap .col{margin:0}
.refs{display:grid;gap:14px;padding-top:4px}
.refclip{display:grid;grid-template-columns:minmax(0,300px) 1fr;gap:16px;align-items:start}
.refclip video{width:100%;aspect-ratio:16/9;background:#101614;border-radius:8px;display:block}
.refmeta{display:grid;gap:6px;min-width:0}
.refmeta .reflabel{font-size:12px;font-weight:600;letter-spacing:.02em;text-transform:uppercase;color:var(--mute)}
.refmeta .refname{font-size:14px;font-weight:600;color:var(--ink);overflow-wrap:anywhere}
.refmeta .refat{display:inline-block;justify-self:start;font-size:13px;font-weight:600;background:var(--teal-soft);color:var(--teal);border-radius:4px;padding:3px 8px}
.refmeta .link{justify-self:start}
.refmeta .refnote{font-size:15px;line-height:1.45;color:var(--ink);font-style:italic}
@media (max-width:760px){.refclip{grid-template-columns:1fr}}
.ba{display:flex;flex-wrap:wrap;gap:12px;margin-top:12px}.ba>i{align-self:center;font-style:normal;font-size:24px;color:var(--mute)}
.ba-box{flex:1 1 240px;min-width:0;border:1px solid var(--line);background:var(--bg);border-radius:8px;padding:12px 16px;display:flex;flex-direction:column;gap:6px}.ba-box>span{font-weight:600;font-size:12px}
.ba-box.now{border:1.5px solid var(--teal);background:#f3faf8}
.ba-row{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:26px}.ba-row strong{font-size:16px;font-weight:600;color:var(--mute)}.ba-box.now strong{color:var(--ink)}
.ba-row em{font-style:normal;font-size:12px;font-weight:700;background:var(--teal-soft);color:var(--teal);border-radius:4px;padding:1px 8px;white-space:nowrap}
.gapcard{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:24px;padding:18px 20px}
.gapcol{display:flex;flex-direction:column;gap:6px;min-width:0}.gapcol+.gapcol{border-left:1px solid var(--soft);padding-left:24px}
.gaphead{display:flex;align-items:center;gap:10px}.gaphead i{flex:none;width:36px;height:36px;border-radius:50%;background:var(--soft);display:flex;align-items:center;justify-content:center}.gaphead h3{margin:0;font-size:18px;font-weight:700}
.gapnum{display:flex;align-items:baseline;flex-wrap:wrap;gap:8px;font-weight:700}.gapnum b{font-size:40px;line-height:1.15;font-variant-numeric:tabular-nums}
.gapnum span{display:inline-flex;align-items:center;gap:6px}.gapnum i{width:14px;height:14px;border-radius:50%;background:currentColor;display:inline-flex;align-items:center;justify-content:center}.gapnum i:after{content:'✓';color:#fff;font-style:normal;font-size:9px}
.gapcol.ok .gapnum{color:var(--green)}.gapcol.bad .gapnum{color:var(--red)}.gapcol.bad .gapnum i:after{content:'!'}
.mini{display:grid;grid-template-columns:84px minmax(0,1fr) 72px;gap:8px;align-items:center;font-size:12px;color:var(--mute)}.mini u{display:block;height:8px;border-radius:4px;background:#b8c2be}.mini b{font-size:14px;color:var(--ink);text-align:right}
.gapcol.ok .mini u.main-bar{background:var(--green)}.gapcol.bad .mini u.main-bar{background:var(--red)}
.step{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:12px}
.step-h{display:flex;align-items:center;gap:10px;min-height:32px}.step-h i{flex:none;width:28px;height:28px;border-radius:50%;background:#e3e8e6;color:#3d4945;font-style:normal;font-weight:700;display:flex;align-items:center;justify-content:center}.step-h h3{margin:0;font-size:16px;font-weight:700;flex:1}
.ocards{display:flex;flex-wrap:wrap;gap:12px}.ocard{flex:1 1 220px;min-width:0;border:1.5px solid var(--line);border-radius:8px;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.ocard.on{border-color:var(--teal);background:#f3faf8}.ocard label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}.ocard input{width:18px;height:18px;margin:2px 0 0;flex:none;accent-color:var(--teal)}
.ocard .onm{display:block;font-weight:700}.ocard .opr{display:block;font-size:20px;font-weight:700;line-height:1.4}.ocard .opt-pt{display:flex;gap:6px;margin-top:4px;font-size:15px;font-weight:600;line-height:1.4}
.ocard .link{margin:auto 0 0 28px;align-self:flex-start;font-size:13px}.ocard .fit-no{margin-left:28px;font-size:13px}
.ocard.ro{gap:2px}.ocard.ro .opt-pt{margin-top:2px}.ocard.off{opacity:.55}.ocard .picked{font-style:normal;font-size:12px;font-weight:700;background:var(--teal);color:#fff;border-radius:4px;padding:1px 8px;margin-left:8px;vertical-align:1px}
.stcard{border-radius:8px;padding:14px 16px;display:grid;gap:6px;border:1px solid var(--line);background:var(--card)}.stcard>b{font-size:16px}.stcard.ok{background:var(--green-soft);border-color:#b7dcc4;color:var(--green)}.stcard.bad{background:var(--red-soft);border-color:#f1c4bf;color:var(--red)}.stcard.picked{background:#f3faf8;border-color:var(--teal);color:var(--teal)}.stcard.wait{background:var(--blue-soft);border-color:#c3d8ef;color:var(--blue)}.stcard.closed{background:var(--soft);color:var(--mute)}.stcard .slink{display:grid;gap:8px;margin-top:4px}
.plink{display:block;background:var(--card);color:var(--ink);padding:6px 8px;border:1px solid var(--line);border-radius:4px;font-size:12px;overflow-wrap:anywhere}.orrow{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-top:1px solid var(--soft);padding-top:12px}.gapcard.dim{opacity:.7}
.pencil{flex:none;width:32px;height:32px;padding:0;display:flex;align-items:center;justify-content:center;background:var(--card);border:1px solid var(--line);border-radius:6px;color:#3d4945}
.step .sim{display:flex;align-items:center;gap:12px}.step .sim b{flex:1}
.step textarea{min-height:88px}
.sendrow{display:flex;align-items:center;flex-wrap:wrap;gap:10px}.sendrow .acts2{margin-left:auto;display:flex;gap:10px}.sendrow .btn{min-height:44px}.passline{color:var(--green);font-weight:600;font-size:13px}
.meta{color:var(--mute);font-size:13px;margin-top:4px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;box-shadow:var(--shadow);min-width:0}
.panel>h3,.ph{font-size:13px;font-weight:600;color:var(--mute);margin-bottom:10px;display:flex;justify-content:space-between;gap:8px;align-items:center}
.figs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.fig span{display:block;font-size:12px;color:var(--mute)}
.fig b{font-size:20px;font-weight:600;font-variant-numeric:tabular-nums}
.fig small{font-size:11px;color:var(--mute);font-weight:500;margin-left:3px}
.dim .figs{opacity:.45}
.bar{height:8px;border-radius:999px;background:var(--soft);margin:12px 0 6px;position:relative;overflow:hidden}
.bar i{display:block;height:100%;background:var(--teal)}.bar.bad i{background:var(--red)}
.nb{position:relative;height:12px;border-radius:999px;background:var(--soft);margin:12px 0 6px;overflow:hidden;border:1px solid var(--line)}
.nb i{position:absolute;top:0;bottom:0;display:block}
.nbu{left:0;background:var(--teal)}
.nbo{background:repeating-linear-gradient(45deg,var(--red) 0 4px,transparent 4px 8px);opacity:.85}
.nbm{width:0;border-left:2px dashed var(--ink)}
.nbl{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--mute);margin-bottom:4px}
.nbl .over{color:var(--red)}
.wstrip{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:4px 0 8px}
.wchip{border:1px solid var(--line);border-radius:999px;padding:2px 10px;font-size:12px;background:var(--card)}
.wchip.tight{border-color:var(--red);color:var(--red)}
.note{font-size:12px;color:var(--mute)}
.warns{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:10px;margin-top:12px}
.warn{display:flex;gap:10px;background:var(--red-soft);color:var(--red);border-radius:8px;padding:10px 12px}
.warn b{display:block;font-weight:600}.warn span{font-size:13px}
.warn .bang{flex:none;width:20px;height:20px;border-radius:50%;background:var(--red);color:var(--card);font-weight:700;font-size:12px;display:grid;place-items:center}
.stale{background:var(--amber-soft);color:var(--amber);border-radius:10px;padding:14px 16px;display:grid;gap:8px}
.stale h3{font-size:15px;font-weight:600}
.stale ul{margin:0;padding-left:18px;display:grid;gap:4px}
.stale .acts{display:flex;gap:8px;flex-wrap:wrap;margin-top:4px}
.stale .btn{background:var(--card);color:var(--ink)}
.stale .btn.pri{background:var(--teal);color:var(--teal-ink)}
.okline{display:flex;gap:8px;align-items:center;font-size:13px;color:var(--green);background:var(--green-soft);border-radius:8px;padding:8px 12px}
.said{background:var(--soft);border-radius:10px;padding:12px 16px}
.chg table{width:100%;border-collapse:collapse;font-size:13px;margin-bottom:14px}
.chg th,.chg td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
.chg thead th{font-size:12px;color:var(--mute);font-weight:500}
.chg td.was{color:var(--mute);text-decoration:line-through}.chg td.now{font-weight:600}
.chg .figs{grid-template-columns:repeat(3,minmax(0,1fr))}
.chg .fig.delta b{color:var(--teal)}
.rec{margin-top:12px;border-radius:8px;padding:10px 12px;background:var(--teal-soft);color:var(--ink);display:grid;gap:2px}
.rec.counter{background:var(--amber-soft)}.rec.decline{background:var(--red-soft)}
.rec b{font-size:14px}.rec span{font-size:13px}
.said q{display:block;font-size:15px;quotes:none}
.cols{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px;align-items:start}
.opt{border:1px solid var(--line);border-radius:8px;padding:10px 12px;display:grid;gap:4px;margin-bottom:8px}
.opt.nofit{background:var(--soft)}
.opt .r1{display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.opt label{display:flex;gap:8px;align-items:flex-start;font-weight:600}
.opt input{margin-top:3px;accent-color:var(--teal);width:16px;height:16px}
.opt .d{color:var(--mute);font-size:13px;margin-left:24px}
.opt .pr{font-weight:600;font-variant-numeric:tabular-nums}
.opt .r3{margin-left:24px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;font-size:12px}
.fit-ok{color:var(--green)}.fit-no{color:var(--red)}
.sim{display:flex;gap:12px;align-items:center;border:1px solid var(--line);border-radius:8px;padding:10px}
.thumb{flex:none;width:72px;height:48px;border-radius:6px;background:linear-gradient(135deg,var(--j1),var(--j3));display:grid;place-items:center;color:#fff;font-size:12px}
.draft{white-space:pre-wrap;background:var(--soft);border-radius:8px;padding:12px;font-size:14px}
textarea{width:100%;min-height:150px;border:1px solid var(--line);border-radius:8px;padding:10px;background:var(--card);resize:vertical}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:10px}
.chk{display:flex;gap:10px;border-radius:8px;padding:9px 12px;margin-bottom:8px;background:var(--soft)}
.chk .ic{flex:none;font-weight:700}
.chk b{display:block;font-weight:600}.chk span{font-size:13px}
.chk.pass{background:var(--green-soft);color:var(--green)}.chk.block{background:var(--red-soft);color:var(--red)}
.lock{font-size:13px;color:var(--mute);margin-top:8px}
.confirm{border:1px solid var(--teal);border-radius:8px;padding:12px;margin-top:10px;background:var(--teal-soft)}
.sent{border:1px solid var(--green);background:var(--green-soft);color:var(--green);border-radius:10px;padding:14px 16px;display:grid;gap:6px}
.sent code{background:var(--card);color:var(--ink);padding:2px 6px;border-radius:4px;font-size:12px}
.col{border:1px solid var(--line);border-radius:10px;background:var(--card)}
.col>button{width:100%;text-align:left;border:0;background:none;padding:12px 16px;font-weight:600;display:flex;justify-content:space-between}
.col .body{padding:0 16px 14px;display:grid;gap:6px;font-size:13px}
table{border-collapse:collapse;width:100%;font-size:13px;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line)}
th{font-weight:600;color:var(--mute);font-size:12px}
td.n,th.n{text-align:right}
.miss{color:var(--red);font-weight:600}
.brief11{width:100%;border-collapse:collapse}
.brief11 th{text-align:left;width:34%;padding:6px 10px 6px 0;font-weight:600;color:var(--mute);vertical-align:top}
.brief11 td{padding:6px 10px 6px 0;vertical-align:top;overflow-wrap:anywhere}
.brief11 tr+tr th,.brief11 tr+tr td{border-top:1px solid var(--line)}
.brief11 .src{text-align:right;white-space:nowrap;width:1%}
.brief11 .chip.bad{background:var(--red-soft);color:var(--red)}
.brief11 .was{color:var(--mute)}
h4.more{font-size:12px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.06em;margin:14px 0 4px}
.tl{list-style:none;margin:0;padding:0;display:grid;gap:8px}
.tl li{display:grid;grid-template-columns:120px 1fr;gap:10px}.tl time{color:var(--mute);font-size:12px}
.field{display:grid;gap:4px;font-size:13px;font-weight:600}
.apgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:10px 0}
@media (max-width:900px){.apgrid{grid-template-columns:minmax(0,1fr)}}
.field input,.field select{border:1px solid var(--line);border-radius:6px;padding:8px 10px;background:var(--card);min-width:0}
.fgrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}
/* calendar */
.cal{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:16px;align-items:start}
.chart{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px;align-items:end}
.wk{display:grid;gap:4px;justify-items:stretch}
.stack{height:170px;display:flex;flex-direction:column-reverse;border-bottom:2px solid var(--line);border-radius:4px 4px 0 0;position:relative;background:repeating-linear-gradient(0deg,transparent 0 33px,var(--line) 33px 34px)}
.stack>div{flex:none}
.stack .sp2{flex:1}
.seg1{background:var(--j1)}.seg2{background:var(--j2)}.seg3{background:var(--j3)}
.segb{background:repeating-linear-gradient(45deg,var(--soft) 0 5px,var(--line) 5px 10px);border:1px dashed var(--mute)}
.danger-link{color:var(--red);font-size:12px}
.needtag{font-size:14px;font-weight:700;border-radius:4px;padding:6px 12px;background:var(--red-soft);color:var(--red);white-space:nowrap}
.segpend{background:#f3faf8;border:1.5px dashed var(--teal);color:var(--teal)}.legend .segpend{border-width:1px}
.segp{background:var(--teal);opacity:.92;background-image:repeating-linear-gradient(45deg,rgba(255,255,255,.25) 0 4px,transparent 4px 8px)}
.wk.hi .stack{box-shadow:0 0 0 3px var(--amber-soft),0 0 0 4px var(--amber)}
.wk .lb{font-size:12px;font-weight:600;text-align:center}.wk .fr{font-size:11px;color:var(--mute);text-align:center}
.wk .due{font-size:11px;text-align:center;color:var(--red);font-weight:600;min-height:16px}
.over{color:var(--red)!important;font-weight:600}
.legend{display:flex;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--mute);margin-top:10px}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:5px;vertical-align:-2px}
.hbars{display:grid;gap:4px}
.hrow{display:grid;grid-template-columns:96px minmax(0,1fr) 130px;gap:12px;align-items:center;padding:4px 0}
.hrow.hi .hbar{box-shadow:0 0 0 3px var(--amber-soft),0 0 0 4px var(--amber)}
.hl b{display:block;font-weight:600}.hl span{font-size:12px;color:var(--mute)}
.hbar{height:34px;position:relative;border:1px solid var(--line);border-radius:6px;overflow:hidden;background:var(--card)}
.hbar.isover{border-color:var(--red)}
.hbar>div{position:absolute;top:0;bottom:0;display:flex;align-items:center;padding:0 8px;font-size:12px;font-weight:600;white-space:nowrap;overflow:hidden;color:var(--ink)}
.hbar>.capl{padding:0;width:0;border-left:2px dashed var(--ink);z-index:3}
.hbar>.ov{padding:0;z-index:2;background:repeating-linear-gradient(45deg,var(--red) 0 4px,transparent 4px 8px);opacity:.75;border-left:0}
.hbar .segp{color:var(--teal-ink)}
.hbar .segb{color:var(--mute);font-weight:500;border:0;border-left:1px dashed var(--mute)}
.hr{font-size:13px;display:grid;gap:2px}
.hr .due{color:var(--red);font-weight:600;font-size:12px}
.hr .over{color:var(--red);font-weight:600}
@media (max-width:900px){.hrow{grid-template-columns:78px minmax(0,1fr)}.hr{grid-column:2}}
td.hi{background:var(--amber-soft);color:var(--amber);font-weight:600}
.tw{overflow-x:auto}
.side{display:grid;gap:16px}
.tools{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:12px}
.tool{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;display:grid;gap:6px}
.tgroup{display:grid;gap:10px}
.tgroup>h2{font-size:12px;font-weight:600;color:var(--mute);text-transform:uppercase;letter-spacing:.06em}
.tgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
@media (max-width:900px){.tgrid{grid-template-columns:minmax(0,1fr)}}
.tool{text-align:left;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;display:grid;grid-template-columns:44px minmax(0,1fr);gap:4px 14px;box-shadow:var(--shadow);align-content:start}
.tool:hover{border-color:var(--teal)}
.tool .ico{grid-row:span 3;width:44px;height:44px;border-radius:10px;background:var(--teal-soft);color:var(--teal);display:grid;place-items:center}
.tool .ico svg{width:22px;height:22px;stroke:currentColor;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.tool b{font-size:15px;font-weight:600}
.tool .ds{font-size:13px;color:var(--mute)}
.tool .ft{display:flex;gap:8px;align-items:center;justify-content:space-between;margin-top:6px}
.tool .go{color:var(--teal);font-weight:600;font-size:13px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px}
.pcard{background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden;box-shadow:var(--shadow)}
.pcard .pt{aspect-ratio:16/9;display:grid;place-items:center;color:#fff;font-size:13px;background:linear-gradient(135deg,var(--j1),var(--j3))}
.pcard .pt.b2{background:linear-gradient(135deg,var(--j2),var(--j1))}.pcard .pt.b3{background:linear-gradient(135deg,var(--j3),var(--j2))}
.pcard .pb{padding:12px;display:grid;gap:6px}
.fchips{display:flex;gap:8px;flex-wrap:wrap}
.fchip{border:1px solid var(--line);background:var(--card);border-radius:999px;padding:5px 12px;font-weight:500;font-size:13px}
.fchip[aria-pressed="true"]{background:var(--teal);border-color:var(--teal);color:var(--teal-ink)}
.crumb{font-size:13px}
.sheet{position:fixed;top:0;right:0;bottom:0;width:min(520px,100%);background:var(--card);border-left:1px solid var(--line);box-shadow:-8px 0 24px rgba(0,0,0,.18);z-index:30;overflow:auto;padding:20px max(16px,env(safe-area-inset-right,0px)) 32px 20px;display:grid;gap:14px;align-content:start}
.qty{width:72px;border:1px solid var(--line);border-radius:6px;padding:6px 8px;background:var(--card)}
.sheet .opt{margin:0}
.toast{position:fixed;left:50%;transform:translateX(-50%);bottom:max(16px,env(safe-area-inset-bottom,0px));background:var(--ink);color:var(--bg);padding:10px 16px;border-radius:8px;z-index:40;max-width:calc(100% - 32px);font-size:13px}
.notes li{margin-bottom:6px}
.notes h3{margin:12px 0 6px;font-size:13px;color:var(--mute)}
@media (max-width:900px){
 .shell{grid-template-columns:minmax(0,1fr)}
 .rail{display:none;position:static;max-height:none}
 .rail.open{display:flex}
 .railbtn{display:inline-block}
 .cols,.cal,.gapcard{grid-template-columns:minmax(0,1fr)}
 .gapcol+.gapcol{border-left:0;padding-left:0;border-top:1px solid var(--soft);padding-top:18px}
 .figs{grid-template-columns:repeat(2,minmax(0,1fr))}
 .chart{gap:4px}
 .tl li{grid-template-columns:1fr}
}
@media (min-width:901px){
 body.split{height:100vh;overflow:hidden;display:flex;flex-direction:column;margin-block:0}
 body.split>*{flex:none}
 body.split #app{flex:1;min-height:0;display:flex;flex-direction:column}
 .shell.split{flex:1;min-height:0;padding-block:16px 0;align-items:stretch}
 .shell.split .rail{position:static;max-height:none;height:100%;align-self:stretch;padding-bottom:24px;scrollbar-gutter:stable}
 .shell.split>.main{height:100%;overflow:auto;padding:0 8px 40px 0;scrollbar-gutter:stable}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}

/* live-page additions */
.tool{color:inherit;font:inherit;cursor:pointer}
.pcard .pt{cursor:pointer}.pcard .pt:disabled{cursor:default;opacity:.85}
button:disabled{cursor:not-allowed}
"""

JS = r"""
(function(){
var OWNER=new URLSearchParams(location.search).get('owner')||'';
var MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
var DAY=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
function D(s){return new Date(s+'T00:00:00Z')}
function iso(d){return d.toISOString().slice(0,10)}
function addDays(s,n){var d=D(s);d.setUTCDate(d.getUTCDate()+n);return iso(d)}
function lab(s){var d=D(s);return d.getUTCDate()+' '+MON[d.getUTCMonth()]}
function n1(x){return (Math.round(x*10)/10).toFixed(1)}
function n2(x){return Number(x).toFixed(2)}
function commas(n,dec){var p=Number(n).toFixed(dec).split('.');return p[0].replace(/\B(?=(\d{3})+(?!\d))/g,',')+(p[1]?'.'+p[1]:'')}
function money(x,dec){return 'S$'+commas(x,dec?2:0)}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&'+'amp;','<':'&'+'lt;','>':'&'+'gt;','"':'&'+'quot;',"'":'&'+'#39;'}[c]})}
var NW=['zero','one','two','three','four','five','six','seven','eight','nine','ten'];
function when(ts){if(!ts)return '';var d=new Date(ts*1000+8*3600e3);var h=d.getUTCHours(),m=d.getUTCMinutes();return DAY[d.getUTCDay()]+' '+d.getUTCDate()+' '+MON[d.getUTCMonth()]+', '+(h<10?'0':'')+h+':'+(m<10?'0':'')+m}
function monday(weekEnding){return addDays(weekEnding,-4)}
var SRC={hashmeta:'Hashmeta form',site:'Hashmeta chat',manual:'Added by you'};
var FMT={product_promo:'promo video',social_reel:'social reel',testimonial:'testimonial',event_recap:'event recap',explainer:'explainer',brand_film:'brand film'};
var FMTCHIP={product_promo:'Product promo',social_reel:'Social reel',testimonial:'Testimonial',event_recap:'Event recap',explainer:'Explainer',brand_film:'Brand film'};
var FIELD={'offer.budget_sgd':'Budget','budget_sgd':'Budget','offer.deadline':'Deadline','deadline':'Deadline','offer.deliverables':'Videos','offer.caption_versions':'Captioned versions','offer.interviewees':'Interviewees','offer.direct_costs_sgd':'Direct costs','offer.client':'Client name','offer.format':'Format'};
var IC={"grid":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><rect x=\"3\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\"/><rect x=\"14\" y=\"3\" width=\"7\" height=\"7\" rx=\"1.5\"/><rect x=\"3\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\"/><rect x=\"14\" y=\"14\" width=\"7\" height=\"7\" rx=\"1.5\"/></svg>","tag":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M3 12V4h8l10 10-8 8z\"/><circle cx=\"7.5\" cy=\"8.5\" r=\"1.2\"/></svg>","doc":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M6 3h8l4 4v14H6z\"/><path d=\"M14 3v4h4M9 12h6M9 16h6\"/></svg>","chat":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M4 5h16v11H9l-5 4z\"/></svg>","tool":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M14 6a4 4 0 0 0 5 5l-9 9a2.1 2.1 0 0 1-3-3l9-9z\"/></svg>","list":"<svg viewBox=\"0 0 24 24\" aria-hidden=\"true\"><path d=\"M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01\"/></svg>"};

var ST=null,SNAP='';
var S={tab:'deals',sub:null,deal:null,rail:false,notes:false,prev:null,hi:null,confirm:null,toast:'',open:{brief:true},win:0,pf:'all',sim:{},tick:{},drafts:{},check:{},qty:{},busy:false,more:{},mail:{}};

/* ---------- server ---------- */
async function api(path,data){
 try{var r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Owner-Token':OWNER},body:JSON.stringify(data||{})});
  var x=await r.json();x._status=r.status;return x}
 catch(e){return {ok:false,message:'The dashboard could not reach BidPilot. Check that it is running, then try again.'}}}
async function refresh(){await refreshState(false)}
function irSwitch(){var x=(ST&&ST.instant_replies)||{enabled:false,saved:{}},n=x.saved||{},on=!!x.enabled;
 var tip='Saved from real runs: quote chat '+(n.chat||0)+', QwenWork brief '+(n.brief||0)+', QwenWork proposal '+(n.compose||0)+', change chat '+(n.change||0)+'. When on, the same words get their saved answer straight away; anything new uses the live services.';
 return '<button class="irsw" role="switch" aria-checked="'+on+'" data-act="instant" title="'+esc(tip)+'"><i></i>Demo mode</button>'}
var pollTimer=null,liveUpdates=true;
async function refreshState(auto){
 if(auto&&(document.hidden||S.busy))return;
 var r;try{r=await fetch('/api/state',{headers:{'X-Owner-Token':OWNER}})}catch(e){return}
 if(r.status!==200){document.getElementById('app').innerHTML='<div class="shell wide"><div class="main"><section class="panel"><h3>Could not load your deals</h3><p>Open the dashboard from your owner link on this Mac.</p></section></div></div>';return}
 var st=await r.json(),snap=JSON.stringify(st);
 if(auto&&snap===SNAP)return;
 if(auto&&busyEditing())return;
 ST=st;SNAP=snap;build();render()}
function busyEditing(){if([].some.call(document.querySelectorAll('video'),function(v){return !v.paused}))return true;var a=document.activeElement;if(a&&a.matches&&a.matches('textarea,input,select'))return true;return !!(S.confirm||S.prev||S.notes)}
function schedulePolling(){clearInterval(pollTimer);if(liveUpdates&&!document.hidden)pollTimer=setInterval(function(){refreshState(true)},4000)}
document.addEventListener('visibilitychange',function(){schedulePolling();if(!document.hidden)refreshState(true)});

/* ---------- view models ---------- */
var DEALS={},ORDER=[],WEEKS=[],JOBS=[];
function latest(d){return d.versions.length?d.versions[d.versions.length-1]:null}
function liveFree(w){return Math.max(0,w.remaining_hours)}
function weeksUpTo(by){return WEEKS.filter(function(w){return monday(w.week)<=by})}
function build(){
 DEALS={};ORDER=[];
 WEEKS=(ST.capacity&&ST.capacity.weeks)||[];
 var byClient={},c=0;JOBS=[];
 ((ST.capacity&&ST.capacity.jobs)||[]).forEach(function(j){var k=j.deal_id;if(!byClient[k]){byClient[k]={id:k,client:j.client,c:(c++%3)+1,h:{},deal:k};JOBS.push(byClient[k])}byClient[k].h[j.week]=(byClient[k].h[j.week]||0)+j.hours});
 ST.deals.forEach(function(raw){if(raw.is_test||raw.phase==='needs_info'||(removed(raw)&&!(raw.finished&&(ST.hashmeta||ST.thankyou))))return;var d=model(raw);DEALS[d.id]=d;ORDER.push(d.id)});
 if(!S.deal||!DEALS[S.deal]){var first=ORDER.map(function(k){return DEALS[k]}).filter(function(d){return ['review','counter','estimate','nofit'].indexOf(d.phase)>-1})[0]||DEALS[ORDER[0]];S.deal=first?first.id:null}}
function unquote(t){t=String(t||'').trim();var m;while((m=/^(["'\u201c\u2018])([\s\S]*)(["'\u201d\u2019])\.?$/.exec(t))&&({'"':'"',"'":"'",'\u201c':'\u201d','\u2018':'\u2019'})[m[1]]===m[3]&&m[2].indexOf(m[1])<0&&m[2].indexOf(m[3])<0)t=m[2].trim();return t||null}
function removed(raw){return raw.phase==='closed'&&(raw.steps||[]).some(function(s){return s.step_key==='release_booking'})}
function model(raw){
 var v=latest(raw),off=(raw.offers.length?raw.offers[raw.offers.length-1].offer:null)||{},d={raw:raw,v:v,id:raw.deal_id,client:raw.client};
 var kind=FMT[off.format]||(off.format?String(off.format).replace(/_/g,' '):'video');
 var what=off.deliverables?(off.deliverables+' '+kind+(off.deliverables===1?'':'s')):'';
 d.title=raw.client+(v&&v.version_no>1?', version '+v.version_no:(what?', '+what:''));
 d.src=SRC[raw.source]||raw.source;d.rcv=when(raw.created_at);
 d.ask=off.deliverables?{videos:off.deliverables,by:off.deadline,price:off.budget_sgd,text:(NW[off.deliverables]||off.deliverables)+' video'+(off.deliverables===1?'':'s')+' by '+(off.deadline?lab(off.deadline):'the deadline')}:null;
 var p=raw.phase;
 if(p==='counter_ready')d.phase='counter';
 else if(p==='ready_for_review')d.phase='review';
 else if(p==='draft_blocked'||p==='needs_fresh_estimate')d.phase=(v&&v.verdict==='counter')?'counter':'review';
 else if(p==='no_fit')d.phase='nofit';
 else if(p==='needs_estimate'||p==='new')d.phase='estimate';
 else if(p==='sent'||p==='client_picked'||p==='change_requested')d.phase='sent';
 else if(p==='booked')d.phase='booked';
 else if(p==='closed')d.phase='removed';
 else d.phase='rejected';
 d.stale=false;   // the server re-runs any estimate the calendar moves under, so none is ever out of date
 var e=v&&v.estimate;
 if(e&&d.ask){var all=(v.capacity_changes&&v.capacity_changes.length)?v.capacity_changes.map(function(x){return {week:x.week,free:Math.max(0,x.before)}}):weeksUpTo(d.ask.by).map(function(w){return {week:w.week,free:liveFree(w)}});
  d.est={need:e.planning_hours,free:e.capacity_hours,fit:['accept','accept_with_approval'].indexOf(v.verdict)>-1,list:e.list_sgd,lowest:e.floor_sgd,rate:e.planning_hours?e.list_sgd/e.planning_hours:0,past:(v.comparables&&v.comparables.used||[]).length,buffer:e.buffer_pct==null?15:e.buffer_pct,all:all}}
 var inbound=raw.messages.filter(function(m){return m.direction==='inbound'});
 d.said=inbound.length?unquote(inbound[inbound.length-1].body):null;
 var meta={};(v&&v.option_meta||[]).forEach(function(m){meta[m.option_id]=m});
 d.opts=(v&&v.options||[]).map(function(o){var m=meta[o.option_id]||{},met=(v.option_metrics||{})[o.option_id]||((v.options.length===1&&v.estimate)?v.estimate:null),desc;
  if((o.phases||[]).length>1)desc=o.phases.map(function(ph,i){return ph.deliverables+(i?' more':' video'+(ph.deliverables===1?'':'s'))+' by '+lab(ph.deadline)}).join(', ');
  else desc=o.deliverables+' video'+(o.deliverables===1?'':'s')+' by '+lab(o.deadline);
  var need=met?met.planning_hours:null,cap=met?met.capacity_hours:null,ok=need==null||need<=cap+1e-9;
  return {id:m.option_row_id||o.option_id,key:o.option_id,name:m.label||o.option_id,desc:desc,price:o.price_sgd,ok:ok,left:need==null?null:cap-need,short:need==null?0:need-cap,by:(o.phases&&o.phases.length?o.phases[o.phases.length-1].deadline:o.deadline),terms:o}});
 if(raw.needs_information){d.missing=(raw.needs_information.missing_fields||[]).map(function(f){return FIELD[f]||String(f).replace(/^offer\./,'').replace(/_/g,' ')}).filter(function(x,i,a){return a.indexOf(x)===i});d.question=raw.needs_information.question||''}
 var pt=v&&v.accepted_option&&v.accepted_option.terms;
 if(pt&&(d.phase==='sent'||d.phase==='booked')){
  // Once the client picks, the deal follows their pick: what they get, by when, for how much.
  var pk=d.opts.filter(function(o){return o.key===pt.option_id})[0],pm=(v.option_metrics||{})[pt.option_id]||(v.options.length===1?v.estimate:null);
  if(pk){d.pick=pk;d.first=d.ask;
   d.ask={videos:pt.deliverables,by:pk.by,price:pk.price,text:pk.desc};
   if(pm)d.est={need:pm.planning_hours,free:pm.capacity_hours,fit:true,list:pm.list_sgd,lowest:pm.floor_sgd,rate:pm.planning_hours?pk.price/pm.planning_hours:0,past:d.est?d.est.past:0,buffer:d.est?d.est.buffer:15,all:d.est?d.est.all:[]}}}
 d.brief=briefRows(raw,off,d);
 return d}
function briefRows(raw,off,d){
 var ch={};var v=latest(raw);((v&&v.comparison&&v.comparison.changed_fields)||[]).forEach(function(f){ch[f.field]=f.old});
 function was(k,fmt){return ch[k]!=null?' (was '+fmt(ch[k])+')':''}
 var miss=function(name){return (d.missing||[]).indexOf(name)>-1};
 var rows=[['Videos',off.deliverables!=null?off.deliverables+was('deliverables',String):null],['Captioned versions',off.caption_versions!=null?off.caption_versions+was('caption_versions',String):null],['Deadline',(off.deadline&&!miss('Deadline'))?lab(off.deadline)+was('deadline',lab):null],['Budget',(off.budget_sgd!=null&&!miss('Budget'))?'About '+money(off.budget_sgd)+was('budget_sgd',function(x){return money(x)}):null]];
 return rows}

/* ---------- calendar maths (live) ---------- */
function weekIdx(){var today=new Date(Date.now()+8*3600e3).toISOString().slice(0,10);for(var i=0;i<WEEKS.length;i++)if(WEEKS[i].week>=today)return i;return 0}
function blocksFor(w){return ((ST.capacity&&ST.capacity.blocks)||[]).filter(function(b){return b.week===w})}
function hoursSetting(){return (ST.capacity&&ST.capacity.working_hours)||(WEEKS[0]&&WEEKS[0].working_hours)||40}
function freeBefore(by){var t=0;weeksUpTo(by).forEach(function(w){t+=liveFree(w)});return t}

/* ---------- status ---------- */
function stat(d){switch(d.phase){
 case 'counter':return d.stale?['Needs fresh estimate','warn']:['Needs a counter','bad'];
 case 'review':return d.stale?['Needs fresh estimate','warn']:(d.v&&d.v.outbound_status==='blocked'?['Draft blocked','bad']:['Ready for review','info']);
 case 'estimate':return ['Needs your estimate','est'];case 'nofit':return ['Doesn’t fit','bad'];
 case 'sent':return d.v&&d.v.accepted_at?['Client picked an option','picked']:['Waiting on client',''];
 case 'booked':return ['Booked','ok'];case 'removed':return ['Removed from calendar',''];case 'rejected':return ['Rejected',''];default:return ['Rejected','']}}
function headChip(d){
 if(d.phase==='counter'||d.phase==='review'){if(d.stale)return ['Needs a fresh estimate','warn'];return d.est&&d.est.fit?['Fits as asked','ok']:['Doesn’t fit as asked','bad']}
 return stat(d)}
function railCard(d){var t=stat(d);return '<button class="card-deal" data-act="open" data-id="'+d.id+'"'+(S.deal===d.id?' aria-current="true"':'')+'><b>'+esc(d.client)+'</b><span class="sub">'+esc(d.rcv)+' · '+esc(d.src)+'</span><span class="chip '+t[1]+'">'+t[0]+'</span></button>'}
function rail(){
 var all=ORDER.map(function(k){return DEALS[k]});
 var real=all;
 var need=real.filter(function(d){return ['review','counter','estimate','nofit'].indexOf(d.phase)>-1});
 var prog=real.filter(function(d){return ['sent','booked'].indexOf(d.phase)>-1});
 var closed=real.filter(function(d){return d.phase==='rejected'||d.phase==='removed'});
 var w=WEEKS[weekIdx()],f=w?liveFree(w):0,c=w?w.budget_hours:0,pct=c?Math.min(100,Math.max(0,(c-f)/c*100)):0;
 return '<nav class="rail'+(S.rail?' open':'')+'" aria-label="Deals">'
 +'<h2>This week</h2><div class="week">'+(w?'Week of '+lab(monday(w.week))+': <b>'+n1(f)+' h free</b> of '+n1(c)+' h':'No calendar weeks yet')+'<div class="meter"><i style="width:'+pct+'%"></i></div><button class="link" data-act="tab" data-tab="calendar">Open the calendar</button></div>'
 +'<h2>Needs you <span>'+need.length+'</span></h2>'+need.map(railCard).join('')
 +'<h2>In progress <span>'+prog.length+'</span></h2>'+prog.map(railCard).join('')
 +'<h2>Closed <span>'+closed.length+'</span></h2>'+closed.map(railCard).join('')+'</nav>'}

/* ---------- estimate ---------- */
function figs(d){var e=d.est;return '<div class="figs"><div class="fig"><span>Hours needed</span><b>'+n2(e.need)+' h</b></div><div class="fig"><span>Free hours before '+lab(d.ask.by)+'</span><b>'+n2(e.free)+' h</b></div><div class="fig"><span>List price</span><b>'+money(e.list,1)+'</b></div><div class="fig"><span>Lowest you’d accept</span><b>'+money(e.lowest,1)+'</b></div></div>'}
function need2bar(e){
 var sc=Math.max(e.need,e.free,0.0001),used=Math.min(e.need,e.free),short=e.need-e.free;
 var lbl=short>0.05?'<b class="over">'+n1(short)+' h short</b>':'<b style="color:var(--green)">'+n1(-short)+' h to spare</b>';
 return '<div class="nb" role="img" aria-label="'+n1(e.need)+' hours needed, '+n1(e.free)+' hours free"><i class="nbu" style="width:'+(used/sc*100)+'%"></i>'+(short>0.05?'<i class="nbo" style="left:'+(e.free/sc*100)+'%;width:'+(short/sc*100)+'%"></i>':'')+'<i class="nbm" style="left:'+(e.free/sc*100)+'%"></i></div><div class="nbl"><span>'+n1(e.free)+' h free</span><span>'+n1(e.need)+' h needed</span>'+lbl+'</div>'}
function weekStrip(d){
 var rows=d.est.all.filter(function(x){return monday(x.week)<=d.ask.by}),min=-1,mv=1e9;
 rows.forEach(function(x,i){if(x.free<mv){mv=x.free;min=i}});
 return '<div class="wstrip"><span class="note">Free hours by week before '+lab(d.ask.by)+':</span>'+rows.map(function(x,i){return '<span class="wchip'+(i===min&&!d.est.fit?' tight':'')+'">'+lab(monday(x.week))+': <b>'+n1(x.free)+' h</b></span>'}).join('')+'</div>'}
function estimatePanel(d){
 var e=d.est,st=d.stale,fit=e.fit;
 var title=st?'Engine estimate':(fit?'Engine estimate':(d.phase==='nofit'?'Why nothing fits':'Why this needs a counter offer'));
 var h='<section class="panel'+(st?' dim':'')+'"><h3><span>'+title+'</span>'+(st?'<span class="chip warn">Out of date</span>':'')+'</h3>'+figs(d)
  +need2bar(e)+weekStrip(d)
  +'<p class="note">Works out to '+money(e.rate,1)+' an hour. Based on '+e.past+' similar past job'+(e.past===1?'':'s')+', plus '+e.buffer+'% extra time for surprises.</p>';
 if(!st&&!fit&&d.phase!=='sent'){
  var w='';
  if(e.need>e.free+0.05)w+='<div class="warn"><span class="bang">!</span><div><b>Not enough time before '+lab(d.ask.by)+'</b><span>This needs about '+Math.round(e.need)+' hours. You have '+Math.round(e.free)+' hours free before then.</span></div></div>';
  if(d.ask.price!=null&&d.ask.price<e.lowest-0.5)w+='<div class="warn"><span class="bang">!</span><div><b>Price is under your minimum</b><span>'+money(d.ask.price)+' is '+money(Math.round(e.lowest-d.ask.price))+' less than the lowest you’d accept for '+(NW[d.ask.videos]||d.ask.videos)+' video'+(d.ask.videos===1?'':'s')+'.</span></div></div>';
  if(w)h+='<div class="warns">'+w+'</div>'}
 return h+'</section>'}
function reasons(d){
 var out=[],ch=(d.v&&d.v.capacity_changes)||[];
 ch.forEach(function(x){var used=x.before-x.after;if(Math.abs(used)<0.05||monday(x.week)>d.ask.by)return;
  var who=JOBS.filter(function(j){return j.h[x.week]&&j.id!==d.id}).map(function(j){return j.client});
  var b=blocksFor(x.week);
  if(used>0)out.push((who.length?'New bookings ('+who.join(', ')+')':'Bookings')+(b.length?' and blocked time':'')+' used '+n1(used)+' more hours in the week of '+lab(monday(x.week))+'.');
  else out.push(n1(-used)+' more hours are free in the week of '+lab(monday(x.week))+'.')});
 if(!out.length)out.push('Free hours changed in the weeks before your deadline.');
 return out}
function consequence(d){
 var live=freeBefore(d.ask.by),need=d.est.need;
 if(need>live+1e-9){var t='The full package ('+d.ask.text+') no longer fits: it needs '+n1(need)+' h and you have '+n1(live)+' h free.';
  var ok=d.opts.filter(function(o){return o.ok});if(ok.some(function(o){return o.key==='phased'}))t+=' Phased delivery still does.';
  if(ok.length)t+=' Options that still fit: '+ok.map(function(o){return o.name}).join(', ')+'.';return t}
 return live>d.est.free?'More time is free now. Your proposal still fits.':'Your proposal still fits, but the numbers changed. Re-run the estimate to refresh them.'}
function staleBlock(d){
 return '<section class="stale" role="alert"><h3>Your calendar changed since this estimate</h3><ul>'+reasons(d).map(function(r){return '<li>'+esc(r)+'</li>'}).join('')+'</ul><p>'+esc(consequence(d))+'</p><div class="acts"><button class="btn pri" data-act="rerun">Re-run the estimate</button><button class="btn" data-act="seecal">See it on the calendar</button></div></section>'}
function tickset(d){var k=d.v.version_id;if(!S.tick[k]){S.tick[k]={};d.opts.forEach(function(o){S.tick[k][o.id]=o.ok});if(d.v.offered_option_ids){d.opts.forEach(function(o){S.tick[k][o.id]=d.v.offered_option_ids.indexOf(o.id)>-1})}}return S.tick[k]}
function ticked(d){var t=tickset(d);return d.opts.filter(function(o){return o.ok&&t[o.id]})}
function optionsPanel(d){
 var t=tickset(d),h='<section class="panel"><h3><span>'+(d.opts.length>1?'Options for the client':'Option the client will see')+'</span></h3>';
 d.opts.forEach(function(o){
  h+='<div class="opt'+(o.ok?'':' nofit')+'"><div class="r1"><label><input type="checkbox" data-act="tick" data-opt="'+o.id+'"'+(o.ok&&t[o.id]?' checked':'')+(o.ok?'':' disabled')+'> <span>'+esc(o.name)+'</span></label><span class="pr">'+money(o.price)+'</span></div><div class="d">'+esc(o.desc)+'</div><div class="r3">'
  +(o.left==null?'':(o.ok?'<span class="fit-ok">Fits, '+n1(o.left)+' h left before '+lab(o.by)+'</span>':'<span class="fit-no">Doesn’t fit: short by '+n1(o.short)+' h before '+lab(o.by)+'</span>'))
  +'<button class="link" data-act="preview" data-opt="'+o.id+'">Preview on calendar</button></div></div>'});
 if(d.opts.length>1)h+='<p class="note">Untick any option you don’t want to offer.</p>';
 return h+'</section>'}
function simPanel(d){
 if(d.phase==='info')return '<section class="panel"><h3>Similar work to show</h3><p class="note">Not used for questions. It appears on the proposal once there is one.</p></section>';
 if(d.phase==='estimate')return '<section class="panel"><h3>Similar work to show</h3><p class="note">Appears after you run the estimate, when there is a proposal to send.</p></section>';
 var list=d.raw.similar_work||[];
 if(!list.length)return '<section class="panel"><h3>Similar work to show</h3><p class="note">Nothing in your portfolio library yet. Add work in Studio tools, Portfolio library.</p></section>';
 var s=list[(S.sim[d.id]||0)%list.length];
 return '<section class="panel"><h3>Similar work to show</h3><div class="sim"><div class="thumb" aria-hidden="true">Reel</div><div style="flex:1;min-width:0"><b>'+esc(s.title)+'</b><div class="note">'+esc(s.reason)+'</div></div>'+(list.length>1?'<button class="btn sm" data-act="sim">Change</button>':'')+'</div><p class="note" style="margin-top:8px">Shown on every proposal before it goes out.</p></section>'}

/* ---------- checks and approval ---------- */
function lockReason(d){
 if(d.phase==='counter'||d.phase==='review'){
  if(d.stale)return 'The calendar changed since this estimate. Re-run the estimate first.';
  if(d.opts.length&&!ticked(d).length)return 'Tick at least one option to offer.'}
 return ''}
function checkResult(d){
 var c=S.check[d.id];if(c)return c;var v=d.v;if(!v||v.outbound_status==='unchecked'||S.drafts[d.id]!=null)return null;
 return fromViolations(d,v.check_violations||[],v.outbound_status==='passed')}
function fromViolations(d,vs,passed){
 if(passed)return {safe:{ok:true},price:{ok:true}};
 var res={safe:{ok:true},price:{ok:true}};
 var priv=vs.filter(function(x){return ['PRIVATE_NUMBER','PRIVATE_LABEL','OTHER_CLIENT_NAME'].indexOf(x.code)>-1})[0];
 if(priv){var text=String(priv.text||''),what='something private';
  if(priv.code==='OTHER_CLIENT_NAME')what='another client’s name';
  else if(priv.code==='PRIVATE_LABEL')what='internal pricing wording';
  else if(d.est&&(text.indexOf(commas(d.est.lowest,2))>-1||text.indexOf(String(d.est.lowest))>-1))what='your minimum price';
  else if(d.est&&(text.indexOf(n2(d.est.need))>-1||text.indexOf(n2(d.est.free))>-1))what='your hours';
  var draft=String((S.drafts[d.id]!=null?S.drafts[d.id]:d.v.draft)||''),shown=draft.indexOf('S$'+text)>-1?'S$'+text:text;
  res.safe={ok:false,msg:'Blocked: this draft shows '+what,fix:priv.code==='PRIVATE_LABEL'?'Reword the internal pricing language before it can go to the client.':'Take out “'+shown+'” before it can go to the client.'}}
 var other=vs.filter(function(x){return !priv||x!==priv}).filter(function(x){return ['PRIVATE_NUMBER','PRIVATE_LABEL','OTHER_CLIENT_NAME'].indexOf(x.code)<0})[0];
 if(other)res.price={ok:false,msg:other.message||'The draft mentions something that is not one of your options.'};
 if(!vs.length&&!passed)res.price={ok:false,msg:'The check did not pass. Edit the draft and try again.'};
 return res}
function cleanDraft(d){var sig=JSON.stringify(d.v.options);var prior=d.raw.versions.filter(function(x){return x.version_no<d.v.version_no&&x.outbound_status==='passed'&&JSON.stringify(x.options)===sig});return prior.length?prior[prior.length-1].draft:null}
function checks(d){
 var c=checkResult(d),rs=lockReason(d),h='<h4 class="ph" style="margin-top:14px">Before it goes out</h4>',pend='Checked when you press Approve and send.';
 function row(x,title,ok){
  if(!c)return '<div class="chk"><span class="ic">○</span><div><b>'+title+'</b><span>'+pend+'</span></div></div>';
  if(x.ok)return '<div class="chk pass"><span class="ic">✓</span><div><b>'+title+'</b><span>'+ok+'</span></div></div>';
  return '<div class="chk block"><span class="ic">✕</span><div><b>'+esc(x.msg.indexOf('Blocked')===0?x.msg:'Not safe to send')+'</b><span>'+esc(x.fix||x.msg)+'</span></div></div>'}
 if(d.phase!=='info'){
  h+=row(c&&c.safe,'Safe to send','No hours, minimum price or other client names in the message.');
  h+=row(c&&c.price,'Price matches the estimate','Price and dates come from this estimate.');
  if(c&&!c.safe.ok&&cleanDraft(d))h+='<div class="row" style="margin-top:0"><button class="btn" data-act="clean">Use the clean draft</button></div>'}
 else h='';
 var lab2=d.phase==='info'?'Approve and send question':'Approve and send';
 var counter=d.phase==='counter'||d.phase==='review',passed=c&&c.safe.ok&&c.price.ok;
 if(counter){h='';if(c&&!passed){if(!c.safe.ok)h+=row(c.safe,'Safe to send','');if(!c.price.ok)h+=row(c.price,'Price matches the estimate','');if(!c.safe.ok&&cleanDraft(d))h+='<div class="row" style="margin-top:0"><button class="btn" data-act="clean">Use the clean draft</button></div>'}}
 if(S.confirm&&S.confirm.deal===d.id){
  var n=d.phase==='info'?0:ticked(d).length;
  h+='<div class="confirm"><b>'+(S.confirm.kind==='approve'?(d.phase==='info'?'Send this question to '+esc(d.client)+'?':'Checks passed. '+(canEmail(d)?'Email ':'Send ')+n+' option'+(n===1?'':'s')+' to '+esc(d.client)+'?'):'Reject this deal?')+'</b><p class="note" style="margin:4px 0 8px">'+(S.confirm.kind==='approve'?(d.phase==='info'?'The client gets your question. Nothing else goes out.':(canEmail(d)?'This creates their private proposal page and emails the link to '+esc(mailTo(d))+' from your Gmail. Only the ticked options are shown to them.':'This creates the client’s private proposal page. Only the ticked options are shown to them.')):'Nothing is sent to the client. The deal moves to Closed and keeps its history.')+'</p><div class="row" style="margin-top:0"><button class="btn pri" data-act="'+(S.confirm.kind==='approve'?'doApprove':'doReject')+'"'+(S.busy?' disabled':'')+'>'+(S.confirm.kind==='approve'?'Yes, send':'Yes, reject')+'</button><button class="btn" data-act="cancel">Cancel</button></div></div>'}
 else if(counter)h+='<div class="sendrow">'+(passed?'<span class="passline">✓ Safe to send, price matches</span>':c?'':'<span class="note">Checked when you press Approve and send.</span>')+'<span class="acts2"><button class="btn danger" data-act="reject">Reject</button><button class="btn pri" data-act="approve"'+(rs||S.busy?' disabled':'')+'>'+lab2+'</button></span></div>'+(rs?'<p class="lock">Approve is locked. '+esc(rs)+'</p>':'');
 else h+='<div class="row"><button class="btn pri" data-act="approve"'+(rs||S.busy?' disabled':'')+'>'+lab2+'</button>'+(d.phase==='info'?'':'<button class="btn danger" data-act="reject">Reject</button>')+'</div>'+(rs?'<p class="lock">Approve is locked. '+esc(rs)+'</p>':'<p class="lock">'+(d.phase==='info'?'Nothing goes out before you approve.':'Runs the checks, then creates the client’s private proposal page. Nothing goes out before you approve.')+'</p>');
 return h}
function draftText(d){if(S.drafts[d.id]!=null)return S.drafts[d.id];if(d.phase==='info')return d.question||'';
 /* When the proposal is emailed, the email message is the one message: it starts from QwenWork's email draft. */
 var e=hasMail(d)&&mailOf(d);if(e&&e.body&&!e.owner_edited)return e.link_path?e.body.split('[proposal link]').join(location.origin+e.link_path):e.body;return d.v?d.v.draft:''}
function draftPanel(d){
 return '<section class="panel"><h3><span>'+(d.phase==='info'?'Question for the client':'Draft message')+'</span><span class="note" style="font-weight:400">Click to edit</span></h3><textarea id="draft" aria-label="Draft message">'+esc(draftText(d))+'</textarea>'
 +'<div id="checkpanel">'+checks(d)+'</div></section>'}
function coll(key,title,body){var o=S.open[key];return '<div class="col"><button data-act="toggle" data-key="'+key+'" aria-expanded="'+(!!o)+'"><span>'+title+'</span><span>'+(o?'−':'+')+'</span></button>'+(o?'<div class="body">'+body+'</div>':'')+'</div>'}
/* The 11 brief items, in the order the client chat shows them. Chat facts are
   matched with the chat's own patterns (conversation.BRIEF_FIELDS). */
var BRIEF=__BRIEF_FIELDS__.map(function(f,i){return [f[0],new RegExp(f[1]),['format','production_mode','shoot_days','locations','deliverables','caption_versions','scripting','revision_rounds','deadline','editing_level','budget_sgd'][i]]});
var PLAIN={production_mode:{edit_only:'Edit only, from their footage',on_location:'On location',one_shoot_day:'One shoot day',multi_day:'Several shoot days'},
 scripting:{none:'No scripting',light:'Light scripting',full:'Full scripting'},
 editing_level:{simple:'Simple edit',standard:'Standard edit',premium:'Premium edit',advanced:'Advanced edit'}};
function words(x){x=String(x).replace(/^production\./,'').replace(/[_.-]+/g,' ').trim();return x.charAt(0).toUpperCase()+x.slice(1)}
function factText(v,item){
 if(v===null||v===undefined||v==='')return '';
 if(typeof v==='boolean')return v?'Yes':'No';
 if(Array.isArray(v))return v.map(function(x){return factText(x)}).join(', ');
 if(typeof v==='object')return Object.keys(v).map(function(k){return words(k)+': '+factText(v[k])}).join('; ');
 if(typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v))return lab(v);
 if(item==='Your budget'&&(typeof v==='number'||/^[\d,.\s]+$/.test(String(v))))return 'About S$'+String(typeof v==='number'?v.toLocaleString('en-SG'):v).trim();
 v=String(v);return v.charAt(0).toUpperCase()+v.slice(1)}
function offerText(k,v){
 if(v===null||v===undefined||v==='')return null;
 if(k==='format')return FMTCHIP[v]||words(v);
 if(PLAIN[k])return PLAIN[k][v]||words(v);
 if(k==='shoot_days')return v===0?'No shoot days':v+' shoot day'+(v===1?'':'s');
 if(k==='locations')return v===0?'No locations':v+' location'+(v===1?'':'s');
 if(k==='revision_rounds')return v+' round'+(v===1?'':'s');
 if(k==='deadline')return lab(v);
 if(k==='budget_sgd')return 'About '+money(v);
 return String(v)}
function briefModel(d){
 var off=(d.raw.offers.length?d.raw.offers[d.raw.offers.length-1].offer:null)||{},used={};
 /* deadline_kind only says which kind of date was asked about; the date itself is its own fact */
 var facts=(d.raw.brief_facts||[]).filter(function(x){return !/deadline_kind/.test(x.subject)});
 var ch={},v=d.v;((v&&v.comparison&&v.comparison.changed_fields)||[]).forEach(function(f){ch[f.field]=f.old});
 var missing=(d.missing||[]).map(function(x){return x==='Budget'?'Your budget':x});
 var rows=BRIEF.map(function(b){
  var f=null;facts.forEach(function(x){if(!f&&!used[x.subject]&&b[1].test(x.subject)){f=x;used[x.subject]=1}});
  var text=f?(f.status==='excluded'?'Not needed':factText(f.value,b[0])):null;
  if(!text)text=missing.indexOf(b[0])>-1?null:offerText(b[2],off[b[2]]);
  var was=ch[b[2]]!=null?offerText(b[2],ch[b[2]]):null;
  return {label:b[0],text:text||null,was:was}});
 var more=facts.filter(function(x){return !used[x.subject]}).map(function(x){return {label:words(x.subject),text:x.status==='excluded'?'Not needed':factText(x.value)}}).filter(function(r){return r.text});
 return {rows:rows,more:more}}
function briefHtml(d){
 var m=briefModel(d),n=m.rows.filter(function(r){return r.text}).length;
 var h='<p class="note">'+n+' of 11 given.</p><div class="tw"><table class="brief11"><tbody>'
 +m.rows.map(function(r){var miss=!r.text;
  return '<tr><th scope="row">'+r.label+'</th><td>'+(miss?'<span class="miss">Not given yet</span>':esc(r.text)+(r.was?' <span class="was">(was '+esc(r.was)+')</span>':''))+'</td><td class="src">'+(miss?'<span class="chip bad">Ask them</span>':'')+'</td></tr>'}).join('')+'</tbody></table></div>';
 if(m.more.length)h+='<h4 class="more">Other details</h4><div class="tw"><table class="brief11"><tbody>'+m.more.map(function(r){return '<tr><th scope="row">'+esc(r.label)+'</th><td colspan="2">'+esc(r.text)+'</td></tr>'}).join('')+'</tbody></table></div>';
 return h}
var STEP={claimed:'Brief received',resume:'Brief received again',intake:'Intake saved',scoping:'Similar past jobs picked',engine:'Estimate made',engine_evaluate:'Estimate made',reevaluate:'Estimate re-run',draft:'Draft written',edit_draft:'You edited the draft',outbound:'Draft checked',outbound_check:'Draft checked',review:'Waiting for your review',approve:'Proposal sent',reject:'You rejected this',client_change:'Client asked for a change',client_accept:'Client picked an option',capacity_revalidate:'Calendar re-checked',rotate_token:'Client link reissued',confirm_booking:'You confirmed the booking',release_booking:'You removed it from the calendar',close_deal:'Deal closed',needs_information:'Checked what was missing',stale_version:'Change was for an older version',error:'Something went wrong',chat:'Buyer chat answered',reference:'Reference video watched',compose:'Proposal page composed'};
function stepLine(s){
 var t=STEP[s.step_key]||String(s.step_key).replace(/_/g,' '),n='';
 if(s.step_key==='approve'&&s.status!=='ok'){t='Approve refused';n='The check or the calendar stopped it.'}
 else if((s.step_key==='outbound_check'||s.step_key==='outbound')&&s.status==='blocked'){t='Draft blocked by the check'}
 else if(s.step_key==='outbound_check'&&s.status==='passed'){t='Draft passed the check'}
 else if(s.step_key==='needs_information'){var j=null;try{j=JSON.parse(s.private_note)}catch(e){}if(j&&j.question_sent){t='Question sent';n=j.question}else if(j&&j.missing_fields){n='Missing: '+j.missing_fields.map(function(f){return FIELD[f]||f}).join(', ')+'.'}}
 else if(s.step_key==='engine_evaluate'&&s.status==='running'){t='Estimate started'}
 else if(s.step_key==='engine_evaluate'){var m=/verdict=(\w+)/.exec(s.private_note||'');if(m)n={accept:'Fits the calendar.',counter:'Doesn’t fit as asked, so options were made.',clarify:'Needs your estimate.',decline:'Doesn’t fit at all.'}[m[1]]||''}
 if(s.trigger==='api')n=(n?n+' ':'')+'QwenWork API run.'
 return [when(s.finished_at||s.started_at),t,n]}
function histHtml(d){
 var steps=d.raw.steps.slice().reverse(),show=S.more[d.id]?steps:steps.slice(0,8);
 var rows=show.map(stepLine).map(function(r){return '<li><time>'+esc(r[0])+'</time><span><b>'+esc(r[1])+'</b>'+(r[2]?'<br><span class="note">'+esc(r[2])+'</span>':'')+'</span></li>'}).join('');
 var total=d.raw.steps_total||steps.length;
 var more=total>show.length?'<p class="note">Showing the latest '+show.length+' of '+total+' steps. Repeated checks that found nothing new are no longer logged. <button class="link" data-act="more">Show earlier</button></p>':'';
 return '<ul class="tl">'+rows+'</ul>'+more}
function head(d){var c=headChip(d);return '<div class="head"><div><h1>'+esc(d.title)+'</h1><p class="meta">'+esc(d.src)+' · received '+esc(d.rcv)+'</p></div><span class="chip '+c[1]+'">'+c[0]+'</span></div>'}
function approvalAt(d,action){var a=(d.raw.approvals||[]).filter(function(x){return x.action===action});return a.length?when(a[a.length-1].decided_at):''}
function sentCard(d){
 var v=d.v,url=v&&v.client_url?location.origin+v.client_url:'';
 var picked=v&&v.accepted_option&&v.accepted_option.terms&&!v.confirmed;
 return '<section class="sent"><b>Sent to '+esc(d.client)+'</b><span>Their private proposal page is ready.</span>'+(url?'<code>'+esc(url)+'</code><div class="row" style="margin-top:4px"><button class="btn pri" data-act="page">Go to page</button><button class="btn" data-act="copy">Copy link</button></div>':'<span class="note">The link was created before links were stored. Reissue it from History if you need it.</span>')
 +(picked?'<span><b>'+esc(d.client)+' picked '+esc(optLabel(v.accepted_option.terms))+'.</b></span><div class="row" style="margin-top:0"><button class="btn pri" data-act="confirmBooking">Confirm booking</button></div>':'')
 +'<span>Booking only becomes final when you confirm it.</span></section>'}
function optLabel(t){var m=(latestMeta()[t.option_id])||{};var desc=(t.phases&&t.phases.length>1)?t.phases.map(function(p,i){return p.deliverables+(i?' more':' video'+(p.deliverables===1?'':'s'))+' by '+lab(p.deadline)}).join(', '):t.deliverables+' video'+(t.deliverables===1?'':'s')+' by '+lab(t.deadline);return (m.label||t.option_id)+': '+desc+', '+money(t.price_sgd)}
function latestMeta(){var d=DEALS[S.deal],m={};((d&&d.v&&d.v.option_meta)||[]).forEach(function(x){m[x.option_id]=x});return m}
function whyUnpriced(d){
 var off=(d.raw.offers.length?d.raw.offers[d.raw.offers.length-1].offer:{})||{},u=(d.v&&d.v.unpriced)||{},miss=(u.missing||[]).join(' ');
 var kind=FMT[off.format]||(off.format?String(off.format).replace(/_/g,' '):'video'),size=(off.shoot_days?off.shoot_days+' shoot day'+(off.shoot_days===1?'':'s'):'edit only');
 if(off.graphics==='custom_animation')return 'Custom animation is not something the engine can price by itself, so this needs your estimate.';
 if(miss.indexOf('studio_approved_promo_template')>-1)return 'The engine has no pricing rule yet for this kind of job ('+kind+', '+size+'), so this needs your estimate.';
 if(miss.indexOf('unsupported_template_scope')>-1||miss.indexOf('production_complexity')>-1||miss.indexOf('Alex:graphics')>-1)return 'This job is outside the work the engine prices on its own ('+kind+', '+size+'), so this needs your estimate.';
 if(miss.indexOf('buyer:')>-1)return 'The brief is missing something the engine needs, so it could not be priced yet.';
 return 'The engine could not price this job by itself, so this needs your estimate.'}
function whyLine(text){return '<div class="okline" style="background:var(--amber-soft);color:var(--amber)"><span>!</span><span>'+esc(text)+'</span></div>'}
function liveEst(d){
 var t=readTotals(d),by=d.ask&&d.ask.by,free=by?freeBefore(by):0,rows=by?weeksUpTo(by).map(function(w){return {week:w.week,free:liveFree(w)}}):[];
 return {need:t.h,free:free,fit:t.h<=free+1e-9,list:t.p,lowest:null,rate:t.h?t.p/t.h:0,past:0,buffer:0,all:rows}}
function liveEstimatePanel(d){
 if(!d.ask||!d.ask.by)return '';
 var e=liveEst(d),has=e.need>0,gap=e.free-e.need,short=gap<-0.05,price=d.ask.price,cost;
 var hours=has?gapCol(ICON_CLOCK,'Hours',short?'bad':'ok',short?'−'+Math.max(1,Math.round(-gap))+' h':'+'+Math.round(gap)+' h',short?'short':'to spare',[['Needed',e.need,Math.round(e.need)+' h'],['Available',e.free,Math.round(e.free)+' h']])
  :gapCol(ICON_CLOCK,'Hours','','–','fill in the quantities',[['Needed',0,'–'],['Available',e.free,Math.round(e.free)+' h']]);
 if(!has||price==null)cost=gapCol(ICON_DOLLAR,'Budget','',price==null?'Not given':money(price),has?'':'offered',[['Offered',price||0,price==null?'—':money(price)],['Your price',e.list,has?money(Math.round(e.list)):'–']]);
 else{var under=price<e.list-0.5;cost=gapCol(ICON_DOLLAR,'Budget',under?'bad':'ok',(under?'−':'+')+money(Math.abs(Math.round(price-e.list))),under?'under your price':'within their budget',[['Offered',price,money(price)],['Your price',e.list,money(Math.round(e.list))]])}
 return '<section class="panel gapcard" id="livest">'+hours+cost+'</section>'}
function estimateForm(d){
 var rates=ST.price_list||[],q=S.qty[d.id];
 if(!q){q={};var off=(d.raw.offers.length?d.raw.offers[d.raw.offers.length-1].offer:{})||{};
  if(off.graphics==='custom_animation'){q.anim=off.deliverables||1;q.edit=off.deliverables||0;q.cap=off.caption_versions||0}else{q.promo=off.deliverables||1;q.cap=off.caption_versions||0}S.qty[d.id]=q}
 var rows=rates.map(function(r){return '<tr><th scope="row" style="color:var(--ink)">'+esc(r.name)+'<div class="note" style="font-weight:400">'+esc(r.unit)+'</div></th><td class="n">'+n1(r.hours)+' h</td><td class="n">'+money(r.price_sgd)+'</td><td class="n"><input class="qty" id="q-'+r.id+'" type="number" min="0" step="1" value="'+(q[r.id]||0)+'" aria-label="Quantity of '+esc(r.name)+'"></td></tr>'}).join('');
 return step(1,'Fill in the quantities','<p class="note">A starting point from your price list. Change the quantities to match the job.</p><div class="tw"><table><thead><tr><th>Item</th><th class="n">Hours each</th><th class="n">Price each</th><th class="n">Quantity</th></tr></thead><tbody>'+rows+'</tbody></table></div><p id="esttotals">'+totalsHtml(readTotals(d))+'</p>','<button class="link" data-act="rates">Edit your price list</button>')
 +step(2,'Run the estimate','<p class="note">The engine checks your calendar and sets your minimum. Then this deal moves to Ready for review or Needs a counter.</p><div class="row" style="margin-top:0"><button class="btn pri" data-act="runEst"'+(S.busy?' disabled':'')+'>Run estimate</button></div>')}
function readTotals(d){var h=0,p=0,q=S.qty[d.id]||{};(ST.price_list||[]).forEach(function(r){var el=document.getElementById('q-'+r.id),n=el?(parseFloat(el.value)||0):(q[r.id]||0);h+=n*r.hours;p+=n*r.price_sgd});return {h:h,p:p}}
function totalsHtml(t){return 'Total: <b>'+n1(t.h)+' h</b> and <b>'+money(t.p)+'</b>'}

function priorVersion(d){var c=d.v&&d.v.comparison;if(!c||!c.prior_offer_id)return null;var vs=d.raw.versions.filter(function(x){return x.offer_id===c.prior_offer_id});return vs.length?vs[vs.length-1]:null}
function priorPrice(d){var pv=priorVersion(d);if(!pv)return null;var opts=pv.options||[],pick=null;
 var acc=pv.accepted_option&&pv.accepted_option.terms;if(acc)pick=acc;
 if(!pick&&pv.selected_option_id)pick=opts.filter(function(o){return o.option_id===pv.selected_option_id})[0];
 if(!pick&&pv.offered_option_ids&&pv.offered_option_ids.length){var m={};(pv.option_meta||[]).forEach(function(x){m[x.option_row_id]=x.option_id});pick=opts.filter(function(o){return pv.offered_option_ids.some(function(id){return m[id]===o.option_id})})[0]}
 if(!pick)pick=opts[0];return pick?{no:pv.version_no,price:pick.price_sgd}:null}
var CHG_FIELD={deliverables:'Videos',caption_versions:'Captioned versions',deadline:'Deadline',budget_sgd:'Their budget'};
function changePanel(d){
 var v=d.v,c=v&&v.comparison;if(!c||!c.is_revision||!v.verdict||['review','counter','nofit'].indexOf(d.phase)<0)return '';
 function fmt(f,x){if(x==null||x==='')return 'not given';if(f==='deadline')return lab(x);if(/_sgd$/.test(f))return money(x);return String(x).replace(/_/g,' ')}
 var rows=(c.changed_fields||[]).map(function(f){return '<tr><th scope="row">'+esc(CHG_FIELD[f.field]||words(f.field))+'</th><td class="was">'+esc(fmt(f.field,f.old))+'</td><td class="now">'+esc(fmt(f.field,f.new))+'</td></tr>'}).join('');
 var prior=priorPrice(d),was=prior?'version '+prior.no:'the current proposal',e=v.estimate||{},total=null,cls='',title,why,note='';
 var full=d.opts.filter(function(o){return o.key==='hold_scope'})[0]||d.opts.filter(function(o){return o.key==='as_offered'})[0];
 if(v.verdict==='accept'||v.verdict==='accept_with_approval'){total=d.opts.length?d.opts[0].price:e.list_sgd;title='Accept the change at '+money(total);
  why=v.verdict==='accept'?'It fits your calendar and their budget covers it.':'It fits your calendar. Their budget is under your list price but above your minimum, so it’s your call.';note='Price for the change as the client asked.'}
 else if(v.verdict==='counter'){cls=' counter';total=full?full.price:e.list_sgd;title='Send counter options';
  why='The change doesn’t fit as asked. Each option below keeps one of the client’s wishes. Untick any you don’t want to offer.';note=full?'Full change on a date that fits ('+full.name+').':'List price for the change as asked.'}
 else if(v.verdict==='decline'){cls=' decline';title='Decline the change and keep '+was+' open';why='No option fits your calendar and their budget. The current proposal still stands for the client to accept.';note='No price works for this change.'}
 else{title='This change needs your own estimate';why='The engine couldn’t price it with your current rules.'}
 var delta=(total!=null&&prior)?total-prior.price:null;
 var figs='<div class="figs">'+(prior?'<div class="fig"><span>Client pays now ('+esc(was)+')</span><b>'+money(prior.price)+'</b></div>':'')
  +'<div class="fig"><span>Suggested new total</span><b>'+(total!=null?money(total):'—')+'</b></div>'
  +(delta!=null?'<div class="fig delta"><span>The change costs</span><b>'+(delta>=0?'+':'−')+money(Math.abs(delta))+'</b></div>':'')+'</div>';
 return '<section class="panel chg"><h3><span>What changed since '+esc(was)+'</span></h3>'+(rows?'<table><thead><tr><th>Item</th><th>Was</th><th>Now</th></tr></thead><tbody>'+rows+'</tbody></table>':'')
  +figs+'<p class="note">'+esc(note)+'</p><div class="rec'+cls+'"><b>Suggested: '+esc(title)+'</b><span>'+esc(why)+'</span><span class="note">The engine only suggests. You decide below.</span></div></section>'}
/* ---------- counter ready and ready for review: what they want, time and money, three steps ---------- */
var UNIT={deliverables:'video',caption_versions:'captioned version',shoot_days:'shoot day',locations:'location',revision_rounds:'revision round'};
function changeText(f){
 var u=UNIT[f.field];
 if(u&&f.old!=null&&f.new!=null){var n=f.new-f.old,a=Math.abs(n);return a+(n>0?' extra ':' fewer ')+u+(a===1?'':'s')}
 if(f.field==='deadline'&&f.new)return 'Delivery by '+lab(f.new)+(f.old?' instead of '+lab(f.old):'');
 if(f.field==='budget_sgd'&&f.new!=null)return 'A budget of '+money(f.new)+(f.old!=null?' instead of '+money(f.old):'');
 return (CHG_FIELD[f.field]||words(f.field))+': '+(f.new==null||f.new===''?'not given':String(f.new).replace(/_/g,' '))}
/* A requirement as a short phrase. Money fields are left out of the before/after card. */
function reqText(k,x){
 var none=x==null||x===''||x===false||x===0||x==='none';
 if(k==='caption_versions')return none?'No captions':x+' captioned version'+(x===1?'':'s');
 if(UNIT[k])return none?'No '+UNIT[k]+'s':x+' '+UNIT[k]+(x===1?'':'s');
 if(k==='deadline')return none?'No deadline':'Delivery by '+lab(x);
 if(k==='editing_level')return none?'No editing':(PLAIN.editing_level[x]||words(x)+' edit');
 if(k==='scripting')return none?'No scripting':(PLAIN.scripting[x]||words(x));
 if(k==='production_mode')return PLAIN.production_mode[x]||words(x||'not given');
 if(k==='graphics')return none?'No graphics':x===true?'Graphics':words(x);
 return words(k)+': '+(none?'none':words(x))}
function reqTag(f){
 if(UNIT[f.field]&&f.old&&f.new!=null){var n=f.new-f.old,a=Math.abs(n);return (n>0?'+':'−')+a+' '+(f.field==='caption_versions'?'caption'+(a===1?'':'s'):UNIT[f.field]+(a===1?'':'s'))}
 return (f.old==null||f.old===''||f.old===false||f.old===0||f.old==='none')?'New':'Changed'}
function beforeAfter(d,ch){
 return '<section class="panel wants"><span>'+esc(d.client)+(d.said?' said':' asked for a change')+'</span>'+(d.said?'<b>“'+esc(d.said)+'”</b>':'')
 +'<div class="ba"><div class="ba-box"><span>Before</span>'+ch.map(function(f){return '<div class="ba-row"><strong>'+esc(reqText(f.field,f.old))+'</strong></div>'}).join('')+'</div><i aria-hidden="true">→</i>'
 +'<div class="ba-box now"><span>After</span>'+ch.map(function(f){return '<div class="ba-row"><strong>'+esc(reqText(f.field,f.new))+'</strong><em>'+esc(reqTag(f))+'</em></div>'}).join('')+'</div></div></section>'}
function clock(t){t=Math.max(0,Math.round(t||0));return Math.floor(t/60)+':'+String(t%60).padStart(2,'0')}
function refClips(d){
 var list=(d.raw.references||[]).slice(0,3);if(!list.length)return '';
 var f=list[0],sum=list.length>1?list.length+' reference clips':'Reference clip'+(f.start!=null?' · marked '+clock(f.start)+(f.end!=null&&f.end>f.start?'–'+clock(f.end):''):'');
 return '<div class="refwrap">'+coll('ref'+d.id,esc(sum),refBody(list))+'</div>'}
function refBody(list){
 var many=list.length>1;
 return '<div class="refs">'+list.map(function(r){
  var has=r.start!=null,at=has?(r.end!=null&&r.end>r.start?clock(r.start)+'–'+clock(r.end):'from '+clock(r.start)):'';
  var src='/api/reference/'+encodeURIComponent(r.asset_id)+(has?'#t='+r.start+(r.end!=null&&r.end>r.start?','+r.end:''):'');
  return '<div class="refclip"><video controls playsinline preload="metadata" src="'+esc(src)+'" aria-label="'+esc('Reference clip '+r.filename)+'"></video>'
  +'<div class="refmeta"><span class="refname">'+esc(r.filename)+'</span>'
  +(has?(many?'<span class="refat">Marked '+esc(at)+'</span>':''):'<span class="note">No moment marked</span>')
  +(r.note?'<span class="refnote">“'+esc(r.note)+'”</span>':'')
  +(has?'<button class="link" data-act="refplay" data-src="'+esc(r.asset_id)+'" data-t="'+r.start+'">Play the marked moment</button>':'')+'</div></div>'}).join('')+'</div>'}
function wantsCard(d){
 var h=wantsCore(d),r=refClips(d);if(!r)return h;
 if(!h)return '<section class="panel wants"><span>'+esc(d.client)+' sent a reference</span>'+r+'</section>';
 return h.replace(/<\/section>$/,r+'</section>')}
function wantsCore(d){
 if(d.pick){var f=d.first;
  return '<section class="panel wants"><span>'+esc(d.client)+(d.phase==='booked'?' booked':' picked')+'</span><b>“'+esc(d.pick.desc+' for '+money(d.pick.price))+'”</b>'
  +(f&&(f.videos!==d.ask.videos||f.by!==d.ask.by||f.price!==d.pick.price)?'<q>First asked for '+esc(f.text)+(f.price!=null?', budget about '+money(f.price):'')+'.</q>':'')+'</section>'}
 var c=d.v&&d.v.comparison,ch=(c&&c.is_revision&&c.changed_fields)||[];
 var reqs=ch.filter(function(f){return !/_sgd$/.test(f.field)});if(reqs.length)return beforeAfter(d,reqs);
 var text=ch.length?ch.map(changeText).join(', '):(d.ask?d.ask.videos+' video'+(d.ask.videos===1?'':'s')+(d.ask.by?' by '+lab(d.ask.by):''):'');
 if(!text)return '';
 return '<section class="panel wants"><span>'+esc(d.client)+' wants</span><b>“'+esc(text)+'”</b>'+(d.said?'<q>“'+esc(d.said)+'”</q>':'')+'</section>'}
var ICON_CLOCK='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#3d4945" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/></svg>';
var ICON_DOLLAR='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#3d4945" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M15.5 8.2c-.6-1.1-1.9-1.7-3.5-1.7-2 0-3.4 1-3.4 2.6 0 3.6 7 1.9 7 5.6 0 1.7-1.5 2.8-3.6 2.8-1.7 0-3.1-.7-3.7-1.9"/></svg>';
var ICON_PENCIL='<svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4z"/><path d="M13.5 6.5l4 4"/></svg>';
function gapCol(icon,title,state,num,words2,bars){
 var top=Math.max.apply(null,bars.map(function(x){return x[1]||0}).concat(1));
 return '<div class="gapcol'+(state?' '+state:'')+'"><div class="gaphead"><i aria-hidden="true">'+icon+'</i><h3>'+title+'</h3></div>'
 +'<div class="gapnum"'+(state==='bad'?' role="alert"':'')+'><b>'+num+'</b>'+(words2?'<span>'+(state?'<i aria-hidden="true"></i>':'')+words2+'</span>':'')+'</div>'
 +bars.map(function(x,i){return '<div class="mini"><span>'+x[0]+'</span><div><u'+(i?'':' class="main-bar"')+' style="width:'+Math.round(Math.max(0,x[1]||0)/top*100)+'%"></u></div><b>'+x[2]+'</b></div>'}).join('')+'</div>'}
function gaps(d){
 var e=d.est,gap=e.free-e.need,short=gap<-0.05,price=d.ask.price;
 var hours=gapCol(ICON_CLOCK,'Hours',short?'bad':'ok',short?'−'+Math.max(1,Math.round(-gap))+' h':'+'+Math.round(gap)+' h',short?'short':'to spare',[['Needed',e.need,Math.round(e.need)+' h'],['Available',e.free,Math.round(e.free)+' h']]);
 var under=price!=null&&price<e.lowest-0.5,off=price!=null&&!under&&(d.v.reason_codes||[]).indexOf('OVER_DISCOUNT_LIMIT')>-1;
 var lowest=['Your minimum',e.lowest,money(Math.round(e.lowest))],cost;
 if(price==null)cost=gapCol(ICON_DOLLAR,'Budget','','Not given','',[['Offered',0,'—'],lowest]);
 else{var offered=['Offered',price,money(price)];
  cost=under?gapCol(ICON_DOLLAR,'Budget','bad','−'+money(Math.round(e.lowest-price)),'under your minimum',[offered,lowest])
   :off?gapCol(ICON_DOLLAR,'Budget','bad','−'+money(Math.round(e.list-price)),'past your discount limit',[offered,['Your price',e.list,money(Math.round(e.list))]])
   :gapCol(ICON_DOLLAR,'Budget','ok','+'+money(Math.max(0,Math.round(price-e.lowest))),'above your minimum',[offered,lowest])}
 return '<section class="panel gapcard">'+hours+cost+'</section>'}
function step(n,title,body,extra){return '<section class="step"><div class="step-h"><i aria-hidden="true">'+n+'</i><h3>'+title+'</h3>'+(extra||'')+'</div>'+body+'</section>'}
function optionCards(d){
 var t=tickset(d);
 return '<div class="ocards">'+d.opts.map(function(o){var on=o.ok&&t[o.id];
  return '<div class="ocard'+(on?' on':'')+(o.ok?'':' nofit')+'"><label><input type="checkbox" data-act="tick" data-opt="'+o.id+'"'+(on?' checked':'')+(o.ok?'':' disabled')+'><span><span class="onm">'+esc(o.name)+'</span><span class="opr">'+money(o.price)+'</span>'
  +o.desc.split(', ').map(function(p){return '<span class="opt-pt"><span aria-hidden="true">•</span><span>'+esc(p)+'</span></span>'}).join('')+'</span></label>'
  +(o.ok||o.left==null?'':'<span class="fit-no">Doesn’t fit: short by '+n1(o.short)+' h before '+lab(o.by)+'</span>')
  +'<button class="link" data-act="preview" data-opt="'+o.id+'">Preview on calendar</button></div>'}).join('')+'</div>'}
function workRow(d){
 var list=d.raw.similar_work||[];
 if(!list.length)return '<p class="note">Nothing in your portfolio library yet. Add work in Studio tools, Portfolio library.</p>';
 var s=list[(S.sim[d.id]||0)%list.length];
 return '<div class="sim"><div class="thumb" aria-hidden="true">Reel</div><b>'+esc(s.title)+'</b>'+(list.length>1?'<button class="btn sm" data-act="sim">Change</button>':'')+'</div>'}
function mailOf(d){return d.raw.email||null}
function mailTo(d){var e=mailOf(d);if(e&&e.to)return e.to;var m=S.mail[d.id];return m&&m.to&&/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(m.to.trim())?m.to.trim():''}
function canEmail(d){var e=mailOf(d);return !!(e&&e.can_send&&mailTo(d))}
function hasMail(d){var e=mailOf(d);return !!(e&&(d.phase==='review'||d.phase==='counter'))}
function mailText(d){var e=mailOf(d)||{},m=S.mail[d.id]||{};return {subject:m.subject!=null?m.subject:(e.subject||''),body:draftText(d)}}
function emailBox(d){
 var e=mailOf(d);if(!e)return '';
 var t=mailText(d),typed=(S.mail[d.id]||{}).to||'';
 var to=e.to?'<span>To '+esc(e.to)+(e.from?' · from '+esc(e.from):'')+'</span>':'';
 var note=!e.can_send?'<p class="mailnote" style="margin:0">This dashboard can’t send email'+(/URL/.test(e.not_ready_reason||'')?' because its links only open on this computer. Email goes out from your online (Railway) dashboard.':' yet because Gmail isn’t set up here.')+' Approve still creates their page, and you share the link yourself.</p>':'';
 return '<div class="mail"><div class="mail-h"><b>Email to '+esc(d.client)+(e.drafted_by==='qwenwork'?'<span class="qw">Drafted by QwenWork</span>':'')+'</b>'+to+'</div>'
 +(e.to?'':'<label>To<input id="mto" type="email" placeholder="Client’s email address" value="'+esc(typed)+'"></label>'+(e.can_send?'':''))
 +note
 +'<label>Subject<input id="msubj" maxlength="150" value="'+esc(t.subject)+'"></label>'
 +'<label>Message<textarea id="draft" aria-label="Email message">'+esc(t.body)+'</textarea></label>'+'</div>'}
function mailSent(d){
 var e=mailOf(d),x=e&&e.sent;if(!x)return '';
 if(x.status==='accepted')return '<p class="mailsent">Emailed to '+esc(x.recipient)+(x.accepted_at?' on '+esc(when(x.accepted_at)):'')+': “'+esc(x.subject)+'”</p>';
 if(x.status==='queued'||x.status==='sending')return '<p class="mailsent">Sending to '+esc(x.recipient)+'…</p>';
 if(x.status==='failed')return '<p class="mailsent bad">The email to '+esc(x.recipient)+' didn’t go out. '+esc(x.error||'')+'</p><div class="row" style="margin-top:0"><button class="btn sm" data-act="retryMail" data-vid="'+esc(x.version_id)+'">Try the email again</button></div>';
 return '<p class="mailsent bad">The email to '+esc(x.recipient)+' may not have gone out. Check your Gmail Sent folder before sending it again.</p>'}
function counterView(d){
 var h='<div class="main"><div class="head"><div><h1>'+esc(d.client)+'</h1></div>'+(d.phase==='counter'?'<span class="needtag">Needs a counter</span>':'')+'</div>';
 h+=wantsCard(d);
 if(d.stale)h+=staleBlock(d);
 if(d.est&&d.ask)h+=gaps(d);
 h+=step(1,d.opts.length>1?'Choose what to offer':'Check what you’re offering',optionCards(d));
 h+=step(2,'Show them similar work',workRow(d));
 h+=step(3,'Check the message and send',(hasMail(d)?emailBox(d):'<textarea id="draft" aria-label="Message to the client">'+esc(draftText(d))+'</textarea>')+'<div id="checkpanel">'+checks(d)+'</div>','<button class="pencil" data-act="editDraft" aria-label="Edit message" title="Edit message">'+ICON_PENCIL+'</button>');
 if(d.raw.finished&&(ST.hashmeta||ST.thankyou))h+=finishedStep(d);
 return h+coll('cbrief','Brief',briefHtml(d))+coll('hist','History',histHtml(d))+'</div>'}
function offeredCards(d,only){
 var acc=d.v&&d.v.accepted_option&&d.v.accepted_option.terms,ak=acc&&acc.option_id;
 var sent=(d.v&&d.v.offered_option_ids)||null;
 var list=d.opts.filter(function(o){return (only?o.key===ak:(!sent||sent.indexOf(o.id)>-1||o.key===ak))});
 if(!list.length)return '<p class="note">No options were offered.</p>';
 return '<div class="ocards">'+list.map(function(o){var p=ak&&o.key===ak;
  return '<div class="ocard ro'+(p?' on':'')+(ak&&!p?' off':'')+'"><span class="onm">'+esc(o.name)+(p?'<em class="picked">Picked</em>':'')+'</span><span class="opr">'+money(o.price)+'</span>'
  +o.desc.split(', ').map(function(t){return '<span class="opt-pt"><span aria-hidden="true">•</span><span>'+esc(t)+'</span></span>'}).join('')+'</div>'}).join('')+'</div>'}
function linkRow(d){var url=d.v&&d.v.client_url?location.origin+d.v.client_url:'';
 return url?'<code class="plink">'+esc(url)+'</code><div class="row" style="margin-top:0"><button class="btn" data-act="page">Go to page</button><button class="btn" data-act="copy">Copy link</button></div>':'<p class="note">The link was created before links were stored. Reissue it from History if you need it.</p>'}
function startHours(){var h=((ST.rate_card||{}).hours||[]).filter(function(x){return x.id==='baseline_hours_per_promo_video'})[0];return h?h.value:7}
function finishOptions(){
 var h='';
 if(ST.hashmeta&&ST.hashmeta.enabled){var connected=ST.hashmeta.connected;
  h+='<div style="margin-top:16px"><label><input id="finish-case" type="checkbox"'+(connected?'':' disabled')+'> <b>Draft a case study for my website</b> <small>New</small></label><p class="note">Hashmeta writes it as a draft on your site. Nothing goes live until you publish it there. Prices and hours are never sent.</p>'+(connected?'':'<a href="/hashmeta/connect">Connect Hashmeta</a>')+'</div>'
   +'<div id="finish-name-row" hidden><label><input id="finish-name" type="checkbox"> <b>Use their business name</b></label><p class="note">Only if they agreed. Unticked, it says “a neighbourhood coffee roaster”.</p></div>'}
 if(ST.thankyou&&ST.thankyou.enabled)h+='<div style="margin-top:12px"><label><input id="finish-thanks" type="checkbox"> <b>Draft a thank-you email</b></label></div>';
 return h}
function safeExternal(url){return /^https:\/\//i.test(url||'')?esc(url):'#'}
function finishExtras(d){var h='',c=d.raw.case_study,t=d.raw.thank_you;
 if(ST.hashmeta&&ST.hashmeta.enabled){
  if(!c)h+='<p><button class="btn sm" data-act="caseDraft"'+(ST.hashmeta.connected?'':' disabled')+'>Draft a case study</button>'+(ST.hashmeta.connected?'':' <a href="/hashmeta/connect">Connect Hashmeta</a>')+'</p>';
  else if(c.status==='queued'||c.status==='writing')h+='<div class="stcard wait"><b>Case study: Hashmeta is writing the draft</b><span>'+esc(c.progress||'Waiting to start')+(c.error?'<br><small>Last try: '+esc(c.error)+'. Trying again.</small>':'')+'</span></div>';
  else if(c.status==='ready')h+='<div class="stcard ok"><b>Case study: draft ready in Hashmeta</b><span>'+esc(c.title)+'<br>Check it, then press Publish in Hashmeta</span><p><a href="'+safeExternal(c.page_url)+'" target="_blank" rel="noopener">Preview the draft</a> · <a href="'+safeExternal(c.task_url)+'" target="_blank" rel="noopener">Open in Hashmeta</a></p></div>';
  else h+='<div class="stcard" style="background:#fff7e6"><b>Couldn’t reach Hashmeta</b>'+(c.error?'<span><small>'+esc(c.error)+'</small></span>':'')+'<button class="btn sm" data-act="caseRetry">Try again</button></div>'}
 if(ST.thankyou&&ST.thankyou.enabled){
  if(!t||t.status==='dismissed')h+='<p><button class="btn sm" data-act="thanksDraft">Write the thank-you email</button></p>';
  else if(t.status==='sent')h+='<p>Thank-you email sent to '+esc(t.recipient)+' from your Gmail on '+esc(when(t.sent_at))+'</p>';
  else if(t.status==='sending')h+='<p>'+(t.error?esc(t.error):'Sending thank-you email…')+'</p>';
  else h+='<div style="margin-top:16px"><label class="field">To<input id="thanks-to" type="email" value="'+esc(t.recipient||'')+'"></label><label class="field">Subject<input id="thanks-subject" value="'+esc(t.subject)+'"></label><label class="field">Message<textarea id="thanks-body" rows="10">'+esc(t.body)+'</textarea></label>'+(t.error?'<p class="note">'+esc(t.error)+'</p>':'')+'<div class="row"><button class="btn pri" data-act="thanksSend">Send from my Gmail</button><button class="btn" data-act="thanksDismiss">Not now</button></div></div>'}
 return h}
document.addEventListener('change',function(e){if(e.target&&e.target.id==='finish-case'){var row=document.getElementById('finish-name-row');if(row)row.hidden=!e.target.checked}});
function finishedStep(d){
 var f=d.raw&&d.raw.finished;
 if(f){var t='It took '+n1(f.actual_hours)+' h and finished on '+lab(f.end)+'.';
  var body=f.learns?'<p>Added to your past jobs. It took <b>'+n1(f.hours_per_video)+' h a video</b> to edit'+(f.typical_before!=null?', against '+n1(f.typical_before)+' h on your other similar jobs':'')+'. '+(f.similar_jobs>1?'It\u2019s now one of your <b>'+f.similar_jobs+' past jobs like this</b>, and the typical edit is '+n1(f.typical_now)+' h a video.':'It\u2019s your <b>first finished job like this</b>, so similar briefs now plan '+n1(f.typical_now)+' h a video instead of the '+n1(startHours())+' h starting estimate.')+'</p><p class="note">Every similar brief that arrives after '+lab(f.end)+' uses this job automatically, on top of the jobs QwenWork picks. More similar jobs also means a smaller safety margin.</p>'
   :'<p class="note">Saved. This job isn’t a standard promo or reel, so it won’t change automatic estimates.</p>';
  return step('✓','Finished',  '<p>'+t+'</p>'+body+finishExtras(d))}
 var today=new Date(),iso=today.getFullYear()+'-'+String(today.getMonth()+1).padStart(2,'0')+'-'+String(today.getDate()).padStart(2,'0');
 return step(2,'Mark it finished','<p class="note">When the job is done, enter the hours it really took. BidPilot adds it to your past jobs, so the next similar brief is estimated from what actually happened.</p>'
  +'<div class="row" style="margin-top:0;align-items:flex-end;gap:12px;flex-wrap:wrap"><label class="field">Hours it took<input id="fin-h" type="number" min="0.5" step="0.5"'+(d.est&&d.est.need?' placeholder="Planned '+n1(d.est.need)+' h"':'')+'></label>'
  +'<label class="field">Finished on<input id="fin-d" type="date" max="'+iso+'" value="'+iso+'"></label>'
  +'<button class="btn pri" data-act="markFinished"'+(S.busy?' disabled':'')+'>Mark finished</button></div>'+finishOptions())}
function statusCard(kind,title,text,extra){return '<section class="stcard '+kind+'"><b>'+title+'</b><span>'+text+'</span>'+(extra||'')+'</section>'}
function holdPreview(d){
 var ph=d.v&&d.v.pending_hold;
 if(!ph)return '<p class="note">The hours go on your calendar and '+esc(d.client)+' sees the booking confirmed.</p>';
 if(!ph.fits||!ph.weeks.length)return '<div class="stcard bad"><b>This no longer fits your calendar</b><span>Something else was booked since they picked. Open the calendar to free up time before you confirm.</span></div>';
 var m={},ix=[],tot=0;ph.weeks.forEach(function(w){m[w.week]=(m[w.week]||0)+w.hours;tot+=w.hours});
 WEEKS.forEach(function(w,i){if(m[w.week])ix.push(i)});
 return '<p class="note">Confirming sets aside '+n1(tot)+' h across '+ix.length+' week'+(ix.length===1?'':'s')+'. Until then the hours show dashed on your calendar and nothing is held.</p>'+chart(ix,{prev:m,skip:d.id,plabel:'This booking'})+legend(true,'This booking')}
function removedAt(d){var s=(d.raw.steps||[]).filter(function(x){return x.step_key==='release_booking'});return s.length?when(s[s.length-1].finished_at||s[s.length-1].started_at):''}
function jobHours(id){var t=0;((ST.capacity&&ST.capacity.jobs)||[]).forEach(function(j){if(j.deal_id===id)t+=j.hours});return t}
function releaseConfirm(id){var d=DEALS[id];if(!(S.confirm&&S.confirm.kind==='release'&&S.confirm.deal===id))return '';
 return '<div class="confirm"><b>Remove '+esc(d?d.client:'this job')+' from your calendar?</b><p class="note" style="margin:4px 0 8px">This frees '+n1(jobHours(id))+' h and removes the deal from your dashboard. The client isn’t told, so let them know yourself. Open estimates are re-run on the freed time.</p><div class="row" style="margin-top:0"><button class="btn danger" data-act="doRelease" data-id="'+id+'">Yes, remove it</button><button class="btn" data-act="cancel">Cancel</button></div></div>'}
function rejectRow(d){return '<div class="orrow"><span class="note">Or reject it. Nothing is sent to the client.</span><button class="btn danger sm" data-act="reject">Reject</button></div>'
 +(S.confirm&&S.confirm.deal===d.id?'<div class="confirm"><b>Reject this deal?</b><p class="note" style="margin:4px 0 8px">Nothing is sent to the client. The deal moves to Closed and keeps its history.</p><div class="row" style="margin-top:0"><button class="btn pri" data-act="doReject">Yes, reject</button><button class="btn" data-act="cancel">Cancel</button></div></div>':'')}
function dealView(d){
 if(!d)return '<div class="main"><section class="panel"><h3>No deals yet</h3><p>New Hashmeta inquiries appear here after QwenWork claims them.</p></section></div>';
 if((d.phase==='counter'||d.phase==='review')&&d.v)return counterView(d);
 var h='<div class="main"><div class="head"><div><h1>'+esc(d.client)+'</h1></div></div>'+wantsCard(d),tail=coll('cbrief','Brief',briefHtml(d))+coll('hist','History',histHtml(d))+'</div>';
 if(d.phase!=='booked'&&d.raw&&d.raw.finished&&(ST.hashmeta||ST.thankyou))h+=finishedStep(d);
 var v=d.v,picked=v&&v.accepted_option&&v.accepted_option.terms;
 if(d.phase==='estimate'){var form=estimateForm(d);return h+whyLine(whyUnpriced(d))+liveEstimatePanel(d)+form+tail}
 if(d.phase==='nofit')return h+(d.est&&d.ask?gaps(d):'')
  +statusCard('bad','Nothing fits as asked','No option fits your calendar and your prices before '+(d.ask?lab(d.ask.by):'the deadline')+'.')
  +step(1,'Free up time or change the brief','<p class="note">Move or remove blocks on your calendar, or agree a smaller job or a later date with the client.</p><div class="row" style="margin-top:0"><button class="btn" data-act="tab" data-tab="calendar">Open the calendar</button></div>')
  +step(2,'Re-run the estimate','<p class="note">The engine checks again with your calendar as it is now.</p><div class="row" style="margin-top:0"><button class="btn pri" data-act="rerun"'+(S.busy?' disabled':'')+'>Re-run the estimate</button></div>'+rejectRow(d))+tail;
 if(d.phase==='sent'&&picked)return h+(d.est&&d.ask?gaps(d):'')
  +statusCard('picked',esc(d.client)+' picked an option','They chose '+esc(optLabel(picked))+'. Booking only becomes final when you confirm it.')
  +step(1,'Check what they picked',offeredCards(d))
  +step(2,'Confirm the booking',holdPreview(d)+'<div class="row" style="margin-top:0"><button class="btn pri" data-act="confirmBooking"'+(S.busy?' disabled':'')+'>Confirm booking</button></div>')
  +coll('plink','Proposal link',linkRow(d))+tail;
 if(d.phase==='sent')return h+(d.est&&d.ask?gaps(d):'')
  +statusCard('wait','Waiting on '+esc(d.client),'You sent the proposal on '+esc(approvalAt(d,'approve')||d.rcv)+'. They haven’t picked an option yet.','<div class="slink">'+mailSent(d)+linkRow(d)+'</div>')
  +step(1,'What you offered',offeredCards(d))+tail;
 if(d.phase==='booked')return h
  +statusCard('ok','Booked','You confirmed this on '+esc(approvalAt(d,'confirm_booking'))+'. The hours are set aside on your calendar.','<div class="row" style="margin-top:2px"><button class="btn" data-act="tab" data-tab="calendar">Open on the calendar</button><button class="btn danger" data-act="askRelease" data-id="'+d.id+'">Remove from calendar</button></div>'+releaseConfirm(d.id))
  +(picked?step(1,'What they booked',offeredCards(d,true)).replace('<i aria-hidden="true">1</i>','<i aria-hidden="true">✓</i>'):'')
  +finishedStep(d)
  +coll('plink','Proposal link',linkRow(d))+tail;
 if(d.phase==='removed')return h+statusCard('closed','Removed from your calendar','You removed this job on '+esc(removedAt(d))+'. Its hours are free again. '+esc(d.client)+' wasn’t told, so let them know yourself.')+tail;
 return h+(d.est&&d.ask?gaps(d).replace('panel gapcard','panel gapcard dim'):'')
  +statusCard('closed','Rejected','You rejected this on '+esc(approvalAt(d,'reject')||d.rcv)+'. Nothing was sent to the client. It stays here for history and no longer counts in your queue.')+tail}

/* ---------- calendar ---------- */
function chart(idxs,o){
 var base=hoursSetting(),scale=base,rowsD=[],PD=pendings(o.skip);
 idxs.forEach(function(i){var w=WEEKS[i];if(!w)return;var bk=0;JOBS.forEach(function(j){bk+=j.h[w.week]||0});var pn=0;PD.forEach(function(q){pn+=q.h[w.week]||0});var p=(o.prev&&o.prev[w.week])||0;rowsD.push({i:i,w:w,bk:bk,p:p,pn:pn});if(bk+pn+p>scale)scale=bk+pn+p});
 var pc=function(v){return (v/scale*100)+'%'},h='<div class="hbars">';
 rowsD.forEach(function(r){
  var blocked=blocksFor(r.w.week).reduce(function(t,b){return t+b.hours},0),cap=Math.max(0,r.w.budget_hours),segs='',x=0,tot=r.bk+r.pn+r.p,over=tot-cap,hi=S.hi&&S.hi.weeks.indexOf(r.w.week)>-1;
  if(blocked>0){var why=blocksFor(r.w.week)[0];segs+='<div class="segb" style="left:'+pc(Math.max(0,base-blocked))+';width:'+pc(blocked)+'">'+(blocked/scale>0.14?esc(why.reason)+' '+n1(blocked)+' h':'')+'</div>'}
  JOBS.forEach(function(j){var v=j.h[r.w.week]||0;if(!v)return;segs+='<div class="seg'+j.c+'" style="left:'+pc(x)+';width:'+pc(v)+'" title="'+esc(j.client)+'">'+(v/scale>0.17?esc(j.client.split(' ')[0])+' '+n1(v)+' h':'')+'</div>';x+=v});
  PD.forEach(function(q){var v=q.h[r.w.week]||0;if(!v)return;segs+='<div class="segpend" style="left:'+pc(x)+';width:'+pc(v)+'" title="'+esc(q.client)+', picked, not confirmed">'+(v/scale>0.17?esc(q.client.split(' ')[0])+' '+n1(v)+' h':'')+'</div>';x+=v});
  if(r.p){segs+='<div class="segp" style="left:'+pc(x)+';width:'+pc(r.p)+'">'+(r.p/scale>0.15?(o.plabel||'This option')+' '+n1(r.p)+' h':'')+'</div>';x+=r.p}
  if(over>0.05)segs+='<div class="ov" style="left:'+pc(cap)+';width:'+pc(over)+'"></div>';
  segs+='<div class="capl" style="left:'+pc(cap)+'"></div>';
  var m=monday(r.w.week);
  h+='<div class="hrow'+(hi?' hi':'')+'"><div class="hl"><b>'+lab(m)+'</b><span>to '+lab(addDays(m,6))+'</span></div><div class="hbar'+(over>0.05?' isover':'')+'">'+segs+'</div><div class="hr">'+(over>0.05?'<span class="over">Over by '+n1(over)+' h</span><span class="note">'+n1(tot)+' h booked, '+n1(cap)+' h available</span>':(r.pn&&!r.p?'<span>'+n1(liveFree(r.w))+' h free</span><span class="note">'+n1(cap-tot)+' h if you confirm</span>':'<span>'+n1(cap-tot)+' h '+(r.p?'left':'free')+'</span>'))+(o.dl&&o.dl[r.w.week]?'<span class="due">Due '+o.dl[r.w.week]+'</span>':'')+'</div></div>'});
 return h+'</div>'}
function legend(extra,label){return '<div class="legend">'+JOBS.map(function(j){return '<span><i class="seg'+j.c+'"></i>'+esc(j.client)+'</span>'}).join('')+(pendings().length&&!label?'<span><i class="segpend"></i>Picked, not confirmed</span>':'')+'<span><i class="segb"></i>Blocked</span>'+(extra?'<span><i class="segp"></i>'+(label||'This option')+'</span>':'')+'</div>'}
function pendings(skip){var out=[];ORDER.forEach(function(k){var d=DEALS[k],ph=d&&d.v&&d.v.pending_hold;if(!ph||!ph.weeks.length||k===skip||d.phase!=='sent')return;var h={};ph.weeks.forEach(function(w){h[w.week]=(h[w.week]||0)+w.hours});out.push({id:k,client:d.client,h:h})});return out}
function windowIdx(){var start=Math.max(0,Math.min(WEEKS.length-6,weekIdx()+S.win)),out=[];for(var i=start;i<start+6&&i<WEEKS.length;i++)out.push(i);return out}
function calView(){
 var idxs=windowIdx(),aff=ORDER.map(function(k){return DEALS[k]}).filter(function(d){return d.stale});
 if(!idxs.length)return '<div class="main"><section class="panel"><h3>Studio calendar</h3><p>No calendar weeks yet.</p></section></div>';
 var first=monday(WEEKS[idxs[0]].week),last=addDays(monday(WEEKS[idxs[idxs.length-1]].week),6);
 var h='<div class="main"><div class="head"><div><h1>Studio calendar</h1><p class="meta">Booked hours per job, per week. BidPilot plans in hours, so there are no invented time slots.</p></div><div class="row" style="margin:0"><button class="btn sm" data-act="win" data-d="-1" aria-label="Previous week">‹</button><button class="btn sm" data-act="win" data-d="0">Today</button><button class="btn sm" data-act="win" data-d="1" aria-label="Next week">›</button></div></div>';
 h+='<div class="cal"><div style="display:grid;gap:16px;min-width:0"><section class="panel"><h3><span>'+lab(first)+' to '+lab(last)+'</span><span>Working hours: '+n1(hoursSetting()).replace('.0','')+' h a week</span></h3><p class="note" style="margin-bottom:8px">Each bar is one week of your working hours. Coloured blocks are booked jobs, dashed ones are options a client picked that you haven’t confirmed yet, hatched is time you blocked, and the empty part is free. The dashed line is your capacity for the week, and red stripes are hours over it.</p>'+chart(idxs,{})+legend(false)+'</section>';
 h+='<section class="panel tw"><h3>Hours per job</h3><table><thead><tr><th>Job</th>'+idxs.map(function(i){return '<th class="n">'+lab(monday(WEEKS[i].week))+'</th>'}).join('')+'</tr></thead><tbody>';
 JOBS.forEach(function(j){var dl=DEALS[j.deal];h+='<tr><th scope="row" style="color:var(--ink)">'+(dl?'<button class="link" data-act="open" data-id="'+j.deal+'">'+esc(j.client)+'</button>':esc(j.client))+'<div class="note" style="font-weight:400">'+esc(dl?dl.title.replace(j.client+', ',''):'Booked job')+' · <button class="link danger-link" data-act="askRelease" data-id="'+j.deal+'">Remove</button></div></th>'+idxs.map(function(i){var w=WEEKS[i].week,v=j.h[w],hi=S.hi&&S.hi.weeks.indexOf(w)>-1&&v;return '<td class="n'+(hi?' hi':'')+'">'+(v?n1(v):'–')+'</td>'}).join('')+'</tr>'});
 pendings().forEach(function(q){h+='<tr><th scope="row" style="color:var(--ink)"><button class="link" data-act="open" data-id="'+q.id+'">'+esc(q.client)+'</button><div class="note" style="font-weight:400">Picked, not confirmed</div></th>'+idxs.map(function(i){var v=q.h[WEEKS[i].week];return '<td class="n">'+(v?n1(v):'–')+'</td>'}).join('')+'</tr>'});
 h+='<tr><th scope="row">Blocked</th>'+idxs.map(function(i){var b=blocksFor(WEEKS[i].week).reduce(function(t,x){return t+x.hours},0);return '<td class="n">'+(b?n1(b):'–')+'</td>'}).join('')+'</tr><tr><th scope="row">Free</th>'+idxs.map(function(i){return '<td class="n"><b>'+n1(liveFree(WEEKS[i]))+'</b></td>'}).join('')+'</tr></tbody></table>'+(S.confirm&&S.confirm.kind==='release'?releaseConfirm(S.confirm.deal):'')+'</section></div>';
 var bl=(ST.capacity&&ST.capacity.blocks)||[];
 h+='<div class="side"><section class="panel"><h3>Working hours</h3><label class="field">Hours a week<input id="hrs" type="number" min="1" max="80" value="'+hoursSetting()+'"></label><div class="row"><button class="btn sm pri" data-act="saveHrs">Save</button></div></section>';
 h+='<section class="panel"><h3>Block time</h3><div style="display:grid;gap:10px"><label class="field">Week<select id="bw">'+idxs.map(function(i){return '<option value="'+WEEKS[i].week+'">Week of '+lab(monday(WEEKS[i].week))+'</option>'}).join('')+'</select></label><label class="field">Hours<input id="bh" type="number" min="1" max="80" value="8"></label><label class="field">Reason<select id="br"><option>Leave</option><option>Admin</option><option>Outside booking</option></select></label></div><div class="row"><button class="btn sm pri" data-act="addBlock">Block it</button></div>';
 h+='<ul class="tl" style="margin-top:12px">'+bl.map(function(b){return '<li style="grid-template-columns:1fr auto;align-items:center"><span>'+esc(b.reason)+', '+n1(b.hours)+' h, week of '+lab(monday(b.week))+'</span><button class="link" data-act="delBlock" data-id="'+esc(b.id)+'">Remove</button></li>'}).join('')+'</ul></section>';
 h+='<section class="panel"><h3>Proposals affected</h3>'+(aff.length?'<ul class="tl">'+aff.map(function(d){return '<li style="grid-template-columns:1fr"><span><button class="link" data-act="open" data-id="'+d.id+'">'+esc(d.client)+'</button> needs a fresh estimate.</span></li>'}).join('')+'</ul>':'<p class="note">Every open proposal still fits the calendar as it is now.</p>')+'</section></div></div></div>';
 return h}
function sheet(){
 if(!S.prev)return '';
 var d=DEALS[S.prev.deal],o=d.opts.filter(function(x){return x.id===S.prev.opt})[0],pv=S.prev.data;
 if(!o)return '';
 if(!pv)return '<aside class="sheet" role="dialog" aria-label="Preview on calendar"><div class="head"><div><h2 style="font-size:18px;font-weight:600">Preview: '+esc(o.name)+'</h2><p class="meta">Working it out…</p></div><button class="btn sm" data-act="closePrev">Close</button></div></aside>';
 var rows={},dl={},idxs=[];(pv.weeks||[]).forEach(function(w){rows[w.week]=Math.max(0,w.before-w.after)});
 var bys=(o.terms.phases&&o.terms.phases.length?o.terms.phases.map(function(p){return p.deadline}):[o.terms.deadline]);
 WEEKS.forEach(function(w,i){bys.forEach(function(b){if(monday(w.week)<=b&&b<=addDays(monday(w.week),6))dl[w.week]=lab(b)})});
 var keys=Object.keys(rows);WEEKS.forEach(function(w,i){if(keys.indexOf(w.week)>-1||(i>=weekIdx()&&idxs.length<6))idxs.push(i)});idxs=idxs.slice(0,6);
 var fits=pv.ok!==false&&pv.fits!==false;
 var tbl='<table><thead><tr><th>Week</th><th class="n">Booked</th><th class="n">This option</th><th class="n">Free after</th></tr></thead><tbody>';
 idxs.forEach(function(i){var w=WEEKS[i],b=0;JOBS.forEach(function(j){b+=j.h[w.week]||0});var p=rows[w.week]||0;tbl+='<tr><td>'+lab(monday(w.week))+'</td><td class="n">'+n1(b)+'</td><td class="n">'+(p?n1(p):'–')+'</td><td class="n">'+n1(Math.max(0,w.budget_hours)-b-p)+'</td></tr>'});
 tbl+='</tbody></table>';
 var conflicts=(pv.affected||[]).map(function(a){return a.client}).join(', ');
 return '<aside class="sheet" role="dialog" aria-label="Preview on calendar"><div class="head"><div><h2 style="font-size:18px;font-weight:600">Preview: '+esc(o.name)+'</h2><p class="meta">'+esc(o.desc)+', '+money(o.price)+'</p></div><button class="btn sm" data-act="closePrev" aria-label="Close preview">Close</button></div>'
 +(fits?'<div class="okline"><span>✓</span><span><b>Fits.</b> '+(o.left!=null?n1(o.left)+' h will still be free before '+lab(o.by)+'.':'It fits your calendar.')+'</span></div>':'<div class="warn" style="display:block"><div><b>Doesn’t fit.</b> <span>'+esc(pv.error||('Short by '+n1(o.short)+' h before '+lab(o.by)+'.'))+'</span></div></div>')
 +(conflicts?'<p class="note">Booking this would stop other proposals fitting: '+esc(conflicts)+'.</p>':'')
 +chart(idxs,{prev:rows,dl:dl})+legend(true)+'<div class="tw">'+tbl+'</div><p class="note">Preview only. Nothing is added to your calendar, and hours promised to other clients are not touched.</p><div class="row" style="margin-top:0"><button class="btn" data-act="tab" data-tab="calendar">Open the full calendar</button></div></aside>'}

/* ---------- studio tools ---------- */
function toolsView(){
 if(S.sub==='rates')return ratesView();
 if(S.sub==='portfolio')return portfolioView();
 if(S.sub==='demo')return demoView();
 if(S.sub==='log')return logView();
 if(S.sub==='remove')return removeView();
 var G=[['Your work',[['portfolio','grid','Portfolio library','The work you show clients. Filter by format, see what buyers can view.','Restyled'],['rates','tag','Production estimates','Your rate card, starting hours and pricing rules. Every brief is priced from them.','Restyled']]],
  ['Clients',[['proposals','doc','Proposals and amendments','Every proposal sent, what the client picked, and change requests.','Unchanged'],['inquiry','chat','Buyer inquiry','The client chat and brief card, as clients see it.','Unchanged'],['seedmei','doc','Add Juniper Cafe deal','Mei Lim\'s brief from your last full Ctrl+. run, priced today and ready for review.','New'],['seedorchard','doc','Add Orchard Fitness booked job','A booked job from late November, ready for you to mark finished and show BidPilot learning from it.','New']]],
  ['System',[['log','list','Run log','Every agent step with the latest first, for when you need the detail.','New'],['remove','list','Remove deals','Pick any deals and delete them for good, several at once.','New']]]];
 return '<div class="main"><div class="head"><div><h1>Studio tools</h1><p class="meta">Everything that is not a deal or the calendar.</p></div></div>'+G.map(function(g){return '<section class="tgroup"><h2>'+g[0]+'</h2><div class="tgrid">'+g[1].map(function(t){return '<button class="tool" data-act="tool" data-tool="'+t[0]+'"><span class="ico">'+IC[t[1]]+'</span><b>'+t[2]+'</b><span class="ds">'+t[3]+'</span><span class="ft"><span class="chip'+(t[4]==='Unchanged'?'':' info')+'">'+t[4]+'</span><span class="go">Open ›</span></span></button>'}).join('')+'</div></section>'}).join('')+'</div>'}
function removeView(){
 var R=S.rm||(S.rm={ids:{},confirm:false}),ds=(ST.deals||[]).slice().sort(function(a,b){return (b.created_at||0)-(a.created_at||0)});
 Object.keys(R.ids).forEach(function(k){if(!ds.some(function(d){return d.deal_id===k}))delete R.ids[k]});
 var n=Object.keys(R.ids).length,all=ds.length&&n===ds.length;
 var rows=ds.map(function(d){var when=d.created_at?new Date(d.created_at*1000).toLocaleString('en-SG',{day:'numeric',month:'short',hour:'numeric',minute:'2-digit'}):'';
  return '<tr><td><input type="checkbox" data-act="rmTick" data-id="'+esc(d.deal_id)+'"'+(R.ids[d.deal_id]?' checked':'')+' aria-label="Select '+esc(d.client||'deal')+'"></td><th scope="row" style="color:var(--ink)">'+esc(d.client||'Unnamed deal')+'</th><td>'+esc(d.phase_label||d.status||'')+'</td><td>'+esc(when)+'</td></tr>'}).join('');
 var act=R.confirm?'<div class="row" style="align-items:center;gap:10px"><b>Remove '+n+' deal'+(n===1?'':'s')+' for good?</b><button class="btn sm danger" data-act="rmGo">Yes, remove</button><button class="btn sm" data-act="rmCancel">Cancel</button></div>'
  :'<div class="row"><button class="btn danger" data-act="rmAsk"'+(n?'':' disabled')+'>Remove selected ('+n+')</button></div>';
 return '<div class="main">'+crumb('Remove deals')+'<div class="head"><div><h1>Remove deals</h1><p class="meta">Each removed deal goes with its proposals, chats and calendar hours. This can\'t be undone.</p></div><button class="btn sm" data-act="rmBackup">Download a backup first</button></div>'
  +(ds.length?'<section class="panel tw"><table><thead><tr><th><input type="checkbox" data-act="rmAll"'+(all?' checked':'')+' aria-label="Select all deals"></th><th>Client</th><th>Stage</th><th>Added</th></tr></thead><tbody>'+rows+'</tbody></table>'+act+'</section>'
  :'<section class="panel"><p>No deals to remove.</p></section>')+'</div>'}
function crumb(t){return '<div class="crumb"><button class="link" data-act="tab" data-tab="tools">Studio tools</button> › '+t+'</div>'}
function ratesView(){
 var C=ST.rate_card||{rates:[],rules:[]},L=C.learned_video;
 function line(kind,r,val,step){return '<tr><th scope="row" style="color:var(--ink)">'+esc(r.name)+'<div class="note" style="font-weight:400">'+esc(r.unit)+'</div></th><td class="n"><input class="qty" id="'+kind+'-'+r.id+'" type="number" min="0" step="'+step+'" value="'+val+'" aria-label="'+esc(r.name)+'"></td></tr>'}
 var rates=C.rates.map(function(r){return line('rc',r,r.price_sgd,10)}).join('');
 var rules=C.rules.map(function(r){return line('rr',r,r.value,1)}).join('');
 var hrs=(C.hours||[]).map(function(r){return line('rh',r,r.value,0.5)}).join('');
 var learned=L?'<p class="note" style="margin-top:10px">Your past jobs currently put a finished promo video at <b>S$'+esc(String(Math.round(L.price_sgd)))+'</b> (from '+L.jobs+' similar jobs). That learned price is used for standard promos; the S$ per video above is the starting price for a creator with no past jobs yet.</p>':'<p class="note" style="margin-top:10px">No similar past jobs yet, so the per-video price above is used as it is. As jobs are marked finished, BidPilot learns your real price from them.</p>';
 return '<div class="main"><div class="head"><div><h1>Production estimates</h1><p class="meta">Your rate card and starting hours. BidPilot prices every brief from these, your past jobs and your calendar.</p></div><button class="btn sm" data-act="tab" data-tab="tools">Back to Studio tools</button></div>'
 +'<section class="panel tw"><h3><span>Rate card</span></h3><table><thead><tr><th>Item</th><th class="n">Price (S$)</th></tr></thead><tbody>'+rates+'</tbody></table>'+learned
 +'<h3 style="margin-top:18px"><span>Starting hours</span></h3><p class="note">How long each part takes before BidPilot has your own past jobs to learn from.</p><table><thead><tr><th>Work</th><th class="n">Hours</th></tr></thead><tbody>'+hrs+'</tbody></table>'
 +'<h3 style="margin-top:18px"><span>Pricing rules</span></h3><table><thead><tr><th>Rule</th><th class="n">Value</th></tr></thead><tbody>'+rules+'</tbody></table>'
 +'<p class="note" style="margin-top:10px">Working hours per week are set on the Calendar. Jobs with custom animation or interviews still ask for your own estimate.</p>'
 +'<div class="row"><button class="btn pri" data-act="saveRates">Save rate card</button></div><p class="note" style="margin-top:8px">Changes apply to new estimates. Proposals you have already sent keep their price.</p></section></div>'}
function portfolioView(){
 var f=S.pf||'all',items=(ST.portfolio||[]).map(function(i,k){var fmt=FMTCHIP[i.format]||(i.format?String(i.format).replace(/_/g,' '):'Other');var size=(i.deliverables?i.deliverables+' video'+(i.deliverables===1?'':'s'):'')+(i.shoot_days!=null?(i.shoot_days?', '+i.shoot_days+' shoot day'+(i.shoot_days===1?'':'s'):', edit only'):'');return {t:i.title,fmt:fmt,b:'b'+((k%3)+1),size:size,vis:i.shared?'Buyers can see':'Private',id:i.id,shared:i.shared}});
 var fmts=[];items.forEach(function(i){if(fmts.indexOf(i.fmt)<0)fmts.push(i.fmt)});
 var buyers=items.filter(function(i){return i.shared}).length;
 var shown=items.filter(function(i){return f==='all'||(f==='buyers'&&i.shared)||(f===i.fmt)});
 var chips=[['all','All ('+items.length+')']].concat(fmts.map(function(x){return [x,x]})).concat([['buyers','Buyers can see ('+buyers+')']]).map(function(c){return '<button class="fchip" data-act="pf" data-f="'+esc(c[0])+'" aria-pressed="'+(f===c[0])+'">'+esc(c[1])+'</button>'}).join('');
 return '<div class="main">'+crumb('Portfolio library')+'<div class="head"><div><h1>Portfolio library</h1><p class="meta">The work you can show clients. Similar work on a proposal is picked from here.</p></div><button class="btn pri" data-act="addWork">Add work</button></div><div class="fchips" role="group" aria-label="Filter">'+chips+'</div>'+(shown.length?'<div class="pgrid">'+shown.map(function(i){return '<article class="pcard"><button class="pt '+i.b+'" style="border:0;width:100%" data-act="play" data-id="'+esc(i.id)+'"'+(i.shared?'':' disabled')+'>'+(i.shared?'▶ Play':'Private')+'</button><div class="pb"><b>'+esc(i.t)+'</b><div class="fchips"><span class="chip">'+esc(i.fmt)+'</span>'+(i.size?'<span class="chip">'+esc(i.size)+'</span>':'')+'<span class="chip '+(i.shared?'ok':'')+'">'+i.vis+'</span></div></div></article>'}).join('')+'</div>':'<section class="panel"><p>Nothing in this category yet.</p></section>')+'</div>'}
function demoView(){
 var fx=FIXTURES.map(function(f,i){return '<button class="btn sm" onclick="importFixture('+i+')">'+esc(f.label)+'</button>'}).join('');
 var inbox=(ST.inbox||[]).map(function(i){return '<li style="grid-template-columns:1fr"><span><b>'+(i.claimed?'Claimed':'Unclaimed')+'</b> '+esc(i.source_id)+': '+esc((i.fields||{}).name_business||'')+'</span></li>'}).join('');
 var caps=WEEKS.map(function(w){return '<tr><td>'+lab(monday(w.week))+'</td><td class="n">'+n1(w.working_hours)+'</td><td class="n">'+n1(w.budget_hours)+'</td><td class="n">'+n1(w.allocated_hours)+'</td><td class="n">'+n1(liveFree(w))+'</td></tr>'}).join('');
 return '<div class="main">'+crumb('Demo tools')+'<div class="head"><div><h1>Demo tools</h1><p class="meta">Sample data controls. They are kept off the deal views.</p></div></div>'
 +'<section class="panel"><h3>Load a sample inquiry</h3><div class="row" style="margin-top:0">'+fx+'</div><p class="note" id="intake-msg" role="status"></p></section>'
 +'<section class="panel"><h3>Import a run</h3><label class="field">Run JSON<textarea id="run-json"></textarea></label><div class="row"><button class="btn sm" data-act="importRun">Import run</button></div><p class="note" id="run-status" role="status"></p></section>'
 +'<section class="panel"><h3>Reset sample data</h3><label class="field">Type RESET SAMPLE DATA<input id="reset-confirm"></label><div class="row"><button class="btn sm danger" data-act="resetSample">Reset sample data</button></div><p class="note" id="reset-status" role="status"></p></section>'
 +'<section class="panel"><h3>Inbound inbox</h3><ul class="tl">'+(inbox||'<li>No inquiries yet.</li>')+'</ul></section>'
 +'<section class="panel tw"><h3>Planning capacity</h3><table><thead><tr><th>Week</th><th class="n">Working</th><th class="n">Available</th><th class="n">Booked</th><th class="n">Free</th></tr></thead><tbody>'+caps+'</tbody></table></section></div>'}
function logView(){
 var all=[];ORDER.forEach(function(k){var d=DEALS[k];d.raw.steps.forEach(function(s){all.push({d:d,s:s})})});
 all.sort(function(a,b){return (b.s.finished_at||b.s.started_at||0)-(a.s.finished_at||a.s.started_at||0)});
 return '<div class="main">'+crumb('Run log')+'<div class="head"><div><h1>Run log</h1><p class="meta">Every agent step, latest first.</p></div></div><section class="panel"><ul class="tl">'+all.slice(0,200).map(function(x){var l=stepLine(x.s);return '<li><time>'+esc(l[0])+'</time><span><b>'+esc(x.d.client)+': '+esc(l[1])+'</b>'+(l[2]?'<br><span class="note">'+esc(l[2])+'</span>':'')+'</span></li>'}).join('')+'</ul></section></div>'}
function proposalSheet(){return ''}

/* ---------- render ---------- */
function render(){
 if(!ST){document.getElementById('app').innerHTML='<p class="note" style="padding:20px 0">Loading deals…</p>';return}
 var y=window.scrollY,d=DEALS[S.deal],rl=document.querySelector('.rail'),mn=document.querySelector('.shell.split>.main'),rs=rl?rl.scrollTop:0,ms=mn?mn.scrollTop:0;
 if(S.resetMain){ms=0;S.resetMain=false}
 var fa=document.activeElement,fid=fa&&fa.id&&fa.matches&&fa.matches('textarea,input,select')?fa.id:null,fs=null,fe=null;
 try{if(fid){fs=fa.selectionStart;fe=fa.selectionEnd}}catch(x){}
 document.body.classList.toggle('split',S.tab==='deals');
 var tab=function(id,t){return '<button class="tab" data-act="tab" data-tab="'+id+'"'+(S.tab===id?' aria-current="page"':'')+'>'+t+'</button>'};
 var h='<header class="top"><span class="logo"><i></i>BidPilot<small>for Alex Tan Productions</small></span><nav class="tabs" aria-label="Sections">'+tab('deals','Deals')+tab('calendar','Calendar')+tab('tools','Studio tools')+'</nav><span class="sp"></span>'+irSwitch()+'<button class="btn sm railbtn" data-act="rail">Deals</button></header>';
 var main=S.tab==='deals'?dealView(d):S.tab==='calendar'?calView():toolsView();
 h+='<div class="shell'+(S.tab==='deals'?' split':' wide')+'">'+(S.tab==='deals'?rail():'')+main+'</div>'+sheet()+(S.toast?'<div class="toast" role="status">'+esc(S.toast)+'</div>':'');
 document.getElementById('app').innerHTML=h;window.scrollTo(0,y);
 rl=document.querySelector('.rail');mn=document.querySelector('.shell.split>.main');if(rl)rl.scrollTop=rs;if(mn)mn.scrollTop=ms;
 if(fid){var nf=document.getElementById(fid);if(nf){try{nf.focus({preventScroll:true});if(fs!=null)nf.setSelectionRange(fs,fe)}catch(x){}}}
 var cd=rl&&rl.querySelector('.card-deal[aria-current]');if(cd&&S.revealRail){cd.scrollIntoView({block:'nearest'});S.revealRail=false}}
function topPane(){var m=document.querySelector('.shell.split>.main');if(m)m.scrollTop=0;else window.scrollTo(0,0)}
function say(t){S.toast=t;render();clearTimeout(say.t);say.t=setTimeout(function(){S.toast='';render()},Math.max(3600,String(t).length*70))}
function go(h){if(location.hash==='#'+h)parse();else location.hash=h}
function parse(){var h=location.hash.slice(1);
 if(h==='price-list'){S.tab='tools';S.sub='rates'}
 else if(h==='portfolio-library'){S.tab='tools';S.sub='portfolio'}
 else if(h==='demo-tools'){S.tab='tools';S.sub='demo'}
 else if(h==='remove-deals'){S.tab='tools';S.sub='remove'}
 else if(h==='run-log'){S.tab='tools';S.sub='log'}
 else if(h==='calendar'||h==='tools'){S.tab=h;S.sub=null}
 else{S.tab='deals';if(h.indexOf('deal-')===0)S.deal=h.slice(5)}
 S.rail=false;S.prev=null;S.confirm=null;S.notes=false;S.resetMain=true;S.revealRail=true;render();if(S.tab!=='deals'||window.matchMedia('(max-width:900px)').matches)window.scrollTo(0,0)}
window.addEventListener('hashchange',parse);

/* ---------- actions ---------- */
function cur(){return DEALS[S.deal]}
function rerunNote(r){var n=r&&r.rerun||0;return n?' '+n+' estimate'+(n===1?' was':'s were')+' re-run on your new calendar.':''}
function liveDraft(d){var t=document.getElementById('draft');if(t)S.drafts[d.id]=t.value;return draftText(d)}
/* The calendar may have moved since this estimate was shown. Re-run it first
   and let the founder look at the fresh options; their draft text is kept. */
async function freshen(d,force){
 var f=await api('/api/refresh-estimate',{version_id:d.v.version_id,force:!!force});
 if(!f.ok||!f.rerun)return false;
 delete S.tick[d.id];delete S.check[d.id];S.confirm=null;
 await refreshState(false);S.busy=false;render();topPane();
 say('Your calendar changed, so I re-ran the estimate. Check the updated options, then press Approve and send again.');
 return true}
async function approveFlow(d){
 var text=liveDraft(d);S.busy=true;render();
 if(await freshen(d))return;
 var vid=d.v.version_id;
 if(text!==d.v.draft){var r=await api('/api/draft',{version_id:vid,body:text});if(!r.ok){S.busy=false;say('Not sent. '+(r.message||'The draft could not be saved.'));return}vid=r.version_id}
 var ids=ticked(d).map(function(o){return o.id});
 var c=await api('/api/check',{version_id:vid,option_ids:ids.length===d.opts.length?undefined:ids});
 await refreshState(false);d=DEALS[S.deal];
 S.busy=false;delete S.drafts[d.id];
 var vs=(c.result&&c.result.violations)||[];vs.forEach(function(x){x.message=x.message||c.message});
 S.check[d.id]=fromViolations(d,vs,!!c.ok);
 if(c.ok)await doApprove(d,{deal:d.id,kind:'approve',vid:vid,ids:ids})
 else{render();var k=S.check[d.id];say('Not sent. '+(k.safe.ok?(k.price.msg||c.message||'The check did not pass.'):k.safe.msg.replace('Blocked: ','')+'.'))}}
async function doApprove(d,cf){
 cf=cf||S.confirm;var ids=cf.ids.length===d.opts.length?undefined:cf.ids,mail=canEmail(d)?mailText(d):null,r;S.busy=true;render();
 if(mail){
  if(!mailOf(d).to){var rc=await api('/api/recipient',{deal_id:d.id,email:mailTo(d)});if(!rc.ok){S.busy=false;S.confirm=null;render();say('Not sent. '+(rc.message||'The email address was refused.'));return}}
  var rv=await api('/api/release-review',{version_id:cf.vid,option_ids:ids});
  r=rv.ok?await api('/api/approve-and-send',{version_id:cf.vid,option_ids:ids,reviewed_digest:rv.reviewed_digest,email_subject:mail.subject,email_body:mail.body}):rv;
  if(r.ok){S.busy=false;S.confirm=null;delete S.check[d.id];delete S.mail[d.id];await refreshState(false);topPane();
   say(r.email_status==='accepted'?'Proposal page created and emailed to '+mailOf(DEALS[d.id]||d).to+'.':r.email_status==='sending'||r.email_status==='queued'?'Proposal page created. Sending the email to '+mailOf(DEALS[d.id]||d).to+' now.':'Proposal page created, but the email didn’t go out. Copy the link or try the email again.');return}}
 else r=await api('/api/approve',{version_id:cf.vid,option_ids:ids});
 if(!r.ok&&(r.reasons||[]).indexOf('capacity_changed')>-1){S.confirm=null;d.v.version_id=cf.vid;if(await freshen(d,true))return}
 S.busy=false;S.confirm=null;delete S.check[d.id];
 await refreshState(false);topPane();
 say(r.ok?'Proposal page created.':'Not sent. '+(r.message||'Approve was refused.'))}
document.addEventListener('click',async function(e){
 var b=e.target.closest('[data-act]');if(!b)return;var a=b.dataset.act,d=cur(),v,r;
 switch(a){
  case 'tab':S.sub=null;if(b.dataset.tab!=='calendar')S.hi=null;go(b.dataset.tab==='deals'?'deal-'+S.deal:b.dataset.tab);break;
  case 'open':S.hi=null;go('deal-'+b.dataset.id);break;
  case 'rail':S.rail=!S.rail;render();break;
  case 'rmAsk':if(S.rm&&Object.keys(S.rm.ids).length){S.rm.confirm=true;render()}break;
  case 'rmCancel':if(S.rm){S.rm.confirm=false;render()}break;
  case 'rmGo':v=Object.keys((S.rm&&S.rm.ids)||{});if(!v.length)break;S.busy=true;
   r=await api('/api/remove-deals',{deal_ids:v,confirm:'REMOVE DEALS'});S.busy=false;
   if(r.ok){S.rm={ids:{},confirm:false};if(v.indexOf(S.deal)>=0)S.deal=null;await refreshState(false);say('Removed '+v.length+' deal'+(v.length===1?'':'s')+'.')}
   else{S.rm.confirm=false;render();say('Nothing was removed. '+(r.message||r.error||''))}break;
  case 'rmBackup':try{var bk=await fetch('/api/backup',{headers:{'X-Owner-Token':OWNER}});if(!bk.ok)throw 0;var bl=await bk.blob(),u=URL.createObjectURL(bl),ln=document.createElement('a');
   ln.href=u;ln.download=((bk.headers.get('Content-Disposition')||'').match(/filename="([^"]+)"/)||[0,'bidpilot-backup.db'])[1];document.body.appendChild(ln);ln.click();ln.remove();setTimeout(function(){URL.revokeObjectURL(u)},5000)}
   catch(e){say('Could not download the backup. Try again.')}break;
  case 'instant':v=!(ST&&ST.instant_replies&&ST.instant_replies.enabled);r=await api('/api/instant-replies',{on:v});
   if(r.ok){ST.instant_replies=r;render();say(v?'Demo mode on. Words from a saved run get their saved answer straight away.':'Demo mode off. Every reply comes from the live services.')}
   else say('Could not change Demo mode. '+(r.message||r.error||''));break;
   case 'toggle':S.open[b.dataset.key]=!S.open[b.dataset.key];render();break;
  case 'more':S.more[d.id]=true;render();break;
  case 'tick':break;
  case 'preview':S.prev={deal:d.id,opt:b.dataset.opt,data:null};render();
   r=await api('/api/capacity-preview',{version_id:d.v.version_id,option_id:b.dataset.opt});
   if(S.prev&&S.prev.opt===b.dataset.opt){S.prev.data=r.ok?r:{ok:false,fits:false,error:r.message||'This option no longer fits your calendar.',weeks:[]};render()}break;
  case 'closePrev':S.prev=null;render();break;
  case 'editDraft':v=document.getElementById('draft');if(v){v.focus();v.setSelectionRange(v.value.length,v.value.length)}break;
  case 'sim':S.sim[d.id]=(S.sim[d.id]||0)+1;render();break;
  case 'clean':S.drafts[d.id]=cleanDraft(d);delete S.check[d.id];render();break;
  case 'approve':
   if(d.phase==='info'){liveDraft(d);S.confirm={deal:d.id,kind:'approve'};render();break}
   approveFlow(d);break;
  case 'reject':S.confirm={deal:d.id,kind:'reject'};render();break;
  case 'askRelease':S.confirm={deal:b.dataset.id,kind:'release'};render();break;
  case 'doRelease':S.busy=true;r=await api('/api/calendar/release',{deal_id:b.dataset.id});S.busy=false;S.confirm=null;await refreshState(false);say(r.ok?'Removed from your calendar and your deals. The hours are free again.'+rerunNote(r):(r.message||'Not removed.'));break;
  case 'cancel':S.confirm=null;render();break;
  case 'retryMail':S.busy=true;r=await api('/api/retry-email',{version_id:b.dataset.vid});S.busy=false;await refreshState(false);say(r.ok?'Email sent.':'The email still didn’t go out. '+(r.error||''));break;
  case 'refplay':v=b.closest('.refclip').querySelector('video');if(v){v.currentTime=+b.dataset.t||0;v.play().catch(function(){})}break;
  case 'doApprove':
   if(d.phase==='info'){S.busy=true;r=await api('/api/send-question',{deal_id:d.id,question:draftText(d)});S.busy=false;S.confirm=null;delete S.drafts[d.id];await refreshState(false);say(r.ok?'Question sent to '+d.client+'. It will return to your queue when they reply.':(r.message||'The question was not sent.'));break}
   doApprove(d);break;
  case 'doReject':S.busy=true;r=await api('/api/reject',{version_id:d.v.version_id});S.busy=false;S.confirm=null;await refreshState(false);topPane();say(r.ok?'Rejected. Nothing was sent to the client.':(r.message||'Reject was refused.'));break;
  case 'copy':v=location.origin+d.v.client_url;try{navigator.clipboard.writeText(v).then(function(){say('Link copied.')},function(){say('Copy blocked here. Select the link above.')})}catch(x){say('Copy blocked here. Select the link above.')}break;
  case 'page':window.open(d.v.client_url,'_blank','noopener');break;
  case 'markFinished':v=parseFloat(document.getElementById('fin-h').value);if(!(v>0)){say('Enter the hours it took.');break}
   var fin={deal_id:d.id,actual_hours:v,end:document.getElementById('fin-d').value};if(ST.hashmeta||ST.thankyou){fin.case_study=!!(document.getElementById('finish-case')||{}).checked;fin.use_name=!!(document.getElementById('finish-name')||{}).checked;fin.thank_you=!!(document.getElementById('finish-thanks')||{}).checked}S.busy=true;r=await api('/api/mark-finished',fin);S.busy=false;await refreshState(false);say(r.ok?'Marked finished and added to your past jobs.':(r.message||'Not saved.'));break;
  case 'caseDraft':r=await api('/api/case-study/request',{deal_id:d.id,use_name:false});await refreshState(false);say(r.ok?'Case study queued.':(r.message||'Could not queue the draft.'));break;
  case 'caseRetry':r=await api('/api/case-study/retry',{deal_id:d.id});await refreshState(false);say(r.ok?'Case study queued.':(r.message||'Could not retry.'));break;
  case 'thanksDraft':r=await api('/api/thank-you/draft',{deal_id:d.id});await refreshState(false);break;
  case 'thanksDismiss':r=await api('/api/thank-you/dismiss',{deal_id:d.id});await refreshState(false);break;
  case 'thanksSend':S.busy=true;r=await api('/api/thank-you/send',{deal_id:d.id,recipient:document.getElementById('thanks-to').value,subject:document.getElementById('thanks-subject').value,body:document.getElementById('thanks-body').value});S.busy=false;if(r.ok){await refreshState(false);say('Sending thank-you email.')}else say(r.message||'Could not send the email.');break;
  case 'confirmBooking':S.busy=true;r=await api('/api/confirm-booking',{version_id:d.v.version_id});S.busy=false;await refreshState(false);say(r.ok?'Booking confirmed. The hours are set aside on your calendar.'+rerunNote(r):(r.message||'Confirm was refused.'));break;
  case 'rates':go('price-list');break;
  case 'tool':v=b.dataset.tool;if(v==='rates')go('price-list');else if(v==='portfolio')go('portfolio-library');else if(v==='demo')go('demo-tools');else if(v==='log')go('run-log');else if(v==='remove')go('remove-deals');else if(v==='proposals')location.href='/commerce';else if(v==='inquiry')window.open('/inquire','_blank','noopener');
   else if(v==='seedorchard'){if(S.busy)break;S.busy=true;say('Adding the Orchard Fitness job…');r=await api('/api/seed-orchard-booked',{});S.busy=false;
    if(r.ok){await refreshState(false);go('deal-'+r.deal_id);say('Orchard Fitness is booked and ready to mark finished.')}else say('Not added. '+(r.message||r.error||''))}
   else if(v==='seedmei'){if(S.busy)break;S.busy=true;say('Adding the Juniper Cafe deal…');r=await api('/api/seed-presenter-deal',{});S.busy=false;
    if(r.ok){await refreshState(false);go('deal-'+r.deal_id);say('Juniper Cafe is ready for review.')}else say('Not added. '+(r.message||r.error||''))}break;
  case 'pf':S.pf=b.dataset.f;render();break;
  case 'addWork':location.href='/portfolio';break;
  case 'play':window.open('/portfolio/media/'+encodeURIComponent(b.dataset.id),'_blank','noopener');break;
  case 'saveRates':var C=ST.rate_card||{rates:[],rules:[]},rr={},ru={};
   C.rates.forEach(function(x){rr[x.id]=parseFloat(document.getElementById('rc-'+x.id).value)});
   C.rules.forEach(function(x){ru[x.id]=parseFloat(document.getElementById('rr-'+x.id).value)});
   var rh={};(C.hours||[]).forEach(function(x){rh[x.id]=parseFloat(document.getElementById('rh-'+x.id).value)});
   r=await api('/api/rate-card',{rates:rr,rules:ru,hours:rh});await refreshState(false);
   say(r.ok?'Rate card saved. It applies to new estimates.':(r.message||'The rate card was not saved.'));break;
  case 'rerun':S.busy=true;render();r=await api('/api/reevaluate',{deal_id:d.id,offer_id:d.raw.offers[d.raw.offers.length-1].offer_id});S.busy=false;delete S.check[d.id];await refreshState(false);say(r.ok?'Estimate re-run against your current calendar.':(r.message||'The estimate could not be re-run.'));break;
  case 'seecal':S.hi={weeks:((d.v&&d.v.capacity_changes)||[]).filter(function(x){return Math.abs(x.before-x.after)>0.05&&monday(x.week)<=d.ask.by}).map(function(x){return x.week}),deal:d.id};S.win=0;go('calendar');break;
  case 'runEst':
   var t=readTotals(d);if(!(t.h>0)||!(t.p>0)){say('Add at least one item from your price list.');break}
   v=(ST.price_list||[]).map(function(x){var el=document.getElementById('q-'+x.id);return {id:x.id,qty:el?(parseFloat(el.value)||0):0}}).filter(function(x){return x.qty>0});
   S.busy=true;render();r=await api('/api/price-list-estimate',{deal_id:d.id,items:v});S.busy=false;await refreshState(false);topPane();
   say(r.ok?'Estimate done from your price list. A draft is ready.':(r.message||'The estimate could not be made.'));break;
  case 'win':v=parseInt(b.dataset.d,10);S.win=v===0?0:S.win+v;render();break;
  case 'saveHrs':v=parseFloat(document.getElementById('hrs').value);if(!(v>0)||v>80){say('Enter hours between 1 and 80.');break}
   r=await api('/api/calendar/hours',{hours:v});await refreshState(false);say(r.ok?'Working hours saved.'+rerunNote(r):(r.message||'Not saved.'));break;
  case 'addBlock':
   var bw=document.getElementById('bw').value,bh=parseFloat(document.getElementById('bh').value),br=document.getElementById('br').value;
   if(!(bh>0)||bh>80){say('Enter hours between 1 and 80.');break}
   r=await api('/api/calendar/block',{week:bw,hours:bh,reason:br});await refreshState(false);
   say(r.ok?'Blocked '+n1(bh)+' h in the week of '+lab(monday(bw))+'.'+rerunNote(r):(r.message||'Not saved.'));break;
  case 'delBlock':r=await api('/api/calendar/remove',{id:b.dataset.id});await refreshState(false);say(r.ok?'Block removed.'+rerunNote(r):(r.message||'Not removed.'));break;
  case 'importRun':var st=document.getElementById('run-status'),bundle;try{bundle=JSON.parse(document.getElementById('run-json').value)}catch(x){st.textContent='Enter valid run JSON.';break}r=await api('/api/import-run',bundle);st.textContent=r.ok?'Imported run.':'Import failed. '+(r.message||r.error||'');refresh();break;
  case 'resetSample':var rs=document.getElementById('reset-status');r=await api('/api/reset-sample',{confirm:document.getElementById('reset-confirm').value,request_id:crypto.randomUUID()});rs.textContent=r.ok?'Sample data reset.':'Reset refused. '+(r.message||r.error||'');refresh();break;
 }
});
document.addEventListener('change',function(e){var rm=e.target.closest('[data-act="rmTick"],[data-act="rmAll"]');if(rm){S.rm=S.rm||{ids:{},confirm:false};S.rm.confirm=false;
 if(rm.dataset.act==='rmAll'){S.rm.ids={};if(rm.checked)(ST.deals||[]).forEach(function(d){S.rm.ids[d.deal_id]=true})}else if(rm.checked)S.rm.ids[rm.dataset.id]=true;else delete S.rm.ids[rm.dataset.id];render();return}
var b=e.target.closest('[data-act="tick"]');if(b){var d=cur(),t=tickset(d);t[b.dataset.opt]=b.checked;delete S.check[d.id];render()}});
document.addEventListener('input',function(e){
 if(e.target.id==='mto'){var dt=cur();S.mail[dt.id]=S.mail[dt.id]||{};S.mail[dt.id].to=e.target.value;var cp=document.getElementById('checkpanel');if(cp)cp.innerHTML=checks(dt)}
 if(e.target.id==='msubj'){var dm=cur();S.mail[dm.id]=S.mail[dm.id]||{};S.mail[dm.id].subject=e.target.value}
 if(e.target.id==='draft'){var d=cur();S.drafts[d.id]=e.target.value;delete S.check[d.id];S.confirm=null;var p=document.getElementById('checkpanel');if(p)p.innerHTML=checks(d)}
 if(e.target.classList&&e.target.classList.contains('qty')&&e.target.id.indexOf('q-')===0){var d2=cur();S.qty[d2.id]=S.qty[d2.id]||{};S.qty[d2.id][e.target.id.slice(2)]=parseFloat(e.target.value)||0;var t=document.getElementById('esttotals');if(t)t.innerHTML=totalsHtml(readTotals(d2));var lp=document.getElementById('livest');if(lp){var tmp=document.createElement('div');tmp.innerHTML=liveEstimatePanel(d2);lp.replaceWith(tmp.firstChild)}}});
window.addEventListener('keydown',function(e){if(e.key==='Escape'&&(S.prev||S.notes)){S.prev=null;S.notes=false;render()}});
window.importFixture=async function(i){var f=FIXTURES[i];var r=await api('/api/import',{source:'hashmeta',source_id:f.source_id,raw_inquiry:f.raw,offer_request:f.offer_request});var el=document.getElementById('intake-msg');if(el)el.textContent=r.ok?(r.duplicate?'Duplicate source ID: resumed the existing deal.':'Imported '+f.source_id+' as a new deal.'):'Import failed: '+(r.message||r.error);refresh()};
render();
refresh().then(parse);
schedulePolling();
})();

"""


def page(badge, fixtures):
    fixtures_json = json.dumps(fixtures).replace("</", "<\\/")
    import conversation
    js = JS.replace("__BRIEF_FIELDS__", json.dumps([[n, p] for n, p in conversation.BRIEF_FIELDS]))
    return ('<!doctype html><html lang="en" data-theme="light" style="color-scheme:light"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light">'
            '<title>BidPilot founder dashboard</title>'
            '<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&display=swap">'
            '<style>' + CSS + '</style></head><body>'
            '<h1 style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">BidPilot founder dashboard</h1>'
            '<div id="app"><p>Loading deals…</p></div>'
            '<noscript>BidPilot needs JavaScript.</noscript>'
            '<script>const FIXTURES = ' + fixtures_json + ';\n</script>'
            '<script>' + js + '</script></body></html>')
