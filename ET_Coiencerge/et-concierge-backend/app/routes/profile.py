from fastapi import APIRouter, HTTPException
from app.models.schemas import UserProfile, ProfileResponse

router = APIRouter()

# Pre-loaded test users — always available even after restart
user_profiles: dict = {
    "user1": {
        "user_id":          "user1",
        "name":             "Rahi Patel",
        "user_type":        "investor",
        "interests":        ["stocks", "mutual_funds", "market_news"],
        "financial_goal":   "grow_wealth",
        "experience_level": "intermediate",
        "plan":             "not_purchased"
    },
    "primeuser": {
        "user_id":          "primeuser",
        "name":             "Prime User",
        "user_type":        "investor",
        "interests":        ["stocks", "mutual_funds", "market_news"],
        "financial_goal":   "grow_wealth",
        "experience_level": "advanced",
        "plan":             "purchased"
    },
    "student1": {
        "user_id":          "student1",
        "name":             "Arjun Shah",
        "user_type":        "student",
        "interests":        ["mutual_funds", "personal_finance"],
        "financial_goal":   "start_investing",
        "experience_level": "beginner",
        "plan":             "not_purchased"
    },
    "professional1": {
        "user_id":          "professional1",
        "name":             "Priya Mehta",
        "user_type":        "professional",
        "interests":        ["tax_planning", "stocks", "personal_finance"],
        "financial_goal":   "save_tax",
        "experience_level": "advanced",
        "plan":             "purchased"
    },
    "freeuser": {
        "user_id":          "freeuser",
        "name":             "Free User",
        "user_type":        "investor",
        "interests":        ["stocks", "mutual_funds"],
        "financial_goal":   "grow_wealth",
        "experience_level": "beginner",
        "plan":             "not_purchased"
    }
}

@router.post("/", response_model=ProfileResponse)
def save_profile(profile: UserProfile):
    user_profiles[profile.user_id] = profile.dict()
    print(f"Profile saved for user: {profile.user_id}")
    return {
        "message": "Profile saved successfully",
        "user_id": profile.user_id
    }

@router.get("/{user_id}")
def get_profile(user_id: str):
    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail=f"User '{user_id}' not found"
        )
    return user_profiles[user_id]

@router.get("/")
def list_all_profiles():
    return {
        "total_users": len(user_profiles),
        "user_ids":    list(user_profiles.keys())
    }

@router.delete("/{user_id}")
def delete_profile(user_id: str):
    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail=f"User '{user_id}' not found"
        )
    del user_profiles[user_id]
    return {"message": f"Profile '{user_id}' deleted"}