from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from app.routes.profile import user_profiles

router = APIRouter()

user_journeys: dict = {}

# Life event triggers
LIFE_EVENT_TRIGGERS = {
    "home_loan":     ["home loan", "home loan interest", "housing loan", "property loan", "buy house", "buy flat"],
    "new_job":       ["salary", "new job", "job change", "increment", "appraisal", "ctc"],
    "marriage":      ["marriage", "wedding", "getting married", "spouse"],
    "baby":          ["baby", "child", "newborn", "maternity", "paternity"],
    "tax_saving":    ["save tax", "tax saving", "80c", "itr", "income tax"],
    "retirement":    ["retire", "retirement", "pension", "corpus"],
    "investment":    ["invest", "mutual fund", "sip", "stocks", "equity"]
}

LIFE_EVENT_PRODUCTS = {
    "home_loan":  {"service": "ET Home Loan Partner — HDFC Ltd", "reason": "You seem interested in home loans. Get the best rates through ET's partner HDFC.", "action": "Check Home Loan Rates"},
    "new_job":    {"service": "ET Money SIP", "reason": "New job? Perfect time to start investing. Begin a SIP with ET Money.", "action": "Start Your SIP"},
    "marriage":   {"service": "ET Wealth — Joint Financial Planning", "reason": "Planning finances together? ET Wealth can help you optimize as a couple.", "action": "Plan Together"},
    "baby":       {"service": "ET Money — Child Education Plan", "reason": "A new baby means planning for education. Start early with ET Money.", "action": "Plan Child's Future"},
    "tax_saving": {"service": "ET Wealth Tax Planner", "reason": "Save more tax with ET Wealth's personalized tax planning tool.", "action": "Calculate Tax Savings"},
    "retirement": {"service": "ET Money NPS", "reason": "Planning retirement? NPS through ET Money gives tax benefits and corpus growth.", "action": "Open NPS Account"},
    "investment": {"service": "ET Money Mutual Funds", "reason": "Start investing with zero commission mutual funds through ET Money.", "action": "Start Investing"}
}

class JourneyEvent(BaseModel):
    user_id: str
    event_type: str
    content_id: Optional[str] = None
    content_title: Optional[str] = None
    category: Optional[str] = None
    search_query: Optional[str] = None

class JourneyResponse(BaseModel):
    user_id: str
    message: str
    total_events: int
    life_event_detected: Optional[str] = None
    triggered_offer: Optional[dict] = None

def detect_life_event(text: str) -> Optional[str]:
    if not text:
        return None
    text_lower = text.lower()
    for event, keywords in LIFE_EVENT_TRIGGERS.items():
        for keyword in keywords:
            if keyword in text_lower:
                return event
    return None

@router.post("/track", response_model=JourneyResponse)
def track_event(event: JourneyEvent):

    if event.user_id not in user_journeys:
        user_journeys[event.user_id] = {
            "events":          [],
            "categories":      {},
            "stage":           "beginner",
            "life_events":     [],
            "triggered_offers": []
        }

    journey = user_journeys[event.user_id]

    journey["events"].append({
        "type":        event.event_type,
        "title":       event.content_title,
        "category":    event.category,
        "search":      event.search_query,
        "timestamp":   datetime.now().isoformat()
    })

    if event.category:
        journey["categories"][event.category] = journey["categories"].get(event.category, 0) + 1

    total_events = len(journey["events"])
    if total_events >= 20:
        journey["stage"] = "advanced"
    elif total_events >= 10:
        journey["stage"] = "intermediate"
    else:
        journey["stage"] = "beginner"

    if len(journey["events"]) > 50:
        journey["events"] = journey["events"][-50:]

    # Detect life event from search query or content title
    search_text = f"{event.search_query or ''} {event.content_title or ''}"
    life_event = detect_life_event(search_text)
    triggered_offer = None

    if life_event and life_event not in journey["life_events"]:
        journey["life_events"].append(life_event)
        triggered_offer = LIFE_EVENT_PRODUCTS.get(life_event)
        if triggered_offer:
            journey["triggered_offers"].append({
                "event":   life_event,
                "offer":   triggered_offer,
                "time":    datetime.now().isoformat()
            })

    return {
        "user_id":              event.user_id,
        "message":              "Event tracked successfully",
        "total_events":         total_events,
        "life_event_detected":  life_event,
        "triggered_offer":      triggered_offer
    }

@router.get("/{user_id}")
def get_journey(user_id: str):
    if user_id not in user_journeys:
        return {
            "user_id":         user_id,
            "stage":           "beginner",
            "total_events":    0,
            "top_interests":   [],
            "recent_events":   [],
            "categories":      {},
            "life_events":     [],
            "active_offers":   []
        }

    journey = user_journeys[user_id]
    top_interests = sorted(
        journey["categories"].items(),
        key=lambda x: x[1],
        reverse=True
    )[:3]

    return {
        "user_id":       user_id,
        "stage":         journey["stage"],
        "total_events":  len(journey["events"]),
        "top_interests": [k for k, v in top_interests],
        "recent_events": journey["events"][-5:],
        "categories":    journey["categories"],
        "life_events":   journey["life_events"],
        "active_offers": journey.get("triggered_offers", [])[-3:]
    }

@router.get("/stage/{user_id}")
def get_user_stage(user_id: str):
    if user_id not in user_journeys:
        return {"user_id": user_id, "stage": "beginner"}
    return {
        "user_id": user_id,
        "stage":   user_journeys[user_id]["stage"]
    }

@router.post("/detect-intent")
def detect_intent(event: JourneyEvent):
    search_text = f"{event.search_query or ''} {event.content_title or ''}"
    life_event  = detect_life_event(search_text)
    offer       = LIFE_EVENT_PRODUCTS.get(life_event) if life_event else None
    return {
        "user_id":     event.user_id,
        "query":       search_text,
        "intent":      life_event,
        "offer":       offer,
        "message":     f"Life event detected: {life_event}" if life_event else "No specific life event detected"
    }