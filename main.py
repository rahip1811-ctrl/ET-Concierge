from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import datetime

# Internal Imports (Ensure these match your folder structure)
from app import models, database
from app.database import engine, SessionLocal
from app.services import crosssell, llm  # Your existing logic files

# Create the database tables if they don't exist
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="ET Concierge - AI Multi-Agent Engine",
    description="Backend for Welcome Concierge, Navigator, and Cross-Sell Engine",
    version="1.0.0"
)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
async def health_check():
    return {
        "status": "online",
        "service": "ET Concierge Backend",
        "database_connected": True,
        "timestamp": datetime.datetime.now().isoformat()
    }

# --- THE VIDEO ENDPOINT: /recommendations/{user_id} ---
@app.get("/recommendations/{user_id}")
async def get_recommendations(user_id: int, db: Session = Depends(get_db)):
    """
    Acts as the Multi-Agent Orchestrator:
    1. Fetches User Profile from Postgres (Context)
    2. Runs Cross-Sell Logic (Triggers/Nudges)
    3. Runs Navigator Logic (Vector Search/Articles)
    """
    # 1. Get User from Database
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # 2. Get the AI "Nudge" (Cross-Sell Agent)
    # This uses the 'recent_life_event' and 'user_type' we set up
    ai_nudge = crosssell.get_priority_nudge(user)

    # 3. Get the Educational Articles (Navigator Agent / Vector Search)
    # This matches the 'Nifty 50' and 'Portfolio' results from your video
    # We pass the user's interests to ChromaDB
    vector_articles = crosssell.get_vector_search_results(user.interests, limit=5)

    # 4. Combine into the Video Format
    return {
        "user_context": {
            "user_id": user.id,
            "name": user.name,
            "user_type": user.user_type,
            "current_plan": user.plan
        },
        "recommendation": ai_nudge, # The "Congrats on the new job" part
        "navigator_content": vector_articles, # The "Portfolio diversification" part
        "status": "success"
    }

# --- MARKETPLACE ENDPOINT ---
@app.get("/marketplace/products")
async def get_marketplace_products(category: str = None):
    """
    ET Services Marketplace Agent: Returns available financial products
    """
    products = [
        {"id": "p1", "title": "ET Money SIP", "category": "Investment"},
        {"id": "p2", "title": "HDFC Home Loan", "category": "Loans"},
        {"id": "p3", "title": "Term Insurance Plan", "category": "Insurance"}
    ]
    if category:
        return [p for p in products if p["category"].lower() == category.lower()]
    return products

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)