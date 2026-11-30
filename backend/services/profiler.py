"""Profiler Agent - collects user profile one question at a time, then runs eligibility + PDF generation."""
import re
import json
import logging
import traceback
from typing import Optional
from database import prisma, find_user
from services.chat import save_chat_prisma
from services.search import search_schemes_prisma
from services.eligibility import eligibility_matcher_prisma

logger = logging.getLogger(__name__)

PROFILE_FIELDS = ["name", "age", "income", "state", "is_income_tax_payer"]
PROFILER_QUESTIONS = {
    "name": "आपका नाम क्या है?",
    "age": "आपकी उम्र कितनी है?",
    "income": "आपकी सालाना घरेलू आय कितनी है? (रुपये में)",
    "state": "आप किस राज्य में रहते हैं?",
    # Income-tax status decides schemes like Atal Pension Yojana (income-tax
    # payers are barred), so without it those schemes stay "incomplete" and
    # their forms never surface. Asked as a plain yes/no.
    "is_income_tax_payer": "क्या आप आयकर दाता हैं? (हाँ / नहीं)",
}

# India's 28 states + 8 union territories. Used to reject nonsense ("45",
# a district, a typo) in the state field, which otherwise flowed straight
# onto the application form. Common aliases map to the canonical name.
INDIAN_STATES = {
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram",
    "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu",
    "telangana", "tripura", "uttar pradesh", "uttarakhand", "west bengal",
    "andaman and nicobar islands", "chandigarh",
    "dadra and nagar haveli and daman and diu", "delhi", "jammu and kashmir",
    "ladakh", "lakshadweep", "puducherry",
}
STATE_ALIASES = {
    "orissa": "odisha", "pondicherry": "puducherry", "ncr": "delhi",
    "new delhi": "delhi", "uttaranchal": "uttarakhand", "j&k": "jammu and kashmir",
    "jk": "jammu and kashmir", "ap": "andhra pradesh", "up": "uttar pradesh",
    "mp": "madhya pradesh", "tn": "tamil nadu", "wb": "west bengal",
}
# Hindi (Devanagari) names map to the canonical English name. Without this a
# Hindi-first user who types "बिहार" - the very example the prompt offers - was
# rejected, because the validation set holds only English names. Spelling
# variants (nukta/anusvara differences, common alternates) are included.
HINDI_STATES = {
    "आंध्र प्रदेश": "andhra pradesh", "आन्ध्र प्रदेश": "andhra pradesh",
    "अरुणाचल प्रदेश": "arunachal pradesh", "असम": "assam", "आसाम": "assam",
    "बिहार": "bihar", "छत्तीसगढ़": "chhattisgarh", "छत्तीसगड़": "chhattisgarh",
    "गोवा": "goa", "गुजरात": "gujarat", "हरियाणा": "haryana",
    "हिमाचल प्रदेश": "himachal pradesh", "झारखंड": "jharkhand", "झारखण्ड": "jharkhand",
    "कर्नाटक": "karnataka", "केरल": "kerala", "केरला": "kerala",
    "मध्य प्रदेश": "madhya pradesh", "महाराष्ट्र": "maharashtra", "मणिपुर": "manipur",
    "मेघालय": "meghalaya", "मिज़ोरम": "mizoram", "मिजोरम": "mizoram",
    "नागालैंड": "nagaland", "नगालैंड": "nagaland",
    "ओडिशा": "odisha", "ओड़िशा": "odisha", "उड़ीसा": "odisha", "उडीसा": "odisha",
    "पंजाब": "punjab", "राजस्थान": "rajasthan", "सिक्किम": "sikkim",
    "तमिलनाडु": "tamil nadu", "तमिल नाडु": "tamil nadu", "तमिलनाडू": "tamil nadu",
    "तेलंगाना": "telangana", "तेलंगना": "telangana", "त्रिपुरा": "tripura",
    "उत्तर प्रदेश": "uttar pradesh", "उत्तराखंड": "uttarakhand", "उत्तराखण्ड": "uttarakhand",
    "पश्चिम बंगाल": "west bengal", "बंगाल": "west bengal",
    "अंडमान और निकोबार द्वीप समूह": "andaman and nicobar islands",
    "अंडमान और निकोबार": "andaman and nicobar islands",
    "अंडमान निकोबार": "andaman and nicobar islands",
    "चंडीगढ़": "chandigarh", "चण्डीगढ़": "chandigarh",
    "दादरा और नगर हवेली और दमन और दीव": "dadra and nagar haveli and daman and diu",
    "दादरा और नगर हवेली": "dadra and nagar haveli and daman and diu",
    "दमन और दीव": "dadra and nagar haveli and daman and diu",
    "दिल्ली": "delhi", "नई दिल्ली": "delhi", "नयी दिल्ली": "delhi",
    "जम्मू और कश्मीर": "jammu and kashmir", "जम्मू कश्मीर": "jammu and kashmir",
    "जम्मू-कश्मीर": "jammu and kashmir",
    "लद्दाख": "ladakh", "लक्षद्वीप": "lakshadweep",
    "पुडुचेरी": "puducherry", "पांडिचेरी": "puducherry", "पुदुचेरी": "puducherry",
}


