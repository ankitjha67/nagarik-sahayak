# -*- coding: utf-8 -*-
"""Generate the Nagarik Sahayak pitch deck as a print-ready HTML file.
Embeds brand assets as base64 so the file is self-contained for PDF export.
Export to PDF: msedge/chrome --headless --print-to-pdf (16:9, no margins)."""
import json, pathlib

SCRATCH = r"C:/Users/ankit/AppData/Local/Temp/claude/4a1d350bbd740f78/b75f61fc-b546-427f-8e2e-db5779e0a974/scratchpad"
imgs = json.loads(pathlib.Path(SCRATCH + "/deck_imgs.json").read_text())
LOGO = imgs.get("logo", "")
EMBLEM = imgs.get("emblem", "")
OUT = pathlib.Path(r"E:/Python/nagarik-sahayak-fix/docs/pitch-deck.html")

CSS = """
:root{--saffron:#FF9933;--navy:#000080;--green:#138808;--ink:#1a1a2e;--cream:#FFF8F0;}
*{margin:0;padding:0;box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact;}
@page{size:13.333in 7.5in;margin:0;}
html,body{font-family:'Poppins','Segoe UI',sans-serif;color:#1a1a2e;}
.slide{width:13.333in;height:7.5in;position:relative;overflow:hidden;page-break-after:always;
  padding:0.62in 0.8in;background:#fff;display:flex;flex-direction:column;}
.slide:last-child{page-break-after:auto;}
.dev{font-family:'Mukta',sans-serif;}
.bar{position:absolute;left:0;top:0;height:100%;width:0.18in;
  background:linear-gradient(180deg,var(--saffron) 0%,var(--saffron) 33%,#fff 33%,#fff 66%,var(--green) 66%);}
.kicker{font-size:12pt;font-weight:700;letter-spacing:.12em;text-transform:uppercase;color:var(--saffron);}
h1{font-size:30pt;font-weight:800;color:var(--navy);line-height:1.08;margin:.08in 0 .12in;}
h2{font-size:21pt;font-weight:800;color:var(--navy);line-height:1.1;}
.sub{font-size:13.5pt;color:#3a3a52;line-height:1.45;}
.big{font-size:17pt;line-height:1.4;color:#2a2a40;}
.foot{position:absolute;bottom:.34in;left:.8in;right:.8in;display:flex;justify-content:space-between;
  font-size:9.5pt;color:#9a9ab0;border-top:1px solid #eee;padding-top:.08in;}
.grid3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:.28in;margin-top:.3in;}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:.34in;margin-top:.26in;}
.card{background:var(--cream);border:1px solid #f0e4d4;border-radius:14px;padding:.26in .28in;}
.card h3{font-size:13.5pt;color:var(--navy);margin-bottom:.06in;font-weight:700;}
.card p{font-size:11.5pt;color:#44445c;line-height:1.4;}
.stat{font-size:27pt;font-weight:800;color:var(--saffron);line-height:1;}
.stat small{display:block;font-size:11pt;font-weight:600;color:#55556e;margin-top:.08in;line-height:1.35;}
ul{list-style:none;margin-top:.14in;}
li{font-size:13pt;line-height:1.5;padding-left:.34in;position:relative;margin-bottom:.1in;color:#2c2c44;}
li:before{content:"";position:absolute;left:0;top:.09in;width:.15in;height:.15in;border-radius:50%;
  background:var(--saffron);}
li.g:before{background:var(--green);} li.n:before{background:var(--navy);}
.step{display:flex;gap:.22in;align-items:flex-start;margin-bottom:.16in;}
.num{flex:none;width:.46in;height:.46in;border-radius:50%;background:var(--navy);color:#fff;
  font-weight:800;font-size:15pt;display:flex;align-items:center;justify-content:center;}
.step .t{font-size:13pt;line-height:1.38;}.step .t b{color:var(--navy);font-size:13.5pt;}
.quote{font-family:'Mukta',sans-serif;color:var(--green);font-weight:600;}
.phone{width:2.5in;height:5.0in;border:7px solid #1a1a2e;border-radius:26px;background:var(--cream);
  padding:.14in;display:flex;flex-direction:column;gap:.1in;box-shadow:0 10px 30px rgba(0,0,0,.14);}
.pill{background:#fff;border:1px solid #eee;border-radius:10px;padding:.08in .12in;font-size:8.5pt;color:#333;}
.pill.me{background:#FFF0E0;align-self:flex-end;max-width:80%;}
.pill.bot{align-self:flex-start;max-width:85%;}
.mic{width:.7in;height:.7in;border-radius:50%;background:var(--saffron);align-self:center;margin:.08in 0;
  display:flex;align-items:center;justify-content:center;color:#fff;font-size:18pt;}
.tag{display:inline-block;background:#eef;color:var(--navy);border-radius:20px;padding:.05in .16in;
  font-size:10pt;font-weight:600;margin:.04in .06in .04in 0;}
.tag.s{background:#FFF0E0;color:#b4610a;} .tag.g{background:#e8f6e8;color:#116b08;}
"""

