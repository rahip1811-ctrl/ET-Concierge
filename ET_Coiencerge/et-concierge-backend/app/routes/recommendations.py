from fastapi import APIRouter, HTTPException
from app.database import articles_collection, services_collection, tips_collection, news_collection, model
from app.routes.profile import user_profiles

router = APIRouter()

DEFAULT_QUERIES = {
    "student":      "how to start investing and save money as a beginner",
    "investor":     "portfolio diversification and market analysis strategies",
    "professional": "tax saving wealth management and financial planning",
    "all":          "personal finance tips and investment advice"
}

GOAL_QUERIES = {
    "save_tax":        "tax saving instruments section 80C ELSS",
    "start_investing": "how to start investing SIP mutual funds beginners",
    "grow_wealth":     "wealth creation long term investment portfolio",
    "save_money":      "budgeting saving money expense management",
    "retirement":      "retirement planning NPS PPF long term corpus"
}

@router.get("/{user_id}")
def get_recommendations(user_id: str, n_results: int = 6):

    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail=f"User '{user_id}' not found. Complete onboarding first."
        )

    profile   = user_profiles[user_id]
    user_type = profile["user_type"]
    goal      = profile["financial_goal"]
    interests = profile["interests"]
    plan      = profile["plan"]

    base_query     = DEFAULT_QUERIES.get(user_type, DEFAULT_QUERIES["all"])
    goal_query     = GOAL_QUERIES.get(goal, "")
    interest_query = " ".join(interests)
    final_query    = f"{base_query} {goal_query} {interest_query}"

    query_embedding = model.encode(final_query).tolist()

    recommendations = {
        "free_articles":    [],
        "premium_articles": [],
        "services":         [],
        "tips":             [],
        "news":             []
    }

    # Free articles — available to all
    try:
        res = articles_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where={"plan": "not_purchased"}
        )
        for i, doc in enumerate(res["documents"][0]):
            recommendations["free_articles"].append({
                "title":    res["metadatas"][0][i]["title"],
                "text":     doc,
                "category": res["metadatas"][0][i]["category"],
                "score":    round(1 - res["distances"][0][i], 4),
                "locked":   False
            })
    except Exception as e:
        print(f"Free articles error: {e}")

    # Premium articles — show preview if not purchased
    try:
        res = articles_collection.query(
            query_embeddings=[query_embedding],
            n_results=3,
            where={"plan": "purchased"}
        )
        for i, doc in enumerate(res["documents"][0]):
            if plan == "purchased":
                recommendations["premium_articles"].append({
                    "title":    res["metadatas"][0][i]["title"],
                    "text":     doc,
                    "category": res["metadatas"][0][i]["category"],
                    "score":    round(1 - res["distances"][0][i], 4),
                    "locked":   False,
                    "badge":    "ET Prime"
                })
            else:
                recommendations["premium_articles"].append({
                    "title":       res["metadatas"][0][i]["title"],
                    "text":        "This is ET Prime exclusive content. Upgrade to read the full article.",
                    "category":    res["metadatas"][0][i]["category"],
                    "score":       round(1 - res["distances"][0][i], 4),
                    "locked":      True,
                    "badge":       "ET Prime",
                    "upgrade_msg": "Upgrade to ET Prime to unlock this article",
                    "upgrade_url": "https://economictimes.indiatimes.com/prime"
                })
    except Exception as e:
        print(f"Premium articles error: {e}")

    # Services filtered by plan
    try:
        res = services_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where={"plan": plan}
        )
        for i, doc in enumerate(res["documents"][0]):
            recommendations["services"].append({
                "title":    res["metadatas"][0][i]["title"],
                "text":     doc,
                "category": res["metadatas"][0][i]["category"],
                "score":    round(1 - res["distances"][0][i], 4)
            })
    except Exception as e:
        print(f"Services error: {e}")

    # Tips for everyone
    try:
        res = tips_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        for i, doc in enumerate(res["documents"][0]):
            recommendations["tips"].append({
                "title":    res["metadatas"][0][i]["title"],
                "text":     doc,
                "category": res["metadatas"][0][i]["category"],
                "score":    round(1 - res["distances"][0][i], 4)
            })
    except Exception as e:
        print(f"Tips error: {e}")

    # News for everyone
    try:
        res = news_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results
        )
        for i, doc in enumerate(res["documents"][0]):
            recommendations["news"].append({
                "title":    res["metadatas"][0][i]["title"],
                "text":     doc,
                "category": res["metadatas"][0][i]["category"],
                "score":    round(1 - res["distances"][0][i], 4)
            })
    except Exception as e:
        print(f"News error: {e}")

    return {
        "user_id":         user_id,
        "user_type":       user_type,
        "goal":            goal,
        "plan":            plan,
        "recommendations": recommendations,
        "premium_locked":  plan == "not_purchased",
        "upgrade_message": "Upgrade to ET Prime to unlock 15 exclusive premium articles" if plan == "not_purchased" else None
    }