def get_next_missing_field(profile: dict) -> Optional[str]:
    for f in PROFILE_FIELDS:
        val = profile.get(f)
        if val is None or val == "" or val == 0:
            return f
    return None


def parse_profile_answer(field: str, text: str):
    text = text.strip()
    if field == "name":
        name = re.sub(r'[^a-zA-Z\u0900-\u097F\s]', '', text).strip()
        if len(name) < 2:
            return None, "कृपया अपना पूरा नाम बताएं।"
        return name, None
    elif field == "age":
        nums = re.findall(r'\d+', text)
        if not nums:
            return None, "कृपया अपनी उम्र संख्या में बताएं।"
        age = int(nums[0])
        if age < 1 or age > 120:
            return None, "कृपया सही उम्र बताएं (1-120)।"
        return age, None
    elif field == "income":
        nums = re.findall(r'\d+', text.replace(",", ""))
        if not nums:
            return None, "कृपया आय राशि संख्या में बताएं।"
        income = int(nums[0])
        if income < 0:
            return None, "कृपया सही आय बताएं।"
        # A low or zero income is NOT rejected: the poorest applicants are
        # exactly who these schemes are for, and blocking them would be the
        # worst failure. Implausibly low values are flagged (not blocked) as a
        # review warning by validation.validate_income instead.
        return income, None
    elif field == "state":
        raw = text.strip()
        if len(raw) < 2:
            return None, "कृपया अपने राज्य का नाम बताएं।"
        key = re.sub(r'\s+', ' ', raw.lower()).strip()
        # Devanagari first (lower() leaves it unchanged), then English aliases.
        key = HINDI_STATES.get(key, STATE_ALIASES.get(key, key))
        if key not in INDIAN_STATES:
            return None, "कृपया भारत के किसी राज्य या केंद्र शासित प्रदेश का नाम बताएं (उदाहरण: बिहार / Bihar)।"
        # Store the canonical Title Case name so the form reads cleanly.
        return key.title(), None
    elif field == "is_income_tax_payer":
        low = text.lower().strip()
        yes = {"yes", "y", "haan", "han", "हाँ", "हां", "ha", "yep", "true", "1"}
        no = {"no", "n", "nahi", "nahin", "नहीं", "नही", "na", "nope", "false", "0"}
        # Match whole words so "no" inside a sentence still reads, but an
        # ambiguous answer is re-asked rather than guessed.
        tokens = set(re.findall(r"[\wऀ-ॿ]+", low))
        if tokens & yes:
            return "Yes", None
        if tokens & no:
            return "No", None
        return None, "कृपया 'हाँ' या 'नहीं' में उत्तर दें। (क्या आप आयकर दाता हैं?)"
    return None, "Invalid field"


