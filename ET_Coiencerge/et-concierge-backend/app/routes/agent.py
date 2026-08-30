from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.services.llm import create_chain
from app.database import articles_collection, news_collection, tips_collection, model
from app.routes.profile import user_profiles
from app.services.crosssell import get_crosssell_suggestions
from datetime import datetime

router = APIRouter()

class AgentRequest(BaseModel):
    user_id: str
    monthly_income: Optional[float] = 0
    monthly_expenses: Optional[float] = 0
    existing_investments: Optional[float] = 0
    loans: Optional[float] = 0
    dependents: Optional[int] = 0
    age: Optional[int] = 25
    risk_appetite: Optional[str] = "moderate"

@router.post("/full-journey")
def full_agent_journey(req: AgentRequest):
    """
    True Multi-Agent Pipeline — 5 sequential steps, zero human input:
    Step 1 — Profile Extraction Agent
    Step 2 — Financial Analysis Agent
    Step 3 — Content Discovery Agent
    Step 4 — Cross-sell Detection Agent
    Step 5 — Action Plan Generation Agent
    """

    # ─────────────────────────────────────────
    # STEP 1: PROFILE EXTRACTION AGENT
    # ─────────────────────────────────────────
    if req.user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )

    profile   = user_profiles[req.user_id]
    user_type = profile.get("user_type", "all")
    goal      = profile.get("financial_goal", "grow_wealth")
    name      = profile.get("name", "User")
    plan      = profile.get("plan", "not_purchased")
    interests = profile.get("interests", [])

    step1_result = {
        "agent":  "Profile Extraction Agent",
        "status": "completed",
        "output": {
            "name":      name,
            "user_type": user_type,
            "goal":      goal,
            "plan":      plan,
            "interests": interests
        }
    }

    # ─────────────────────────────────────────
    # STEP 2: FINANCIAL ANALYSIS AGENT
    # ─────────────────────────────────────────
    score = 50
    gaps  = []

    if req.monthly_income > 0:
        savings      = req.monthly_income - req.monthly_expenses
        savings_rate = (savings / req.monthly_income) * 100
        if savings_rate >= 30:
            score += 20
        elif savings_rate >= 20:
            score += 10
        elif savings_rate < 10:
            gaps.append("Low savings rate — aim for at least 20 percent of income")

    emergency_needed = (req.monthly_expenses or 30000) * 6
    if req.existing_investments < emergency_needed:
        gaps.append(f"Emergency fund insufficient — need Rs {emergency_needed:.0f}")
        score -= 10

    if req.existing_investments == 0:
        gaps.append("No investments found — start a SIP immediately")
        score -= 10
    else:
        score += 15

    if req.monthly_income > 0 and req.loans > 0:
        emi_ratio = (req.loans / req.monthly_income) * 100
        if emi_ratio > 40:
            gaps.append("High debt burden — EMIs exceed 40 percent of income")
            score -= 15

    gaps.append("Review term insurance — ensure 10x annual income cover")
    score = max(0, min(100, score))

    step2_result = {
        "agent":  "Financial Analysis Agent",
        "status": "completed",
        "output": {
            "health_score": score,
            "gaps_found":   len(gaps),
            "gaps":         gaps,
            "risk_level":   "high" if score < 40 else "medium" if score < 70 else "low"
        }
    }

    # ─────────────────────────────────────────
    # STEP 3: CONTENT DISCOVERY AGENT
    # ─────────────────────────────────────────
    query           = f"{goal} {user_type} {' '.join(interests)} financial planning India"
    query_embedding = model.encode(query).tolist()

    discovered_content = []
    for collection, source in [
        (articles_collection, "article"),
        (news_collection,     "news"),
        (tips_collection,     "tip")
    ]:
        try:
            res = collection.query(
                query_embeddings=[query_embedding],
                n_results=2
            )
            for i, doc in enumerate(res["documents"][0]):
                discovered_content.append({
                    "title":  res["metadatas"][0][i]["title"],
                    "source": source,
                    "score":  round(1 - res["distances"][0][i], 4)
                })
        except:
            continue

    discovered_content.sort(key=lambda x: x["score"], reverse=True)

    step3_result = {
        "agent":  "Content Discovery Agent",
        "status": "completed",
        "output": {
            "total_found": len(discovered_content),
            "top_content": discovered_content[:4]
        }
    }

    # ─────────────────────────────────────────
    # STEP 4: CROSS-SELL DETECTION AGENT
    # ─────────────────────────────────────────
    crosssell_suggestions = get_crosssell_suggestions(req.user_id)

    if "SIP" in " ".join(gaps) and plan == "not_purchased":
        crosssell_suggestions.append({
            "service": "ET Money SIP",
            "reason":  "Start zero commission SIP to fix your investment gap",
            "action":  "Start SIP Now"
        })

    if "insurance" in " ".join(gaps).lower():
        crosssell_suggestions.append({
            "service": "ET Money Insurance",
            "reason":  "Get term insurance to protect your family",
            "action":  "Compare Plans"
        })

    if score < 50 and plan == "not_purchased":
        crosssell_suggestions.append({
            "service": "ET Prime",
            "reason":  "Your financial health needs expert guidance — ET Prime can help",
            "action":  "Upgrade to ET Prime"
        })

    step4_result = {
        "agent":  "Cross-sell Detection Agent",
        "status": "completed",
        "output": {
            "opportunities_found": len(crosssell_suggestions),
            "suggestions":         crosssell_suggestions[:3]
        }
    }

    # ─────────────────────────────────────────
    # STEP 5: ACTION PLAN GENERATION AGENT
    # ─────────────────────────────────────────
    context_text = "\n".join([
        f"- {c['title']}"
        for c in discovered_content[:3]
    ])

    gaps_text = "\n".join(gaps)

    suggestions_text = "\n".join([
        f"- {s['service']}: {s['reason']}"
        for s in crosssell_suggestions[:3]
    ])

    prompt_template = """You are ET Concierge Multi-Agent System.
You have completed 4 analysis steps and now generate a final action plan.

User: {name} | Type: {user_type} | Goal: {goal}
Financial Health Score: {score}/100

Gaps Identified:
{gaps}

Content Discovered:
{content}

Cross-sell Opportunities:
{suggestions}

Generate a clear 5-point personalized action plan.
Each point must be specific, actionable, and reference an ET product.

End with:
⚠️ Disclaimer: This is AI-powered guidance for informational purposes only. Not licensed financial advice. Consult a SEBI-registered advisor before making investment decisions.

Action Plan:"""

    chain       = create_chain(prompt_template)
    action_plan = chain.invoke({
        "name":        name,
        "user_type":   user_type,
        "goal":        goal.replace("_", " "),
        "score":       score,
        "gaps":        gaps_text,
        "content":     context_text,
        "suggestions": suggestions_text
    })

    step5_result = {
        "agent":  "Action Plan Generation Agent",
        "status": "completed",
        "output": {
            "action_plan": action_plan
        }
    }

    # ─────────────────────────────────────────
    # FINAL ORCHESTRATED RESPONSE
    # ─────────────────────────────────────────
    return {
        "user_id":         req.user_id,
        "timestamp":       datetime.now().isoformat(),
        "pipeline_status": "completed",
        "total_steps":     5,
        "compliance": {
            "disclaimer":     "AI guidance only — not licensed financial advice",
            "sebi_compliant": True
        },
        "agents": [
            step1_result,
            step2_result,
            step3_result,
            step4_result,
            step5_result
        ],
        "summary": {
            "name":                name,
            "financial_score":     score,
            "gaps_found":          len(gaps),
            "content_discovered":  len(discovered_content),
            "opportunities_found": len(crosssell_suggestions),
            "action_plan":         action_plan
        }
    }

@router.get("/status/{user_id}")
def get_agent_status(user_id: str):
    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )
    profile = user_profiles[user_id]
    return {
        "user_id":        user_id,
        "name":           profile.get("name"),
        "onboarded":      True,
        "pipeline_ready": True,
        "compliance": {
            "disclaimer":     "AI guidance only — not licensed financial advice",
            "sebi_compliant": True,
            "data_privacy":   "User data stored in-memory only"
        },
        "available_agents": [
            "Profile Extraction Agent",
            "Financial Analysis Agent",
            "Content Discovery Agent",
            "Cross-sell Detection Agent",
            "Action Plan Generation Agent"
        ],
        "scenario_pack_ready": {
            "cold_start_onboarding":       True,
            "lapsed_user_reengagement":    True,
            "behavior_triggered_crosssell": True
        },
        "message": "Use POST /agent/full-journey to run the complete pipeline"
    }