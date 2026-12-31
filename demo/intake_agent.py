#!/usr/bin/env python3
"""
WhatsApp AI Sales Agent — DEMO.

A from-scratch, dependency-free demonstration of the conversation engine
behind an AI sales agent: a field-by-field intake state machine with
language locking, mid-intake question handling, human handover, and
structured order capture.

Everything external is a stub:
  * WhatsApp transport  -> console print / return value
  * LLM                 -> deterministic rule-based replies (swap in any
                           provider behind `llm_reply`)
  * Order storage       -> in-memory list + a JSON line on stdout
  * Manager notify      -> console print

No credentials, no endpoints, no production logic. Demo data only.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field as dc_field

# ---------------------------------------------------------------------------
# Configuration: a generic demo business (car shipping) with a fixed intake.
# ---------------------------------------------------------------------------

FIELDS = [
    {"key": "car_type",  "ar": "ما نوع السيارة؟",            "en": "What is the car type?"},
    {"key": "route",     "ar": "من أين وإلى أين الشحن؟",      "en": "From where to where is the shipping?"},
    {"key": "ship_type", "ar": "هل الشحن تسفير سياحي أم تصدير نهائي؟", "en": "Is it tourist export or final export?"},
    {"key": "date",      "ar": "ما التاريخ المفضل للشحن؟",   "en": "What is your preferred shipping date?"},
    {"key": "name",      "ar": "ما اسمك الكريم؟",             "en": "What is your name?"},
    {"key": "phone",     "ar": "ما رقم هاتفك للتواصل؟",      "en": "What is your contact phone number?"},
]

KB = {  # tiny knowledge base for mid-intake side questions
    "location": {
        "ar": "موقعنا في المنطقة الصناعية — يصلك العنوان التفصيلي مع تأكيد الحجز.",
        "en": "We are located in the industrial area — the detailed address is sent with your booking confirmation.",
    },
    "price": {  # guardrail: never invent a price
        "ar": "يؤكد فريقنا السعر النهائي بعد اكتمال البيانات، قبل أي التزام منك.",
        "en": "Our team confirms the final price once your details are complete, before any commitment from you.",
    },
}

HANDOVER_WORDS = ("موظف", "بشري", "human", "agent", "representative")
RELEASE_WORDS = ("خدمني انت", "لا حاجة", "no need", "you can serve me", "you can help me")
SKIP_WORDS = ("تخطي", "لاحقا", "لاحقاً", "skip", "later")
# An opening intent/greeting ("I want to ship my car", "مرحبا") is not an
# answer to the first field — it starts the intake instead of filling it.
OPENER_WORDS = ("مرحبا", "هلا", "سلام", "أريد", "اريد", "بدي", "شحن سيارت",
                "hello", "hi", "i want", "ship my car", "shipping")


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

@dataclass
class Session:
    customer_id: str
    lang: str = "ar"
    answers: dict = dc_field(default_factory=dict)
    pending_idx: int = 0
    handed_over: bool = False
    done: bool = False


# ---------------------------------------------------------------------------
# Provider stubs (replace with real integrations in a real deployment)
# ---------------------------------------------------------------------------

def llm_reply(session: Session, text: str) -> str | None:
    """Deterministic stand-in for an LLM: answers known side questions."""
    t = text.lower()
    if any(w in t for w in ("موقع", "عنوان", "location", "address", "where")):
        return KB["location"][session.lang]
    if any(w in t for w in ("سعر", "كم", "price", "cost", "how much")):
        return KB["price"][session.lang]
    return None


def save_order(session: Session) -> dict:
    order = {"customer": session.customer_id, **session.answers}
    print("[STORE] order ->", json.dumps(order, ensure_ascii=False))
    return order


def notify_manager(order: dict) -> None:
    print("[MANAGER] new order:", json.dumps(order, ensure_ascii=False))


# ---------------------------------------------------------------------------
# Conversation engine
# ---------------------------------------------------------------------------

def detect_lang(text: str, current: str) -> str:
    t = text.lower()
    if "english" in t:
        return "en"
    if "عربي" in text or "arabic" in t:
        return "ar"
    return current


def ask(session: Session) -> str:
    f = FIELDS[session.pending_idx]
    return f[session.lang]


def handle(session: Session, text: str) -> str:
    """Process one inbound message and return the reply text."""
    text = text.strip()
    session.lang = detect_lang(text, session.lang)

    # --- handover lifecycle -------------------------------------------------
    if any(w in text.lower() for w in HANDOVER_WORDS) and not session.handed_over:
        session.handed_over = True
        return ("حسناً، تم تحويلك إلى أحد الموظفين وسيتابع معك قريباً."
                if session.lang == "ar"
                else "Of course, I have transferred you to a team member who will follow up shortly.")
    if session.handed_over:
        if any(w in text.lower() for w in RELEASE_WORDS):
            session.handed_over = False
            return (("حاضر، أكمل معك أنا. " + ask(session))
                    if session.lang == "ar"
                    else "Sure, I will continue with you. " + ask(session))
        return ("طلبك عند الموظف الآن، وسيرد عليك في أقرب وقت."
                if session.lang == "ar"
                else "Your request is with the team now; they will reply as soon as possible.")

    if session.done:
        return ("طلبك مسجل عندنا. هل تريد إضافة أي شيء آخر؟"
                if session.lang == "ar"
                else "Your order is recorded. Would you like to add anything else?")

    # --- mid-intake side question ------------------------------------------
    side = llm_reply(session, text)
    is_answer = session.pending_idx < len(FIELDS) and len(text) > 0 and side is None
    if side is not None and not _looks_like_field_answer(session, text):
        return side + "\n" + ask(session)

    # --- opening intent / greeting: start, do not record --------------------
    if session.pending_idx == 0 and not session.answers:
        if any(w in text.lower() for w in OPENER_WORDS):
            return ask(session)

    # --- record the pending field ------------------------------------------
    if session.pending_idx < len(FIELDS):
        key = FIELDS[session.pending_idx]["key"]
        if text.lower() not in SKIP_WORDS:
            session.answers[key] = text
        session.pending_idx += 1

    if session.pending_idx < len(FIELDS):
        return ask(session)

    # --- complete ------------------------------------------------------------
    session.done = True
    order = save_order(session)
    notify_manager(order)
    return ("شكراً! اكتملت بيانات طلبك وسيتواصل معك فريقنا للتأكيد."
            if session.lang == "ar"
            else "Thank you! Your order details are complete and our team will contact you to confirm.")


def _looks_like_field_answer(session: Session, text: str) -> bool:
    """Heuristic for the demo: very short replies are treated as answers."""
    return len(text.split()) <= 4 and "؟" not in text and "?" not in text


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

DEMO_SCRIPT = [
    "مرحبا، أريد شحن سيارتي",
    "تويوتا لاندكروزر",
    "من دبي إلى الرياض",
    "كم السعر؟",                    # side question -> KB answer, then re-ask
    "تسفير سياحي",
    "الخميس القادم",
    "أبو محمد",
    "05xxxxxxxx",                   # fictional placeholder, not a real number
]


def run_demo() -> None:
    s = Session(customer_id="demo-customer")
    print("BOT:", "أهلاً بك! " + ask(s))
    for msg in DEMO_SCRIPT:
        print("CUSTOMER:", msg)
        print("BOT:", handle(s, msg))
    print("\nFinal answers:", json.dumps(s.answers, ensure_ascii=False))


def run_interactive() -> None:
    s = Session(customer_id="console-user")
    print("BOT:", "أهلاً بك! " + ask(s))
    while not s.done:
        try:
            msg = input("YOU: ")
        except EOFError:
            break
        print("BOT:", handle(s, msg))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        run_demo()
    else:
        run_interactive()