async def generate_filled_form(user_id: str, scheme_id: str) -> dict:
    """MCP Tool 3: Generate a filled application form PDF with Hindi fields."""
    import uuid
    import time as _time
    from config import PDF_DIR, AGNOST_WRITE_KEY

    t0 = _time.time()
    user = await find_user(user_id)
    scheme = await prisma.scheme.find_unique(where={"id": scheme_id})
    if not user or not scheme:
        return {"success": False, "error": "User or Scheme not found"}

    # Fill from the FULL profile, not just the chat's four answers. The V2
    # profile flow maintains identity, address, bank and other fields in
    # fullProfile; profile_store.load merges fullProfile over the chat profile
    # so the official form gets every field the citizen has supplied, not only
    # name/age. (Previously this read user.profile alone, so a real form like
    # APY overlaid just name and age.)
    from dpdp import profile_store
    profile = profile_store.load(user)
    # The chat flow maps income to "income"; some forms key on "annual_income".
    if profile.get("income") and not profile.get("annual_income"):
        profile["annual_income"] = profile["income"]

    pdf_id = str(uuid.uuid4())
    pdf_path = str(PDF_DIR / f"{pdf_id}.pdf")

    # Fill onto the real published government form when one exists - the official
    # PDF is fetched and cached from its URL, then filled (AcroForm fields by
    # name, or text-overlaid beside the printed labels). Only when there is no
    # live form to fill, or the fill fails, do we synthesise a generic one. This
    # mirrors the v2 path so the chat hands the citizen the actual government
    # form, filled, rather than an app-made template.
    from pdf_generator import generate_filled_form_pdf
    from pdf_filler import fill_pdf_form
    from routes.v2 import _ensure_local_source

    ft = await prisma.formtemplate.find_first(where={"schemeName": scheme.name})
    form_fields = []
    source_pdf_path = ""
    if ft:
        form_fields = ft.extractedFields if isinstance(ft.extractedFields, list) else (
            json.loads(ft.extractedFields) if isinstance(ft.extractedFields, str) else [])
        try:
            source_pdf_path = _ensure_local_source(ft.officialPdfUrl or "")
        except Exception as e:
            logger.warning(f"Could not fetch official PDF for {scheme.name}: {e}")

    fill_method = "generated"
    if source_pdf_path:
        # A per-form coordinate template, when one exists, places every field
        # (including Yes/No ticks and choose-one options) exactly, instead of
        # the generic label-matching that can only reach a third of the fields.
        field_positions = None
        fill_values = profile
        try:
            import form_templates
            if form_templates.has_template(scheme.name):
                import fitz
                _doc = fitz.open(source_pdf_path)
                positions, extra = form_templates.positions_for(scheme.name, _doc, profile)
                _doc.close()
                if positions:
                    field_positions = positions
                    fill_values = {**profile, **extra}
        except Exception as e:
            logger.warning(f"Template positions failed for {scheme.name}: {e}")
        try:
            fr = fill_pdf_form(
                source_pdf_path=source_pdf_path, output_path=pdf_path,
                field_values=fill_values, form_fields=form_fields,
                field_positions=field_positions,
            )
            if fr.get("success"):
                fill_method = fr.get("method", "filled")
                logger.info("Filled real form for %s via %s%s (%d fields)",
                            scheme.name, fill_method,
                            " [template]" if field_positions else "",
                            fr.get("filled_count", 0))
        except Exception as e:
            logger.warning(f"Real-form fill failed for {scheme.name}: {e}")

    if fill_method == "generated":
        generate_filled_form_pdf(
            profile=profile, scheme_name=scheme.name,
            scheme_criteria=scheme.eligibilityCriteriaText,
            output_path=pdf_path,
        )

    # Encrypt at rest, and bind the document to the citizen who owns it.
    from dpdp import file_vault, ownership
    file_vault.encrypt_in_place(pdf_path)
    await ownership.record_owner(pdf_id, user_id, ownership.ArtefactKind.PDF)

    pdf_url = f"/api/pdf/{pdf_id}"

    try:
        await prisma.application.create(data={
            "userId": user_id, "schemeId": scheme_id,
            "status": "generated", "formUrl": pdf_url,
        })
    except Exception as e:
        logger.error(f"Application create failed: {e}\n{traceback.format_exc()}")

    latency = int((_time.time() - t0) * 1000)
    if AGNOST_WRITE_KEY:
        try:
            import agnost
            agnost.track(
                user_id=user_id, agent_name="nagarik_tool",
                input=scheme.name, output=pdf_url,
                properties={"tool": "generate_filled_form", "scheme_id": scheme_id, "pdf_id": pdf_id},
                success=True, latency=latency,
            )
        except Exception:
            pass

    return {"success": True, "pdf_url": pdf_url, "pdf_id": pdf_id,
            "scheme_name": scheme.name, "user_name": profile.get("name", "")}


