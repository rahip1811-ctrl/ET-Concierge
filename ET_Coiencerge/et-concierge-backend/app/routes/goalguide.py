from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
from app.services.llm import create_chain
from app.routes.profile import user_profiles

router = APIRouter()

GOAL_STEPS = {
    "start_investing": [
        "Step 1: Open a free demat account on Zerodha or Groww",
        "Step 2: Complete your KYC verification online",
        "Step 3: Start a SIP of Rs 500 in a Nifty 50 index fund",
        "Step 4: Set up auto-debit for SIP on salary day",
        "Step 5: Track your portfolio monthly on ET Markets"
    ],
    "save_tax": [
        "Step 1: Calculate your current tax liability",
        "Step 2: Invest Rs 1.5 lakh in ELSS mutual fund under 80C",
        "Step 3: Open NPS account for additional Rs 50000 deduction",
        "Step 4: Buy term insurance — premium is tax deductible",
        "Step 5: File ITR on time to claim all deductions"
    ],
    "grow_wealth": [
        "Step 1: Review and rebalance your current portfolio",
        "Step 2: Allocate 70 percent equity, 20 percent debt, 10 percent gold",
        "Step 3: Increase SIP by 10 percent every year",
        "Step 4: Add international exposure through US ETFs",
        "Step 5: Review portfolio every 6 months with ET Prime insights"
    ],
    "save_money": [
        "Step 1: Track all expenses for one month using any free app",
        "Step 2: Apply 50-30-20 rule to your monthly income",
        "Step 3: Cancel unused subscriptions and memberships",
        "Step 4: Move savings to liquid mutual fund for better returns",
        "Step 5: Set automatic savings transfer on salary day"
    ],
    "retirement": [
        "Step 1: Calculate retirement corpus needed using ET calculator",
        "Step 2: Open NPS account and contribute monthly",
        "Step 3: Never withdraw your EPF — let it compound",
        "Step 4: Buy term insurance to protect your family",
        "Step 5: Shift to conservative allocation 5 years before retirement"
    ]
}

class GoalRequest(BaseModel):
    user_id: str
    custom_goal: str = ""

@router.get("/{user_id}")
def get_goal_guidance(user_id: str):

    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )

    profile = user_profiles[user_id]
    goal    = profile.get("financial_goal", "start_investing")
    name    = profile.get("name", "there")

    steps = GOAL_STEPS.get(goal, GOAL_STEPS["start_investing"])

    # Generate AI personalized message
    prompt_template = """You are ET Goal Guide — a personalized financial coach.

User: {name}
Goal: {goal}
Experience: {experience}
Plan: {plan}

Standard Steps for their goal:
{steps}

Write a personalized 3-4 sentence introduction for their goal journey.
Mention their name, acknowledge their goal, and encourage them to start.
Then tell them their first action to take today.

Message:"""

    chain = create_chain(prompt_template)
    message = chain.invoke({
        "name":       name,
        "goal":       goal.replace("_", " "),
        "experience": profile.get("experience_level", "beginner"),
        "plan":       profile.get("plan", "not_purchased"),
        "steps":      "\n".join(steps)
    })

    return {
        "user_id":       user_id,
        "name":          name,
        "goal":          goal,
        "steps":         steps,
        "total_steps":   len(steps),
        "ai_message":    message,
        "et_resource":   f"Visit ET Money to start your {goal.replace('_', ' ')} journey today"
    }

@router.post("/custom")
def get_custom_goal_guidance(req: GoalRequest):

    if req.user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail="User not found. Complete onboarding first."
        )

    profile = user_profiles[req.user_id]

    prompt_template = """You are ET Goal Guide creating a custom financial plan.

User: {name}
User Type: {user_type}
Experience: {experience}
Custom Goal: {goal}

Create a 5-step action plan specific to their goal.
Each step should mention a specific ET product or service.
Be specific, practical and encouraging.

Format as:
Step 1: ...
Step 2: ...
Step 3: ...
Step 4: ...
Step 5: ...

Plan:"""

    chain = create_chain(prompt_template)
    plan = chain.invoke({
        "name":       profile.get("name", "there"),
        "user_type":  profile.get("user_type", "all"),
        "experience": profile.get("experience_level", "beginner"),
        "goal":       req.custom_goal
    })

    return {
        "user_id":    req.user_id,
        "goal":       req.custom_goal,
        "ai_plan":    plan
    }