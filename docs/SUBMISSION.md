# Scalar × Wispr Flow Hackathon — Round 2 submission

**Project:** Nagarik Sahayak — a voice-first assistant that finds the government
welfare schemes a citizen qualifies for and fills the real application form, by
speaking, in their own language.

**Theme:** Public infrastructure and civic services.

**One core flow (done by voice):** speak your situation → the app checks
eligibility across 57 central & state schemes → it collects the few missing form
fields by voice → it hands back the filled official PDF, saved to the phone.

---

## What to submit (and where each piece is)

| # | Required | Status | Where |
|---|----------|--------|-------|
| 1 | **Code on GitHub** — public, starts without secret keys | ✅ ready | `github.com/ankitjha67/nagarik-sahayak` — **make it Public before submitting** |
| 2 | **YouTube demo** (≤ 3 min) | 🎬 script ready → you record | `docs/DEMO_VIDEO_SCRIPT.md` |
| 3 | **Pitch deck (PDF)** | ✅ done | `docs/Nagarik-Sahayak-Pitch-Deck.pdf` |
| 4 | **Live link** (optional bonus) | ⚪ optional | see "Optional live link" below |

---

## 1. Code starts without secret keys — one command

```bash
docker compose up --build
```

- Open **http://localhost:3000**
- Sign in with **any 10-digit number** and OTP **`123456`** (DEMO_MODE)
- Run the full voice-first flow. Backend API is on `http://localhost:8001`.

This needs **no API keys and no secrets**. Why it works keyless:

- Eligibility, fraud screening and form-filling are **rule-based** — no LLM.
- Speech-to-text and the optional LLM are provider-agnostic with a **mock**
  fallback, so the flow runs with nothing configured.
- `DEMO_MODE=true` (set in `docker-compose.yml`) gives the fixed OTP.
- MongoDB (bundled, single-node replica set) is the only hard dependency.

**Manual run (no Docker)** is documented in `README.md` → "Run it locally".

## 2. Demo video
Follow `docs/DEMO_VIDEO_SCRIPT.md` — a shot-by-shot 3-minute script that keeps the
primary interaction on **voice** (the brief), shows Hindi + English code-switching,
a Devanagari state name being accepted, and a real filled PDF opened at the end.
Record the phone screen with your voice, upload Public or Unlisted.

## 3. Pitch deck
`docs/Nagarik-Sahayak-Pitch-Deck.pdf` (11 slides, 16:9) covers the problem, the
users, the voice flow, what it depends on, impact, and the launch plan — exactly
what the brief asks the deck to contain. Edit the source at `docs/pitch-deck.html`
and re-export if needed (see `docs/build_deck.py`).

## 4. Optional live link
Not required. If you want the bonus, the quickest path is to deploy the **frontend**
(static build) to Vercel/Netlify and point it at a hosted backend + MongoDB Atlas
(`REACT_APP_BACKEND_URL`), or expose your local `docker compose` stack with a
tunnel. Skip if time is short — the GitHub repo + Docker one-command run already
satisfies "starts without secret keys".

---

## Before you hit submit (your checklist)
- [ ] **Make the GitHub repo Public** (Settings → General → Danger Zone → Change visibility)
- [ ] Confirm a fresh clone runs: `git clone … && cd … && docker compose up --build`
- [ ] Record and upload the ≤3-min YouTube demo (Public/Unlisted)
- [ ] Upload the pitch-deck PDF
- [ ] (Optional) add a live link
- [ ] Submit once, before **30 Nov, 11:59 pm** — late submissions are not accepted

## Notes for judges (put a short version in the repo README / submission form)
- Demo credentials: any phone number, OTP **123456**.
- The product's own voice is the interface; Wispr Flow was used to voice the
  vision, not embedded in the app.
- Privacy: the full Aadhaar number is never stored, logged or printed (DPDP Act).
