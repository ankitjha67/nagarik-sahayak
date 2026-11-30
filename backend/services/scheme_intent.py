"""Detect when a citizen names a scheme they want to apply for.

The chat's base intake only asks the generic eligibility questions (name, age,
income, state, income-tax). When a citizen says "I want to apply for Atal Pension
Yojana" - especially one whose profile is already complete - they should be taken
straight into that scheme's application: check eligibility and collect the form's
fields. This maps free text (Hindi or English, however loosely) to a catalogue
scheme name, and builds the ``profiler_complete`` response the frontend uses to
hand the citizen to the SmartProfiler collection for that scheme.
"""
from typing import Optional, Tuple

# (canonical catalogue name, Hindi name, [aliases]). Ordered so the schemes with
# real fillable forms are matched first. Aliases are matched case-insensitively
# as substrings, so each should be specific enough not to fire by accident.
_SCHEMES = [
    ("Atal Pension Yojana", "अटल पेंशन योजना",
     ["atal pension", "atal penshan", "apy", "अटल पेंशन", "अटल पेन्शन", "pension yojana", "पेंशन योजना"]),
    ("Pradhan Mantri Ujjwala Yojana", "प्रधानमंत्री उज्ज्वला योजना",
     ["ujjwala", "ujwala", "उज्ज्वला", "उज्जवला", "lpg connection", "gas connection", "गैस कनेक्शन"]),
    ("Sukanya Samriddhi Yojana", "सुकन्या समृद्धि योजना",
     ["sukanya", "सुकन्या", "samriddhi", "समृद्धि", "girl child account", "बेटी बचत"]),
    ("Pradhan Mantri Matru Vandana Yojana", "प्रधानमंत्री मातृ वंदना योजना",
     ["matru vandana", "मातृ वंदना", "pmmvy", "maternity benefit", "मातृत्व"]),
    ("PM-KISAN Samman Nidhi", "पीएम-किसान सम्मान निधि",
     ["pm-kisan", "pm kisan", "pmkisan", "kisan samman", "किसान सम्मान", "किसान निधि",
      "पीएम किसान", "पीएम-किसान", "किसान सम्मान निधि", "farmer scheme", "किसान"]),
    ("Ayushman Bharat PM-JAY", "आयुष्मान भारत पीएम-जेएवाई",
     ["ayushman", "आयुष्मान", "pm-jay", "pmjay", "pm jay", "golden card", "आयुष्मान कार्ड"]),
]

# A scheme name in the message is itself strong intent; these words only help for
# borderline phrasings and are not required.
APPLY_SIGNALS = [
    "apply", "application", "आवेदन", "form", "फॉर्म", "भरना", "भरनी", "want", "चाहिए",
    "चाहता", "चाहती", "register", "enrol", "enroll", "sign up", "avedan",
]


def detect_apply_scheme(content: str) -> Optional[Tuple[str, str]]:
    """Return (canonical_name, hindi_name) if the message names a scheme, else None."""
    if not content:
        return None
    low = content.lower()
    for en, hi, aliases in _SCHEMES:
        if en.lower() in low or hi in content or any(a in low for a in aliases):
            return en, hi
    return None


def scheme_apply_response(en_name: str, hi_name: str) -> dict:
    """A ``profiler_complete`` message that routes the citizen into the
    SmartProfiler collection for this scheme. Eligibility is confirmed honestly
    at generation time by the application guard; here we simply start the flow
    the citizen asked for."""
    content = (
        f"ठीक है! {hi_name} के लिए आवेदन शुरू करते हैं।\n"
        f"आपके फॉर्म के लिए कुछ ज़रूरी जानकारी चाहिए — एक-एक करके पूछते हैं।\n\n"
        f"Let's apply for {en_name}. I'll collect the details this form needs, "
        f"one at a time, and fill the official PDF for you."
    )
    return {
        "content": content,
        "type": "profiler_complete",
        "profiler_field": "",
        "eligibility_results": [{
            "scheme": en_name,
            "scheme_hi": hi_name,
            "eligible": True,
            "reason": "आपने इस योजना के लिए आवेदन चुना — विवरण भरते हुए पात्रता जाँची जाएगी। "
                      "/ You chose to apply; eligibility is verified as the form is filled.",
            "reasons": [],
            "benefit": "",
        }],
        "pdf_url": "",
        "pdf_urls": [],
        "tool_calls": [],
        "tool_progress": [],
    }
