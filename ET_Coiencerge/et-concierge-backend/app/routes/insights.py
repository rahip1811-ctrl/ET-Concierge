from fastapi import APIRouter
from app.routes.profile import user_profiles
from fastapi import HTTPException

router = APIRouter()

GOAL_INSIGHTS = {
    "start_investing": [
        "Start a SIP of at least Rs 500 per month in an index fund today.",
        "Open a free Zerodha or Groww account to begin your investing journey.",
        "Invest in Nifty 50 index fund for safe long term growth.",
        "Do not try to time the market — consistency beats timing every time."
    ],
    "save_tax": [
        "Invest Rs 1.5 lakh in ELSS mutual fund to save up to Rs 46800 in tax.",
        "Open a PPF account for guaranteed tax free returns.",
        "Contribute to NPS for an extra Rs 50000 deduction under 80CCD.",
        "Buy a term insurance plan — premium is tax deductible under 80C."
    ],
    "grow_wealth": [
        "Allocate 70 percent in equity, 20 percent in debt, 10 percent in gold.",
        "Increase your SIP amount by 10 percent every year.",
        "Reinvest all dividends instead of withdrawing them.",
        "Review and rebalance your portfolio every 12 months."
    ],
    "save_money": [
        "Follow the 50-30-20 rule — 50 percent needs, 30 percent wants, 20 percent savings.",
        "Track every expense for one month using any free app.",
        "Cancel unused subscriptions — they silently drain your wallet.",
        "Cook at home 5 days a week and cut food delivery expenses."
    ],
    "retirement": [
        "Start NPS contribution as early as possible for maximum corpus.",
        "Never withdraw your PF — let it compound until retirement.",
        "Target a retirement corpus of at least 25 times your annual expenses.",
        "Consider Sovereign Gold Bonds as part of your retirement portfolio."
    ]
}

USER_TYPE_TIPS = {
    "student": [
        "You have the most powerful advantage — time. Start investing even Rs 500 today.",
        "Learn about personal finance before you earn big. Knowledge compounds too.",
        "Avoid credit card debt completely — it charges 36 percent interest per year."
    ],
    "investor": [
        "Do not check your portfolio every day — it leads to emotional decisions.",
        "Keep 6 months of expenses as emergency fund before investing more.",
        "Avoid stock tips from social media — do your own research always."
    ],
    "professional": [
        "Maximize your 80C limit every financial year without fail.",
        "Get a health insurance cover of at least Rs 10 lakh for your family.",
        "Make a will and nominate beneficiaries for all your investments."
    ],
    "all": [
        "Financial freedom is a journey — start small but start today.",
        "Never put all your eggs in one basket — diversify always."
    ]
}

@router.get("/{user_id}")
def get_insights(user_id: str):

    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail=f"User '{user_id}' not found. Complete onboarding first."
        )

    profile    = user_profiles[user_id]
    user_type  = profile["user_type"]
    goal       = profile["financial_goal"]
    experience = profile["experience_level"]

    goal_tips  = GOAL_INSIGHTS.get(goal, [])
    user_tips  = USER_TYPE_TIPS.get(user_type, USER_TYPE_TIPS["all"])

    return {
        "user_id":              user_id,
        "user_type":            user_type,
        "financial_goal":       goal,
        "experience_level":     experience,
        "goal_based_insights":  goal_tips,
        "profile_based_tips":   user_tips,
        "summary": f"Based on your goal to {goal.replace('_', ' ')}, here are your top action items."
    }