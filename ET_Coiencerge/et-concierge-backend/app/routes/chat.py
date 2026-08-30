from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.services.llm import create_chain
from app.database import articles_collection, news_collection, tips_collection, services_collection, model
from app.routes.profile import user_profiles
from datetime import datetime
from app.services.stock import get_live_stock_context

router = APIRouter()

chat_histories: dict = {}
chat_analytics: dict = {}

class ChatMessage(BaseModel):
    user_id: str
    message: str
    context_type: Optional[str] = "all"

class ChatResponse(BaseModel):
    response: str
    sources: List[dict]
    user_id: str
    intent: str
    suggested_actions: List[str]

# Intent detection keywords
INTENT_MAP = {
    "investment":    ["invest", "sip", "mutual fund", "stock", "equity", "portfolio", "return", "nifty", "sensex"],
    "tax":           ["tax", "80c", "elss", "itr", "deduction", "save tax", "80d", "nps", "section"],
    "insurance":     ["insurance", "term", "life cover", "health insurance", "premium", "policy"],
    "retirement":    ["retire", "retirement", "pension", "corpus", "epf", "ppf", "nps"],
    "market_news":   ["market", "news", "today", "sensex", "nifty", "fii", "dii", "rally", "crash"],
    "et_products":   ["et prime", "et money", "et markets", "upgrade", "subscription", "masterclass"],
    "budgeting":     ["budget", "save money", "expenses", "salary", "spend", "savings"],
    "goals":         ["goal", "dream", "plan", "target", "achieve", "future"],
    "crosssell":     ["recommend", "suggest", "what should", "help me choose", "best product"]
}

# Suggested actions based on intent
SUGGESTED_ACTIONS = {
    "investment":  ["Start a SIP on ET Money", "Check ET Markets for top stocks", "View my recommendations"],
    "tax":         ["Calculate tax savings", "Invest in ELSS now", "View tax planning guide"],
    "insurance":   ["Compare insurance on ET Money", "Get term insurance quote", "View ET Marketplace"],
    "retirement":  ["Open NPS account", "Calculate retirement corpus", "View retirement plan"],
    "market_news": ["Check ET Markets live", "View daily briefing", "Read top ET articles"],
    "et_products": ["Upgrade to ET Prime", "Explore ET Markets", "Visit ET Money"],
    "budgeting":   ["Set financial goal", "Track expenses", "View savings tips"],
    "goals":       ["Open Goal Planner", "View step-by-step guide", "Chat with Navigator"],
    "crosssell":   ["View ET Marketplace", "Get personalized offers", "Talk to ET Concierge"],
    "general":     ["View my dashboard", "Read daily briefing", "Ask me anything"]
}

def detect_intent(message: str) -> str:
    message_lower = message.lower()
    scores = {}
    for intent, keywords in INTENT_MAP.items():
        score = sum(1 for kw in keywords if kw in message_lower)
        if score > 0:
            scores[intent] = score
    return max(scores, key=scores.get) if scores else "general"

def get_relevant_context(query: str, user_type: str = "all", intent: str = "general", n_results: int = 3):
    query_embedding = model.encode(query).tolist()
    context_docs = []

    # Choose collections based on intent
    if intent == "market_news":
        collections = [(news_collection, "news"), (articles_collection, "article")]
    elif intent == "et_products":
        collections = [(services_collection, "service"), (articles_collection, "article")]
    elif intent in ["investment", "tax", "retirement", "insurance"]:
        collections = [(tips_collection, "tip"), (articles_collection, "article"), (news_collection, "news")]
    else:
        collections = [
            (articles_collection, "article"),
            (news_collection,     "news"),
            (tips_collection,     "tip")
        ]

    for collection, source in collections:
        try:
            res = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
            for i, doc in enumerate(res["documents"][0]):
                context_docs.append({
                    "text":     doc,
                    "title":    res["metadatas"][0][i]["title"],
                    "source":   source,
                    "category": res["metadatas"][0][i].get("category", "general"),
                    "score":    round(1 - res["distances"][0][i], 4)
                })
        except Exception as e:
            print(f"Context fetch error in {source}: {e}")
            continue

    context_docs.sort(key=lambda x: x["score"], reverse=True)
    return context_docs[:n_results]

