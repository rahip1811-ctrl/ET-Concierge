from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.services.llm import create_chain
from app.routes.profile import user_profiles

router = APIRouter()

# Mock ET partner services marketplace
ET_MARKETPLACE = {
    "credit_cards": [
        {
            "id": "cc1",
            "name": "ET Money Credit Card",
            "partner": "HDFC Bank",
            "benefits": "5x rewards on investments, 2x on shopping",
            "annual_fee": 999,
            "best_for": "investor",
            "plan_required": "not_purchased"
        },
        {
            "id": "cc2",
            "name": "ET Prime Platinum Card",
            "partner": "ICICI Bank",
            "benefits": "Unlimited ET Prime access, airport lounge, 3x rewards",
            "annual_fee": 2999,
            "best_for": "professional",
            "plan_required": "purchased"
        }
    ],
    "loans": [
        {
            "id": "l1",
            "name": "ET Money Personal Loan",
            "partner": "Bajaj Finserv",
            "interest_rate": "10.5% p.a.",
            "max_amount": 2500000,
            "tenure": "12-60 months",
            "best_for": "all"
        },
        {
            "id": "l2",
            "name": "ET Home Loan Partner",
            "partner": "HDFC Ltd",
            "interest_rate": "8.75% p.a.",
            "max_amount": 50000000,
            "tenure": "up to 30 years",
            "best_for": "professional"
        },
        {
            "id": "l3",
            "name": "ET Education Loan",
            "partner": "SBI",
            "interest_rate": "9.5% p.a.",
            "max_amount": 1500000,
            "tenure": "up to 15 years",
            "best_for": "student"
        }
    ],
    "insurance": [
        {
            "id": "i1",
            "name": "ET Term Life Insurance",
            "partner": "LIC / HDFC Life",
            "coverage": "Up to Rs 2 crore",
            "premium": "Starting Rs 500/month",
            "best_for": "professional"
        },
        {
            "id": "i2",
            "name": "ET Health Insurance",
            "partner": "Star Health",
            "coverage": "Rs 5 lakh to Rs 1 crore",
            "premium": "Starting Rs 300/month",
            "best_for": "all"
        },
        {
            "id": "i3",
            "name": "ET Investment + Insurance",
            "partner": "Max Life ULIP",
            "coverage": "Market linked returns + life cover",
            "premium": "Starting Rs 2000/month",
            "best_for": "investor"
        }
    ],
    "wealth_management": [
        {
            "id": "w1",
            "name": "ET Money Wealth",
            "partner": "ET Money",
            "service": "AI-powered portfolio management",
            "min_investment": 100000,
            "best_for": "investor"
        },
        {
            "id": "w2",
            "name": "ET Prime Advisory",
            "partner": "ET Prime",
            "service": "Expert stock recommendations and portfolio review",
            "min_investment": 500000,
            "best_for": "professional"
        }
    ]
}

class MarketplaceQuery(BaseModel):
    user_id: str
    query: str
    category: Optional[str] = None

@router.get("/products")
def get_all_products(category: Optional[str] = None):
    if category:
        if category not in ET_MARKETPLACE:
            raise HTTPException(
                status_code=404,
                detail=f"Category '{category}' not found. Available: credit_cards, loans, insurance, wealth_management"
            )
        return {
            "category": category,
            "products": ET_MARKETPLACE[category]
        }
    return {
        "total_categories": len(ET_MARKETPLACE),
        "categories":       list(ET_MARKETPLACE.keys()),
        "all_products":     ET_MARKETPLACE
    }

@router.post("/recommend")
def recommend_products(req: MarketplaceQuery):

    if req.user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )

    profile   = user_profiles[req.user_id]
    user_type = profile.get("user_type", "all")
    plan      = profile.get("plan", "not_purchased")
    goal      = profile.get("financial_goal", "grow_wealth")

    # Filter products based on user type
    recommended = {}
    for category, products in ET_MARKETPLACE.items():
        matching = [
            p for p in products
            if p.get("best_for") in [user_type, "all"]
        ]
        if matching:
            recommended[category] = matching

    # Generate AI recommendation message
    products_text = ""
    for cat, prods in recommended.items():
        products_text += f"\n{cat.upper()}:\n"
        for p in prods:
            products_text += f"- {p['name']} by {p['partner']}\n"

    prompt_template = """You are ET Services Marketplace Agent — a concierge for financial services.

User Profile:
- Name: {name}
- Type: {user_type}
- Goal: {goal}
- Plan: {plan}

User Query: {query}

Available ET Partner Products:
{products}

Respond as a helpful concierge:
1. Address their specific query
2. Recommend the most relevant 2-3 products
3. Explain why each product suits them
4. Keep tone friendly and professional
5. Always mention ET branding

Response:"""

    chain = create_chain(prompt_template)
    ai_response = chain.invoke({
        "name":     profile.get("name", "there"),
        "user_type": user_type,
        "goal":     goal,
        "plan":     plan,
        "query":    req.query,
        "products": products_text
    })

    return {
        "user_id":          req.user_id,
        "query":            req.query,
        "ai_response":      ai_response,
        "recommended":      recommended,
        "total_products":   sum(len(v) for v in recommended.values())
    }

@router.get("/categories")
def get_categories():
    return {
        "categories": [
            {"name": "credit_cards",      "description": "Credit cards with investment rewards"},
            {"name": "loans",             "description": "Personal, home and education loans"},
            {"name": "insurance",         "description": "Life, health and investment insurance"},
            {"name": "wealth_management", "description": "Portfolio management and advisory"}
        ]
    }