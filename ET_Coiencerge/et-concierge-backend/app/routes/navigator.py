from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.services.llm import create_chain
from app.database import articles_collection, news_collection, tips_collection, model
from app.routes.profile import user_profiles

router = APIRouter()

class NavigatorRequest(BaseModel):
    user_id: str
    monthly_income: Optional[float] = 0
    monthly_expenses: Optional[float] = 0
    existing_investments: Optional[float] = 0
    loans: Optional[float] = 0
    dependents: Optional[int] = 0
    age: Optional[int] = 25
    risk_appetite: Optional[str] = "moderate"

class NavigatorResponse(BaseModel):
    user_id: str
    financial_health_score: int
    portfolio_gaps: List[str]
    recommendations: List[str]
    et_products: List[str]
    action_plan: str

@router.post("/analyze", response_model=NavigatorResponse)
def analyze_financial_life(req: NavigatorRequest):

    if req.user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )

    profile = user_profiles[req.user_id]

    # Calculate basic financial health score
    score = 50
    gaps = []

    # Check savings rate
    if req.monthly_income > 0:
        savings = req.monthly_income - req.monthly_expenses
        savings_rate = (savings / req.monthly_income) * 100
        if savings_rate >= 30:
            score += 20
        elif savings_rate >= 20:
            score += 10
        elif savings_rate < 10:
            gaps.append("Low savings rate — aim for at least 20 percent of income")

    # Check emergency fund
    monthly_expenses = req.monthly_expenses or 30000
    emergency_needed = monthly_expenses * 6
    if req.existing_investments < emergency_needed:
        gaps.append(f"Emergency fund insufficient — need at least Rs {emergency_needed:.0f}")
        score -= 10

    # Check investments
    if req.existing_investments == 0:
        gaps.append("No investments found — start a SIP immediately")
        score -= 10
    elif req.existing_investments > 0:
        score += 15

    # Check loans
    if req.monthly_income > 0 and req.loans > 0:
        emi_ratio = (req.loans / req.monthly_income) * 100
        if emi_ratio > 40:
            gaps.append("High debt burden — EMIs exceed 40 percent of income")
            score -= 15

    # Check insurance (assumed gap if not mentioned)
    gaps.append("Review term insurance coverage — ensure 10x annual income cover")

    # Clamp score
    score = max(0, min(100, score))

    # Get relevant context from ChromaDB
    query = f"{profile.get('financial_goal', 'investing')} {profile.get('user_type', 'all')} financial planning"
    query_embedding = model.encode(query).tolist()

    context_docs = []
    try:
        res = tips_collection.query(query_embeddings=[query_embedding], n_results=3)
        for i, doc in enumerate(res["documents"][0]):
            context_docs.append(doc)
    except:
        pass

    context_text = "\n".join(context_docs)

    # Generate AI action plan
    prompt_template = """You are ET Financial Life Navigator — a deep financial AI advisor.

User Profile:
- Name: {name}
- Age: {age}
- Monthly Income: Rs {income}
- Monthly Expenses: Rs {expenses}
- Existing Investments: Rs {investments}
- Loans/EMI: Rs {loans}
- Dependents: {dependents}
- Risk Appetite: {risk}
- Financial Goal: {goal}
- Financial Health Score: {score}/100

Portfolio Gaps Identified:
{gaps}

Relevant Financial Knowledge:
{context}

Create a personalized 5-step action plan to improve their financial health.
Each step should be specific, actionable and mention relevant ET products.
Format as numbered steps. Keep language simple and encouraging.

Action Plan:"""

    chain = create_chain(prompt_template)
    action_plan = chain.invoke({
        "name":        profile.get("name", "User"),
        "age":         req.age,
        "income":      req.monthly_income,
        "expenses":    req.monthly_expenses,
        "investments": req.existing_investments,
        "loans":       req.loans,
        "dependents":  req.dependents,
        "risk":        req.risk_appetite,
        "goal":        profile.get("financial_goal", "grow_wealth"),
        "score":       score,
        "gaps":        "\n".join(gaps) if gaps else "No major gaps found",
        "context":     context_text
    })

    # ET product recommendations based on gaps
    et_products = []
    if "SIP" in " ".join(gaps):
        et_products.append("ET Money — Start zero commission SIP today")
    if "Emergency" in " ".join(gaps):
        et_products.append("ET Money Liquid Fund — Park emergency fund here")
    if "insurance" in " ".join(gaps).lower():
        et_products.append("ET Money Insurance — Compare term plans")
    if profile.get("plan") == "not_purchased":
        et_products.append("ET Prime — Get expert investment advice")
    et_products.append("ET Wealth Tax Planner — Optimize your tax savings")

    return {
        "user_id":               req.user_id,
        "financial_health_score": score,
        "portfolio_gaps":        gaps,
        "recommendations":       context_docs,
        "et_products":           et_products,
        "action_plan":           action_plan
    }

@router.get("/score/{user_id}")
def get_financial_score(user_id: str):
    if user_id not in user_profiles:
        raise HTTPException(status_code=404, detail="User not found")
    profile = user_profiles[user_id]
    return {
        "user_id":   user_id,
        "name":      profile.get("name"),
        "goal":      profile.get("financial_goal"),
        "plan":      profile.get("plan"),
        "message":   "Use POST /navigator/analyze with your financial details to get full analysis"
    }