def build_prompt(profile: dict, intent: str, plan: str) -> str:
    user_type  = profile.get("user_type", "all")
    exp_level  = profile.get("experience_level", "beginner")

    # Customize tone based on experience
    if exp_level == "beginner":
        tone = "Use very simple language. Avoid jargon. Explain terms when used."
    elif exp_level == "intermediate":
        tone = "Use moderate financial terminology. Give balanced advice."
    else:
        tone = "Use advanced financial terminology. Give detailed technical advice."

    # Customize based on intent
    if intent == "tax":
        focus = "Focus on tax saving instruments, deductions, and filing tips relevant to India."
    elif intent == "investment":
        focus = "Focus on investment options, returns, risk levels, and portfolio building."
    elif intent == "market_news":
        focus = "Focus on current market trends, indices, and what they mean for the user."
    elif intent == "et_products":
        focus = "Highlight relevant ET products and services that match the user's needs."
    elif intent == "retirement":
        focus = "Focus on long-term retirement planning, NPS, EPF, and corpus building."
    elif intent == "insurance":
        focus = "Focus on insurance needs, coverage amounts, and best plans available."
    else:
        focus = "Give comprehensive financial guidance relevant to their profile."

    prime_note = ""
    if plan == "not_purchased":
        prime_note = "Mention ET Prime upgrade once if relevant to their question."

    prompt = f"""You are ET Concierge, an expert AI financial assistant for Economic Times India.
You are knowledgeable about Indian markets, mutual funds, tax laws, insurance, and ET products.

User Profile:
- Name: {{user_name}}
- Type: {user_type}
- Goal: {{goal}}
- Experience: {exp_level}
- ET Plan: {plan}
- Detected Intent: {intent}

Relevant ET Content:
{{context}}

Recent Conversation:
{{history}}

User Question: {{question}}

Response Guidelines:
- {tone}
- {focus}
- {prime_note}
- Give specific numbers, percentages, and actionable steps where possible
- Reference ET products naturally when relevant
- Keep response between 100-200 words
- Structure with clear points if giving multiple pieces of advice
- Always relate to Indian financial context (INR, SEBI, RBI, NSE/BSE)
- End with exactly one specific actionable step the user can take today

Answer (end with: "⚠️ Disclaimer: This is AI-powered guidance for informational purposes only. Not licensed financial advice. Consult a SEBI-registered advisor before making investment decisions."):"""

    return prompt

def update_analytics(user_id: str, intent: str, message: str):
    if user_id not in chat_analytics:
        chat_analytics[user_id] = {
            "total_messages": 0,
            "intents":        {},
            "last_active":    None,
            "topics":         []
        }

    analytics = chat_analytics[user_id]
    analytics["total_messages"] += 1
    analytics["intents"][intent] = analytics["intents"].get(intent, 0) + 1
    analytics["last_active"] = datetime.now().isoformat()
    analytics["topics"].append(message[:50])

    if len(analytics["topics"]) > 20:
        analytics["topics"] = analytics["topics"][-20:]

