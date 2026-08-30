from fastapi import APIRouter, HTTPException
from app.models.schemas import SearchRequest, SearchResponse
from app.database import articles_collection, services_collection, tips_collection, news_collection, model
from app.routes.profile import user_profiles

router = APIRouter()

@router.post("/", response_model=SearchResponse)
def search(req: SearchRequest):
    query_embedding = model.encode(req.query).tolist()
    results = []

    for collection, source in [
        (articles_collection, "article"),
        (services_collection, "service"),
        (tips_collection,     "tip"),
        (news_collection,     "news"),
    ]:
        try:
            where_filter = {}
            if req.user_type != "all":
                where_filter = {
                    "$or": [
                        {"user_type": req.user_type},
                        {"user_type": "all"}
                    ]
                }

            res = collection.query(
                query_embeddings=[query_embedding],
                n_results=req.n_results,
                where=where_filter if where_filter else None
            )

            for i, doc in enumerate(res["documents"][0]):
                results.append({
                    "text":     doc,
                    "title":    res["metadatas"][0][i]["title"],
                    "category": res["metadatas"][0][i]["category"],
                    "source":   source,
                    "score":    round(1 - res["distances"][0][i], 4)
                })

        except Exception as e:
            print(f"Search error in {source}: {e}")
            continue

    results.sort(key=lambda x: x["score"], reverse=True)
    return {"results": results[:req.n_results]}

@router.post("/premium")
def search_premium(req: SearchRequest):
    """
    Search premium articles.
    If user plan is not_purchased — return upgrade message.
    If user plan is purchased — return full premium content.
    """
    # Check user plan
    user_id = req.user_type  # reusing field for user_id here
    if user_id in user_profiles:
        plan = user_profiles[user_id].get("plan", "not_purchased")
    else:
        plan = "not_purchased"

    if plan == "not_purchased":
        return {
            "locked": True,
            "message": "This is ET Prime exclusive content. Upgrade to ET Prime to access expert analysis, premium articles, and exclusive market insights.",
            "upgrade_url": "https://economictimes.indiatimes.com/prime",
            "preview": "ET Prime members get access to 500+ exclusive articles, expert stock picks, and personalized wealth advice...",
            "results": []
        }

    # User has purchased — return premium content
    query_embedding = model.encode(req.query).tolist()
    results = []

    try:
        res = articles_collection.query(
            query_embeddings=[query_embedding],
            n_results=req.n_results,
            where={"plan": "purchased"}
        )
        for i, doc in enumerate(res["documents"][0]):
            results.append({
                "text":     doc,
                "title":    res["metadatas"][0][i]["title"],
                "category": res["metadatas"][0][i]["category"],
                "source":   "premium_article",
                "score":    round(1 - res["distances"][0][i], 4)
            })
    except Exception as e:
        print(f"Premium search error: {e}")

    return {
        "locked":  False,
        "message": "Welcome ET Prime member! Here are your exclusive articles.",
        "results": results
    }