def slide(n, inner, title="Nagarik Sahayak"):
    return f'<section class="slide"><div class="bar"></div>{inner}<div class="foot"><span>{title}</span><span>Scalar \u00d7 Wispr Flow Hackathon \u2014 Round 2</span><span>{n}</span></div></section>'

S = []

# 1 Title
S.append(f'''<section class="slide" style="justify-content:center;align-items:center;text-align:center;background:linear-gradient(160deg,#fff 55%,var(--cream));">
<div class="bar"></div>
<img src="{LOGO}" style="width:4.6in;margin-bottom:.1in;"/>
<div class="dev" style="font-size:16pt;color:var(--green);font-weight:600;margin-top:-.2in;">बोलिए, और पाइए अपना हक़</div>
<h1 style="font-size:26pt;margin-top:.18in;">Speak once, in your language.<br/>Get the welfare you qualify for \u2014 form filled.</h1>
<p class="sub" style="max-width:8in;">A voice-first assistant that finds the government schemes a citizen is eligible for and fills the real application form for them.</p>
<div style="margin-top:.3in;font-size:11.5pt;color:#777;">Public infrastructure &amp; civic services &nbsp;\u2022&nbsp; Working Android prototype &nbsp;\u2022&nbsp; by Ankit Jha</div>
</section>''')

# 2 Problem
S.append(slide(2, '''<span class="kicker">The problem</span>
<h1>India runs the world's largest welfare state \u2014 and millions miss what's theirs.</h1>
<p class="sub" style="max-width:9.2in;">Hundreds of schemes exist \u2014 pensions, maternity benefits, girl-child savings, farmer support, health cover \u2014 but the people they are built for cannot reach them.</p>
<div class="grid3">
 <div class="card"><div class="stat">Can't read it</div><small style="display:block;font-size:11.5pt;color:#55556e;margin-top:.1in;line-height:1.4;">Forms and portals are in English and babu-Hindi. A low-literacy citizen can't tell which scheme fits or how to apply.</small></div>
 <div class="card"><div class="stat">Don't know it</div><small style="display:block;font-size:11.5pt;color:#55556e;margin-top:.1in;line-height:1.4;">Eligibility rules are buried across central and state sites. Most people never learn they qualify.</small></div>
 <div class="card"><div class="stat">Pay for it</div><small style="display:block;font-size:11.5pt;color:#55556e;margin-top:.1in;line-height:1.4;">So they rely on middlemen and CSC agents \u2014 fees, delays, errors, and forms filled wrong.</small></div>
</div>
<p class="big" style="margin-top:.34in;"><b style="color:var(--navy);">The task today is typing and paperwork. It should be a conversation.</b></p>'''))