@router.post("/", response_model=ChatResponse)
def chat(req: ChatMessage):

    profile   = user_profiles.get(req.user_id, {})
    user_type = profile.get("user_type", "all")
    user_name = profile.get("name", "there")
    goal      = profile.get("financial_goal", "general finance")
    exp_level = profile.get("experience_level", "beginner")
    plan      = profile.get("plan", "not_purchased")

    # Detect what the user is asking about
    intent = detect_intent(req.message)

    # Get live stock price if user asks about a stock
    live_stock_data = get_live_stock_context(req.message)

    # Get relevant context based on intent
    context_docs = get_relevant_context(req.message, user_type, intent)
    context_text = "\n\n".join([
        f"[{doc['source'].upper()}] {doc['title']}\n{doc['text'][:300]}"
        for doc in context_docs
    ])

    # Add live stock data at top of context if available
    if live_stock_data:
        context_text = f"{live_stock_data}\n\n{context_text}"

    # Get chat history
    if req.user_id not in chat_histories:
        chat_histories[req.user_id] = []

    history      = chat_histories[req.user_id]
    history_text = "\n".join([
        f"User: {h['user']}\nAssistant: {h['assistant'][:150]}..."
        for h in history[-3:]
    ])

    # Build dynamic prompt based on profile and intent
    prompt_template = build_prompt(profile, intent, plan)

    chain    = create_chain(prompt_template)
    response = chain.invoke({
        "user_name": user_name,
        "goal":      goal.replace("_", " "),
        "context":   context_text if context_text else "No specific context found. Using general knowledge.",
        "history":   history_text if history_text else "No previous conversation.",
        "question":  req.message
    })

    # Save to history
    chat_histories[req.user_id].append({
        "user":      req.message,
        "assistant": response,
        "intent":    intent,
        "timestamp": datetime.now().isoformat()
    })

    # Keep only last 10 messages
    if len(chat_histories[req.user_id]) > 10:
        chat_histories[req.user_id] = chat_histories[req.user_id][-10:]

    # Update analytics
    update_analytics(req.user_id, intent, req.message)

    # Get suggested actions
    suggested = SUGGESTED_ACTIONS.get(intent, SUGGESTED_ACTIONS["general"])

    return {
        "response":          response,
        "sources":           context_docs,
        "user_id":           req.user_id,
        "intent":            intent,
        "suggested_actions": suggested
    }

@router.get("/history/{user_id}")
def get_chat_history(user_id: str):
    if user_id not in chat_histories:
        return {"user_id": user_id, "history": [], "total": 0}
    return {
        "user_id": user_id,
        "history": chat_histories[user_id],
        "total":   len(chat_histories[user_id])
    }

@router.get("/analytics/{user_id}")
def get_chat_analytics(user_id: str):
    if user_id not in chat_analytics:
        return {
            "user_id":       user_id,
            "total_messages": 0,
            "top_intents":   [],
            "last_active":   None
        }
    analytics = chat_analytics[user_id]
    top_intents = sorted(
        analytics["intents"].items(),
        key=lambda x: x[1],
        reverse=True
    )[:3]
    return {
        "user_id":        user_id,
        "total_messages": analytics["total_messages"],
        "top_intents":    [{"intent": k, "count": v} for k, v in top_intents],
        "last_active":    analytics["last_active"],
        "recent_topics":  analytics["topics"][-5:]
    }

@router.delete("/history/{user_id}")
def clear_chat_history(user_id: str):
    if user_id in chat_histories:
        del chat_histories[user_id]
    if user_id in chat_analytics:
        del chat_analytics[user_id]
    return {"message": f"Chat history and analytics cleared for {user_id}"}

@router.get("/suggestions/{user_id}")
def get_chat_suggestions(user_id: str):
    profile  = user_profiles.get(user_id, {})
    goal     = profile.get("financial_goal", "grow_wealth")
    user_type = profile.get("user_type", "investor")

    suggestions_map = {
        "start_investing": [
            "How do I start a SIP with ₹500?",
            "What is the best index fund for beginners?",
            "How much should I invest monthly?",
            "Explain mutual funds in simple terms"
        ],
        "save_tax": [
            "How can I save tax under Section 80C?",
            "What is ELSS and how does it work?",
            "Should I invest in NPS for tax saving?",
            "How do I claim HRA exemption?"
        ],
        "grow_wealth": [
            "How do I diversify my portfolio?",
            "What are the best stocks to buy now?",
            "How do I rebalance my investments?",
            "Explain large cap vs mid cap funds"
        ],
        "save_money": [
            "How do I create a monthly budget?",
            "What is the 50-30-20 rule?",
            "Where should I keep my emergency fund?",
            "How do I cut unnecessary expenses?"
        ],
        "retirement": [
            "How much corpus do I need to retire?",
            "Should I invest in NPS or PPF?",
            "What is the FIRE number calculation?",
            "How do I plan retirement at 50?"
        ]
    }

    return {
        "user_id":     user_id,
        "suggestions": suggestions_map.get(goal, suggestions_map["grow_wealth"])
    }