async def profiler_agent_respond(user_id: str, content: str) -> Optional[dict]:
    """Profiler Agent via Prisma: checks User.profile, asks ONE question at a time.
    Returns None if profile is complete."""
    user = await find_user(user_id)
    if not user:
        return None

    # Evaluate completeness against the FULL profile (fullProfile + basic), not
    # just the basic record. A citizen who already has these details - a demo
    # citizen, or anyone who finished the V2 flow - must NOT be interviewed
    # again: re-asking would overwrite a consistent profile with a few partial
    # answers, and eligibility (which reads the full profile) would then
    # contradict the summary - e.g. a man shown eligible for a maternity scheme
    # because the stored gender never changed. We ask only for fields that are
    # genuinely missing from everything we know.
    from dpdp import profile_store
    profile = profile_store.load(user)
    # fullProfile stores the annual figure as `annual_income`; the intake uses
    # `income`. Mirror it so a known income is never re-asked.
    if profile.get("income") in (None, "", 0) and profile.get("annual_income") not in (None, "", 0):
        profile["income"] = profile["annual_income"]

    if profile.get("_complete"):
        return None

    pending = get_next_missing_field(profile)
    if not pending:
        basic = profile_store.load_basic(user)
        await prisma.user.update(where={"id": user_id}, data={
            "profile": json.dumps({**basic, **profile, "_complete": True}, ensure_ascii=False)
        })
        return None

    low = content.lower().strip()
    is_greeting = any(w in low for w in ["hello", "hi", "namaste", "नमस्ते", "हैलो", "start"])

    last_bot_logs = await prisma.chatlog.find_many(
        where={"userId": user_id, "sender": "agent"},
        order={"timestamp": "desc"}, take=1,
    )
    asked_field = ""
    if last_bot_logs:
        try:
            last_msg = json.loads(last_bot_logs[0].message)
            asked_field = last_msg.get("profiler_field", "")
        except (json.JSONDecodeError, TypeError, KeyError):
            pass

    if is_greeting or not asked_field:
        greeting = "नमस्ते! मैं नागरिक सहायक हूँ।\nआपकी पात्रता जांचने के लिए मुझे कुछ जानकारी चाहिए।\n\n"
        return {
            "content": greeting + PROFILER_QUESTIONS[pending],
            "tool_calls": [], "type": "profiler", "profiler_field": pending,
        }

    if asked_field in PROFILE_FIELDS:
        value, error = parse_profile_answer(asked_field, content)
        if error:
            return {
                "content": error + "\n\n" + PROFILER_QUESTIONS[asked_field],
                "tool_calls": [], "type": "profiler", "profiler_field": asked_field,
            }

        profile[asked_field] = value
        await prisma.user.update(where={"id": user_id}, data={
            "profile": json.dumps(profile, ensure_ascii=False)
        })

        next_field = get_next_missing_field(profile)
        if not next_field:
            profile["_complete"] = True
            await prisma.user.update(where={"id": user_id}, data={
                "profile": json.dumps(profile, ensure_ascii=False)
            })

            await search_schemes_prisma("scholarship eligibility")
            matcher_result = await eligibility_matcher_prisma(user_id)

            pdf_urls = []
            eligible_results = [r for r in matcher_result.get("results", []) if r["eligible"]]
            for er in eligible_results:
                if er.get("scheme_id"):
                    form_result = await generate_filled_form(user_id, er["scheme_id"])
                    if form_result.get("success"):
                        pdf_urls.append({"pdf_url": form_result["pdf_url"], "scheme_name": er["scheme"]})

            reply = "प्रोफाइल पूरी हो गई!\n\n"
            reply += f"नाम: {profile.get('name', '')} | उम्र: {profile.get('age', '')} वर्ष\n"
            reply += f"सालाना आय: ₹{profile.get('income', 0):,} | राज्य: {profile.get('state', '')}\n\n"
            reply += "पात्रता जांच पूरी हुई!\n\n"
            for r in matcher_result.get("results", []):
                icon = "+" if r["eligible"] else "-"
                reply += f"[{icon}] {r['scheme']}: {'पात्र' if r['eligible'] else 'अपात्र'}\n"
                reply += f"    कारण: {r['reason']}\n"
                if r["eligible"] and r.get("benefit"):
                    reply += f"    लाभ: {r['benefit']}\n"
                reply += "\n"
            if pdf_urls:
                reply += f"{len(pdf_urls)} भरे हुए आवेदन फॉर्म तैयार हैं! नीचे डाउनलोड करें।"

            tool_progress = [
                {"step": "reading_pdf", "text_hi": "विद्यासिरी छात्रवृत्ति PDF पढ़ रहे हैं...", "text_en": "Reading Vidyasiri Scholarship PDF..."},
                {"step": "checking_eligibility", "text_hi": "पात्रता मानदंड जांच रहे हैं...", "text_en": "Checking eligibility criteria..."},
                {"step": "generating_form", "text_hi": "भरा हुआ आवेदन फॉर्म तैयार कर रहे हैं...", "text_en": "Generating filled application form..."},
            ]

            return {
                "content": reply,
                "tool_calls": [{
                    "tool_name": "eligibility_matcher",
                    "tool_input": matcher_result.get("tool_input", {}),
                    "documents_scanned": matcher_result.get("documents_scanned", []),
                    "match_found": matcher_result.get("match_found", False),
                    "results": matcher_result.get("results", []),
                }],
                "type": "profiler_complete", "profiler_field": "",
                "eligibility_results": matcher_result.get("results", []),
                "pdf_url": pdf_urls[0]["pdf_url"] if pdf_urls else "",
                "pdf_urls": pdf_urls, "tool_progress": tool_progress,
            }
        else:
            confirm = ""
            if asked_field == "name":
                confirm = f"धन्यवाद, {value}!\n\n"
            elif asked_field == "age":
                confirm = f"उम्र: {value} वर्ष। ठीक है।\n\n"
            elif asked_field == "income":
                confirm = f"सालाना आय: ₹{value:,}। ठीक है।\n\n"
            return {
                "content": confirm + PROFILER_QUESTIONS[next_field],
                "tool_calls": [], "type": "profiler", "profiler_field": next_field,
            }

    return {
        "content": PROFILER_QUESTIONS[pending],
        "tool_calls": [], "type": "profiler", "profiler_field": pending,
    }