# 3 Users
S.append(slide(3, '''<span class="kicker">Who it's for</span>
<h1>The citizen who owns a phone but not the paperwork.</h1>
<div class="grid2" style="grid-template-columns:1.25fr 1fr;">
 <div>
  <ul>
   <li>Low-literacy &amp; semi-literate adults in small towns and villages</li>
   <li class="n">Farmers, women, the elderly, informal and gig workers</li>
   <li class="g">First-time smartphone users who speak Hindi or a regional language \u2014 often mixed with English</li>
  </ul>
  <p class="big" style="margin-top:.2in;">Addressable reach runs into the <b style="color:var(--saffron);">hundreds of millions</b>; a single district pilot is tens of thousands.</p>
 </div>
 <div class="card" style="background:#fff;border:1px solid #eee;">
  <div style="font-size:11pt;color:var(--saffron);font-weight:700;letter-spacing:.08em;">MEET SUNITA</div>
  <h3 class="dev" style="font-size:15pt;margin:.08in 0;">सुनीता देवी, 30</h3>
  <p style="font-size:11.5pt;line-height:1.5;color:#44445c;">Works informally in Bihar. Has a daughter, a bank account and Aadhaar. Doesn't pay income tax. Qualifies for Atal Pension and Sukanya Samriddhi \u2014 <b>but has never applied</b>, because the forms are English and the agent charges \u20b9200 each.</p>
 </div>
</div>'''))

# 4 Solution
S.append(slide(4, '''<span class="kicker">The solution</span>
<h1>Nagarik Sahayak \u2014 welfare you can <span style="color:var(--saffron);">talk</span> your way into.</h1>
<p class="big" style="max-width:9.4in;margin-top:.05in;">The citizen speaks, once, in their own language. The app checks eligibility across 57 central and state schemes, then <b style="color:var(--navy);">fills the department's own official PDF</b> \u2014 asking only for what it still needs, one validated question at a time.</p>
<div class="grid3" style="margin-top:.42in;">
 <div class="card"><h3>\U0001F399\uFE0F Voice-first</h3><p>The main task \u2014 finding schemes and completing a form \u2014 is done by speaking, not typing. Text is a fallback, never a wall.</p></div>
 <div class="card"><h3>\U0001F4C4 Real forms</h3><p>Not advice. The actual government application PDF, filled and saved to the phone, ready to submit at the counter.</p></div>
 <div class="card"><h3>\U0001F512 Works offline, no keys</h3><p>Eligibility and form-filling are rule-based \u2014 auditable, private, and running with no LLM key and no secret.</p></div>
</div>'''))

# 5 Voice flow (core)
S.append(slide(5, '''<span class="kicker">The one core flow \u2014 done by voice</span>
<h2>From a spoken sentence to a filled application.</h2>
<div class="grid2" style="grid-template-columns:1.5fr 1fr;align-items:center;margin-top:.2in;">
 <div>
  <div class="step"><div class="num">1</div><div class="t"><b>Tap the mic and speak.</b> <span class="quote">\u201cमुझे पेंशन का फॉर्म भरना है\u201d</span> \u2014 the app replies by voice and text.</div></div>
  <div class="step"><div class="num">2</div><div class="t"><b>It asks, one thing at a time.</b> Name, age, income, state, children \u2014 confirming each back: <span class="quote">\u201cउम्र: 30 वर्ष, ठीक है\u201d</span>. No long form.</div></div>
  <div class="step"><div class="num">3</div><div class="t"><b>It tells you what you qualify for</b>, and why, in plain spoken language \u2014 and what it can't give, honestly.</div></div>
  <div class="step"><div class="num">4</div><div class="t"><b>It collects only the missing form fields</b> by voice, validates each, and reuses answers across every scheme.</div></div>
  <div class="step"><div class="num">5</div><div class="t"><b>It hands over the filled PDF</b> \u2014 saved to the phone, with a \u201cwhat to carry to the counter\u201d checklist.</div></div>
 </div>
 <div style="display:flex;justify-content:center;">
  <div class="phone">
   <div class="pill bot dev">नमस्ते! बोलकर पूछें \u2014 किस मदद की ज़रूरत है?</div>
   <div class="pill me dev">अटल पेंशन का फॉर्म चाहिए</div>
   <div class="mic">\U0001F3A4</div>
   <div class="pill bot dev">उम्र: 30, राज्य: बिहार \u2014 ठीक है</div>
   <div class="pill bot" style="background:#e8f6e8;">\u2713 2 filled forms ready \u2014 saved to Documents</div>
  </div>
 </div>
</div>'''))

