from app.routes.profile import user_profiles
from app.routes.journey import user_journeys
from app.services.llm import create_chain

CROSSSELL_RULES = {
    "not_purchased": {
        "stocks": {
            "service": "ET Prime",
            "reason":  "You read a lot of market content. ET Prime gives you deeper analysis and expert picks.",
            "action":  "Upgrade to ET Prime"
        },
        "mutual_funds": {
            "service": "ET Money",
            "reason":  "Start investing directly through ET Money with zero commission mutual funds.",
            "action":  "Open ET Money Account"
        },
        "tax_planning": {
            "service": "ET Wealth Tax Tool",
            "reason":  "Save more tax with ET Wealth personalized tax planning tool.",
            "action":  "Calculate Tax Savings"
        },
        "personal_finance": {
            "service": "ET Masterclass",
            "reason":  "Level up your financial knowledge with ET Masterclass courses.",
            "action":  "Explore Masterclass"
        },
        "market_news": {
            "service": "ET Markets",
            "reason":  "Stay updated with live market news and analysis on ET Markets.",
            "action":  "Visit ET Markets"
        }
    },
    "purchased": {
        "stocks": {
            "service": "ET Markets Options Tools",
            "reason":  "You are ready for advanced trading. Try ET Markets options analysis tools.",
            "action":  "Explore Options Tools"
        },
        "mutual_funds": {
            "service": "ET Prime Industry Reports",
            "reason":  "Get exclusive industry reports to make better investment decisions.",
            "action":  "Read Industry Reports"
        },
        "tax_planning": {
            "service": "ET Corporate Events",
            "reason":  "Network with top finance professionals at ET summits and events.",
            "action":  "View Upcoming Events"
        },
        "personal_finance": {
            "service": "ET Wealth Magazine",
            "reason":  "Get weekly in-depth wealth management advice from ET Wealth.",
            "action":  "Subscribe to ET Wealth"
        },
        "market_news": {
            "service": "ET Now Live",
            "reason":  "Watch live market coverage and expert interviews on ET Now.",
            "action":  "Watch ET Now"
        }
    }
}

def get_crosssell_suggestions(user_id: str) -> list:
    suggestions = []
    if user_id not in user_profiles:
        return suggestions

    profile   = user_profiles[user_id]
    plan      = profile.get("plan", "not_purchased")
    interests = profile.get("interests", [])

    journey = user_journeys.get(user_id, {})
    top_categories = sorted(
        journey.get("categories", {}).items(),
        key=lambda x: x[1],
        reverse=True
    )[:2]
    top_category_names = [k for k, v in top_categories]
    all_interests = list(set(interests + top_category_names))
    rules = CROSSSELL_RULES.get(plan, CROSSSELL_RULES["not_purchased"])

    for interest in all_interests:
        if interest in rules:
            suggestion = rules[interest].copy()
            suggestion["interest"] = interest
            suggestions.append(suggestion)

    return suggestions[:3]

def get_ai_crosssell(user_id: str) -> str:
    if user_id not in user_profiles:
        return "Complete onboarding to get personalized recommendations."

    profile     = user_profiles[user_id]
    suggestions = get_crosssell_suggestions(user_id)

    if not suggestions:
        return "Explore ET Prime for premium financial insights."

    suggestions_text = "\n".join([
        f"- {s['service']}: {s['reason']}"
        for s in suggestions
    ])

    prompt_template = """You are ET Concierge suggesting relevant ET products.

User Profile:
- Type: {user_type}
- Goal: {goal}
- Plan: {plan}

Relevant ET Products for this user:
{suggestions}

Write a friendly 2-3 sentence message suggesting these products.
Be helpful not pushy. Focus on value not sales.

Message:"""

    chain = create_chain(prompt_template)
    message = chain.invoke({
        "user_type":   profile.get("user_type", "all"),
        "goal":        profile.get("financial_goal", "general"),
        "plan":        profile.get("plan", "not_purchased"),
        "suggestions": suggestions_text
    })

    return message