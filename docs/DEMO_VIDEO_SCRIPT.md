# Nagarik Sahayak — 3-minute demo video script

**Goal:** show *one core flow done by voice*, working end to end, on a real phone.
Keep it under 3:00. Public or unlisted YouTube. Record the phone screen (scrcpy or
the phone's own screen recorder) with your voice narrating. Speak to the app in
Hindi where the script shows quotes — the judges need to *hear* voice driving it.

Tip: run the backend in `DEMO_MODE` first (OTP is `123456`), bridge the phone with
`adb reverse tcp:8001 tcp:8001`, and do one dry run so the speech recogniser is warm.

---

### 0:00–0:20 — Hook (face or voiceover over the home screen)
> "In India, crores of people miss the welfare schemes they qualify for — not
> because they aren't eligible, but because the forms are in English and the
> portals are built for people who can read them. Nagarik Sahayak lets a citizen
> just *speak* — and walks out with the filled application form."

Show: the app home screen, the big mic button, the Ashoka emblem header.

### 0:20–0:35 — Sign in (keep it quick)
Narrate: "Sign in is a phone number and an OTP — nothing else."
Show: enter any 10-digit number → OTP `123456` → land on home. (In the video say
"demo OTP", don't dwell.)

### 0:35–1:15 — Speak your situation (THE hero moment)
Tap the mic. **Speak in Hindi**, naturally:
> "मुझे अटल पेंशन योजना और सुकन्या समृद्धि योजना का फॉर्म भरना है। मैं 30 साल की
> महिला हूँ, असंगठित क्षेत्र में काम करती हूँ।"

Narrate over it: "I'm speaking normally — Hindi mixed with the scheme names in
English. It transcribes, understands, and starts a short conversation."

Show: the recognised text appearing, then the assistant's first question.

### 1:15–1:55 — The app asks, confirms, decides
Answer its questions **by voice**, one at a time — name, age, income, state,
income-tax. Deliberately say the state in Hindi — **"बिहार"** — to show it
normalises Devanagari to a valid state.

Narrate: "It asks one thing at a time and reads each answer back, so I always
know it heard me right. Then it checks me against real eligibility rules."

Show: the "profile complete" + eligibility result ("पात्र / eligible") bubbles,
with the reasons.

### 1:55–2:30 — It fills the real forms
Let it collect the few remaining form fields, then tap **"फॉर्म बनाएं"**.

Narrate: "Now it fills the government's *own* application PDFs — only asking for
what it doesn't already know, and reusing my answers across every scheme."

Show: the list of generated forms (Atal Pension, Sukanya Samriddhi, …), then tap
**one** form → it saves to the phone's Documents. Open the PDF and scroll so the
judge sees it is genuinely filled.

### 2:30–2:55 — Why it matters (voiceover over the filled PDF)
> "No typing, no middleman, no English. It runs with no secret keys, works in 22
> languages, and never stores the full Aadhaar number. A filled, submit-ready
> form — from one spoken sentence."

### 2:55–3:00 — Close
Show the title/tagline card: **"Speak. Qualify. Apply."** + repo URL.

---

## Shot list / checklist
- [ ] Phone screen recording at readable resolution (1080×2340 or scaled)
- [ ] Your real voice audible speaking Hindi to the app (not just captions)
- [ ] At least one moment of code-switching (Hindi + English scheme name)
- [ ] The Devanagari state ("बिहार") accepted
- [ ] A real filled PDF opened and scrolled
- [ ] Total length ≤ 3:00, uploaded Public or Unlisted
- [ ] Mention "demo OTP 123456" so judges can reproduce

## If a live voice demo is risky on camera
Record the voice interaction in one clean take beforehand; if STT stumbles on the
day, the app also accepts typed answers in the same box — but keep the *primary*
interaction voice, since that is the brief.