# 6 Prototype
S.append(slide(6, '''<span class="kicker">It works today</span>
<h1>A working Android prototype \u2014 end to end.</h1>
<div class="grid2" style="grid-template-columns:1fr 1fr;">
 <div><ul>
  <li>Phone-OTP sign-in, then a spoken self-description</li>
  <li class="n">Conversational intake \u2192 eligibility across 57 schemes</li>
  <li class="g">Reroute into field collection, required fields only</li>
  <li>Generates <b>real filled PDFs</b> for multiple schemes at once</li>
  <li class="n">Saves straight to the phone's Documents, offline</li>
 </ul></div>
 <div>
  <div class="card" style="background:#fff;border:1px solid #eee;">
   <h3>Under the hood</h3>
   <p style="line-height:1.6;">\u2022 Hindi &amp; English understood, mixed freely (code-switching)<br/>
   \u2022 Spoken state names normalised (\u201cबिहार\u201d \u2192 Bihar)<br/>
   \u2022 Answers validated in both languages, reused per form<br/>
   \u2022 ~2,260 backend tests; runs with no secret keys</p>
  </div>
  <p class="sub" style="margin-top:.2in;font-style:italic;color:#777;">Demo build: sign in with any number, OTP <b>123456</b>, and the full flow runs on a seeded citizen.</p>
 </div>
</div>'''))

# 7 Depends on
S.append(slide(7, '''<span class="kicker">What it depends on</span>
<h1>Built to run anywhere \u2014 and to need nothing it can't trust.</h1>
<div class="grid2">
 <div class="card">
  <h3>Stack</h3>
  <p style="line-height:1.7;">\u2022 <b>Backend:</b> FastAPI + Prisma on MongoDB; PyMuPDF/Tesseract fill the PDFs<br/>
  \u2022 <b>Frontend:</b> React (CRACO) + Tailwind<br/>
  \u2022 <b>Mobile:</b> Capacitor 7 Android app<br/>
  \u2022 <b>Speech:</b> provider-agnostic layer \u2014 Bhashini, local Whisper/Vosk, Groq, Sarvam, OpenAI\u2026 14 engines + on-device</p>
 </div>
 <div class="card" style="background:#e8f6e8;border-color:#cfe8cf;">
  <h3 style="color:var(--green);">The only hard dependency is MongoDB.</h3>
  <p style="line-height:1.6;">\u2022 Eligibility, screening and form-filling are <b>rule-based</b> \u2014 no LLM key, no internet needed<br/>
  \u2022 Speech &amp; optional LLM are pluggable, with a <b>mock</b> fallback<br/>
  \u2022 <b>DEMO_MODE</b> gives a fixed OTP \u2014 the app starts with <b>no secret keys</b><br/>
  \u2022 DPDP-built: the full Aadhaar number is never stored, logged or printed</p>
 </div>
</div>
<div style="margin-top:.26in;">
 <span class="tag s">22 Eighth-Schedule languages</span><span class="tag">57 central + state schemes</span><span class="tag g">Aadhaar-optional KYC</span><span class="tag">Hash-chained audit</span><span class="tag s">Rate-limited, RBAC</span>
</div>'''))

# 8 Differentiation
S.append(slide(8, '''<span class="kicker">Why it holds up</span>
<h1>Not a chatbot over a portal \u2014 a rulebook that speaks.</h1>
<div class="grid3">
 <div class="card"><h3>Auditable, not guessed</h3><p>Every eligibility decision maps to a scheme's stated rule. Absence of data asks for more \u2014 it never silently rejects an honest applicant.</p></div>
 <div class="card"><h3>Real output</h3><p>The department's own published PDF, filled correctly \u2014 recovering ruled grids on scans, placing comb boxes, naming any field with no slot.</p></div>
 <div class="card"><h3>Inclusion by design</h3><p>22 languages, Aadhaar-optional verification (s7 proviso), honesty flags on unreviewed translations. Built to the DPDP Act, not bolted on.</p></div>
</div>
<p class="big" style="margin-top:.34in;">Versus a portal (needs literacy) or a middleman (costs money and errs): this is <b style="color:var(--saffron);">free, private, and speaks the citizen's language.</b></p>'''))

