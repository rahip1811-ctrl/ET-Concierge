from fastapi import APIRouter, HTTPException
from app.services.llm import create_chain
from app.database import news_collection, articles_collection, model
from app.routes.profile import user_profiles
from datetime import datetime

router = APIRouter()

@router.get("/{user_id}")
def get_daily_briefing(user_id: str):

    if user_id not in user_profiles:
        raise HTTPException(
            status_code=404,
            detail=f"User '{user_id}' not found. Complete onboarding first."
        )

    profile   = user_profiles[user_id]
    user_type = profile["user_type"]
    goal      = profile["financial_goal"]
    name      = profile["name"]
    interests = profile["interests"]

    # Build query from user interests
    interest_query = " ".join(interests)
    query = f"{interest_query} {goal} Indian market finance news today"
    query_embedding = model.encode(query).tolist()

    # Get top news for this user
    top_news = []
    try:
        res = news_collection.query(
            query_embeddings=[query_embedding],
            n_results=5
        )
        for i, doc in enumerate(res["documents"][0]):
            top_news.append({
                "title": res["metadatas"][0][i]["title"],
                "text":  doc[:200]
            })
    except Exception as e:
        print(f"News fetch error: {e}")

    # Get top articles for this user
    top_articles = []
    try:
        res = articles_collection.query(
            query_embeddings=[query_embedding],
            n_results=3
        )
        for i, doc in enumerate(res["documents"][0]):
            top_articles.append({
                "title": res["metadatas"][0][i]["title"],
                "text":  doc[:200]
            })
    except Exception as e:
        print(f"Articles fetch error: {e}")

    # Format news for prompt
    news_text = "\n".join([
        f"- {n['title']}: {n['text']}"
        for n in top_news
    ])

    articles_text = "\n".join([
        f"- {a['title']}"
        for a in top_articles
    ])

    # Generate briefing using LLM
    prompt_template = """You are ET Concierge creating a daily personalized briefing.

User: {name}
Profile: {user_type}, Goal: {goal}
Today's Date: {date}

Top Financial News:
{news}

Recommended Articles:
{articles}

Create a "Good Morning" daily briefing with:
1. A warm greeting using their name
2. 2-3 sentence market summary
3. Top 2 news highlights relevant to their profile
4. One actionable tip for today based on their goal
5. One ET product suggestion

Keep it friendly, concise and under 150 words.

Briefing:"""

    chain = create_chain(prompt_template)
    briefing = chain.invoke({
        "name":      name,
        "user_type": user_type,
        "goal":      goal,
        "date":      datetime.now().strftime("%B %d, %Y"),
        "news":      news_text,
        "articles":  articles_text
    })

    return {
        "user_id":      user_id,
        "name":         name,
        "date":         datetime.now().strftime("%B %d, %Y"),
        "briefing":     briefing,
        "top_news":     top_news,
        "top_articles": top_articles
    }