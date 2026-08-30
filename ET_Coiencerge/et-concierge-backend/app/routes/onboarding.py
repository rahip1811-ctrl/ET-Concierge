from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional
from app.services.llm import create_chain
from app.routes.profile import user_profiles

router = APIRouter()

onboarding_sessions: dict = {}

# Track lapsed users
lapsed_users: dict = {
    "lapsed1": {
        "name": "Vikram Singh",
        "last_plan": "purchased",
        "lapsed_days": 90,
        "previous_interests": ["markets", "small_cap", "webinars"],
        "previous_goal": "grow_wealth"
    }
}

class OnboardingMessage(BaseModel):
    user_id: str
    message: str
    step: Optional[int] = 0

class OnboardingResponse(BaseModel):
    response: str
    step: int
    completed: bool
    profile: Optional[dict] = None
    is_returning: Optional[bool] = False

@router.post("/chat", response_model=OnboardingResponse)
def onboarding_chat(req: OnboardingMessage):

    # Check if lapsed Prime user
    if req.user_id in lapsed_users and req.step == 0:
        lapsed = lapsed_users[req.user_id]
        chain = create_chain("""You are ET Concierge welcoming back a lapsed ET Prime subscriber.

User: {name}
Days since lapse: {days}
Previous interests: {interests}
Previous goal: {goal}

Write a warm, personalized re-engagement message in 3-4 sentences:
1. Welcome them back by name
2. Mention what NEW content/features they missed
3. Give ONE specific reason to re-subscribe based on their interests
4. Do NOT mention competitor platforms
5. End with a soft call to action

Message:""")

        response = chain.invoke({
            "name":      lapsed["name"],
            "days":      lapsed["lapsed_days"],
            "interests": ", ".join(lapsed["previous_interests"]),
            "goal":      lapsed["previous_goal"]
        })

        # Auto restore their profile
        user_profiles[req.user_id] = {
            "user_id":          req.user_id,
            "name":             lapsed["name"],
            "user_type":        "investor",
            "interests":        lapsed["previous_interests"],
            "financial_goal":   lapsed["previous_goal"],
            "experience_level": "intermediate",
            "plan":             "not_purchased"
        }

        return {
            "response":     response,
            "step":         99,
            "completed":    True,
            "profile":      user_profiles[req.user_id],
            "is_returning": True
        }

    # New user onboarding — 3 turns only
    if req.user_id not in onboarding_sessions:
        onboarding_sessions[req.user_id] = {
            "step":             0,
            "name":             None,
            "user_type":        None,
            "interests":        [],
            "financial_goal":   None,
            "experience_level": "beginner",
            "plan":             "not_purchased",
            "messages":         []
        }

    session = onboarding_sessions[req.user_id]
    session["messages"].append({"role": "user", "content": req.message})
    step = session["step"]

    # TURN 1 — Welcome + ask name + type in one go
    if step == 0:
        response = """Welcome to ET Concierge! I am your personal AI guide to everything Economic Times offers.

To personalize your experience, tell me:
1. What is your name?
2. Which best describes you?
   A. Student — Learning about investing
   B. Investor — Actively investing
   C. Professional — Managing wealth and tax

Reply like: "Rahi, B" """
        session["step"] = 1

    # TURN 2 — Save name+type, ask goal + interests
    elif step == 1:
        parts = req.message.split(",")
        session["name"] = parts[0].strip() if parts else "Friend"
        type_map = {"a": "student", "b": "investor", "c": "professional"}
        user_letter = parts[1].strip().lower() if len(parts) > 1 else "b"
        session["user_type"] = type_map.get(user_letter, "investor")

        response = f"""Nice to meet you, {session['name']}!

Two quick questions:

1. What is your main financial goal?
   A. Start investing
   B. Save tax
   C. Grow wealth
   D. Save money
   E. Plan retirement

2. Do you have ET Prime?
   Y. Yes — I am a Prime member
   N. No — I am on free plan

Reply like: "C, N" """
        session["step"] = 2

    # TURN 3 — Save goal + plan, complete onboarding with AI welcome
    elif step == 2:
        parts = req.message.split(",")
        goal_map = {
            "a": "start_investing",
            "b": "save_tax",
            "c": "grow_wealth",
            "d": "save_money",
            "e": "retirement"
        }
        goal_letter = parts[0].strip().lower() if parts else "c"
        session["financial_goal"] = goal_map.get(goal_letter, "grow_wealth")

        plan_letter = parts[1].strip().lower() if len(parts) > 1 else "n"
        session["plan"] = "purchased" if plan_letter == "y" else "not_purchased"

        # Set interests based on goal
        interest_map = {
            "start_investing": ["mutual_funds", "stocks", "personal_finance"],
            "save_tax":        ["tax_planning", "mutual_funds", "personal_finance"],
            "grow_wealth":     ["stocks", "mutual_funds", "market_news"],
            "save_money":      ["personal_finance", "mutual_funds"],
            "retirement":      ["personal_finance", "tax_planning", "stocks"]
        }
        session["interests"] = interest_map.get(session["financial_goal"], ["stocks", "mutual_funds"])

        # Save profile
        profile = {
            "user_id":          req.user_id,
            "name":             session["name"],
            "user_type":        session["user_type"],
            "interests":        session["interests"],
            "financial_goal":   session["financial_goal"],
            "experience_level": session["experience_level"],
            "plan":             session["plan"]
        }
        user_profiles[req.user_id] = profile

        # AI generates personalized welcome
        chain = create_chain("""You are ET Concierge completing user onboarding.

User: {name}
Type: {user_type}
Goal: {goal}
Plan: {plan}

Write a personalized 3-4 sentence welcome:
1. Address by name
2. Confirm their goal
3. Suggest 2 specific ET products that help them
4. Tell them their personalized dashboard is ready

If plan is not_purchased suggest ET Prime upgrade briefly.

⚠️ Disclaimer: ET Concierge provides AI-powered guidance for informational purposes only. This is not licensed financial advice. Please consult a SEBI-registered advisor for investment decisions.

Welcome:""")

        ai_welcome = chain.invoke({
            "name":      session["name"],
            "user_type": session["user_type"],
            "goal":      session["financial_goal"].replace("_", " "),
            "plan":      session["plan"]
        })

        return {
            "response":     ai_welcome,
            "step":         3,
            "completed":    True,
            "profile":      profile,
            "is_returning": False
        }

    return {
        "response":     response,
        "step":         session["step"],
        "completed":    False,
        "profile":      None,
        "is_returning": False
    }

@router.get("/status/{user_id}")
def onboarding_status(user_id: str):
    if user_id in user_profiles:
        return {"completed": True, "profile": user_profiles[user_id]}
    return {"completed": False, "profile": None}

@router.get("/lapsed/{user_id}")
def check_lapsed(user_id: str):
    if user_id in lapsed_users:
        return {
            "is_lapsed": True,
            "user":      lapsed_users[user_id]
        }
    return {"is_lapsed": False}