# 9 Impact
S.append(slide(9, '''<span class="kicker">Impact</span>
<h1>Fewer missed entitlements \u2014 measurably.</h1>
<div class="grid2">
 <div><ul>
  <li><b>Who benefits:</b> low-literacy, rural citizens \u2014 tens of thousands in a pilot district, hundreds of millions addressable</li>
  <li class="n"><b>What changes:</b> an opaque, paid, mediated process becomes free self-service in minutes, in their language</li>
  <li class="g"><b>How we'd know:</b> completion rate \u2014 spoken description \u2192 downloaded filled form</li>
 </ul></div>
 <div class="card" style="background:var(--navy);color:#fff;">
  <div class="stat" style="color:#fff;">\u2265 60%</div>
  <small style="color:#cfe8ff;display:block;font-size:11.5pt;margin-top:.1in;line-height:1.45;">target completion in the pilot, with applications submitted, time-and-cost saved vs an agent, and repeat use across schemes as secondary signals.</small>
  <p style="margin-top:.2in;font-size:11pt;color:#ffd9b3;border-top:1px solid #ffffff33;padding-top:.12in;"><b>Main risk:</b> the last mile \u2014 a filled PDF still needs official submission, and speech or data errors could cause rejections and erode trust. Mitigated by confirming every field by voice, flagging uncertain forms, and keeping a human fallback.</p>
 </div>
</div>'''))

# 10 Launch plan
S.append(slide(10, '''<span class="kicker">Launch plan</span>
<h1>From one district to a national rail.</h1>
<div class="grid3">
 <div class="card"><div style="font-size:11pt;color:var(--saffron);font-weight:700;">PHASE 1 \u00b7 NOW</div><h3 style="margin-top:.06in;">Pilot</h3><p>One district, with CSC/VLE operators and an NGO partner. Prove the \u226560% completion gate on 5\u201310 high-volume schemes.</p></div>
 <div class="card"><div style="font-size:11pt;color:var(--navy);font-weight:700;">PHASE 2</div><h3 style="margin-top:.06in;">Integrate</h3><p>Plug into <b>UMANG &amp; API Setu</b> as an \u201cApplication Readiness\u201d service \u2014 plan already written in <span class="dev">docs/PRODUCT_PLAN_UMANG.md</span>.</p></div>
 <div class="card"><div style="font-size:11pt;color:var(--green);font-weight:700;">PHASE 3</div><h3 style="margin-top:.06in;">Scale</h3><p>State by state \u2014 add scheme packs and languages, keep the rulebook auditable, and route submissions where the rails allow.</p></div>
</div>
<p class="big" style="margin-top:.34in;"><b style="color:var(--navy);">What we need next:</b> a district partner, scheme-office validation of the filled forms, and a submission channel (UMANG / state portals).</p>'''))

# 11 Close
S.append(f'''<section class="slide" style="justify-content:center;align-items:center;text-align:center;background:linear-gradient(160deg,var(--navy),#1a1a6e);color:#fff;">
<img src="{EMBLEM}" style="width:3.2in;filter:drop-shadow(0 4px 12px rgba(0,0,0,.3));margin-bottom:.2in;"/>
<h1 style="color:#fff;font-size:34pt;">Speak. Qualify. Apply.</h1>
<p class="dev" style="font-size:18pt;color:#ffd9b3;margin-top:.06in;">नागरिक सहायक \u2014 हर नागरिक का हक़, उसकी अपनी भाषा में।</p>
<div style="margin-top:.4in;font-size:13pt;color:#dfe3ff;line-height:1.8;">
 github.com/ankitjha67/nagarik-sahayak<br/>
 <span style="color:#9aa0e0;">Working Android prototype \u2022 57 schemes \u2022 22 languages \u2022 runs with no secret keys</span>
</div>
</section>''')

html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Nagarik Sahayak \u2014 Pitch Deck</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&family=Mukta:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>{''.join(S)}</body></html>'''

OUT.write_text(html, encoding="utf-8")
print("wrote", OUT, len(html), "bytes,", len(S), "slides")
