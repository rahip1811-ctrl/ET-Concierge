from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.database import init_db
from app.routes import search, profile, recommendations, insights
from app.routes import chat, onboarding, briefing, summary, journey
from app.routes import navigator, marketplace, goalguide, agent

app = FastAPI(
    title="ET Concierge Backend",
    description="AI-powered Multi-Agent backend for ET Concierge",
    version="3.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    print("Starting ET Concierge Backend v3.0...")
    init_db()
    print("All systems ready!")

# Core routes
app.include_router(search.router,          prefix="/search",          tags=["Search"])
app.include_router(profile.router,         prefix="/profile",         tags=["Profile"])
app.include_router(recommendations.router, prefix="/recommendations",  tags=["Recommendations"])
app.include_router(insights.router,        prefix="/insights",         tags=["Insights"])

# AI routes
app.include_router(chat.router,            prefix="/chat",             tags=["AI Chat"])
app.include_router(onboarding.router,      prefix="/onboarding",       tags=["Onboarding"])
app.include_router(briefing.router,        prefix="/briefing",         tags=["Daily Briefing"])
app.include_router(summary.router,         prefix="/summary",          tags=["Smart Summary"])
app.include_router(journey.router,         prefix="/journey",          tags=["User Journey"])

# Advanced routes
app.include_router(navigator.router,       prefix="/navigator",        tags=["Financial Navigator"])
app.include_router(marketplace.router,     prefix="/marketplace",      tags=["ET Marketplace"])
app.include_router(goalguide.router,       prefix="/goalguide",        tags=["Goal Guidance"])

# Multi-Agent Pipeline
app.include_router(agent.router,           prefix="/agent",            tags=["Multi-Agent Pipeline"])

# Serve frontend
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/app")
def serve_frontend():
    return FileResponse("app/static/index.html")

@app.get("/")
def health():
    return {
        "status":  "ET Concierge Multi-Agent Backend v3.0 running",
        "docs":    "Visit /docs to test all endpoints",
        "frontend": "Visit /app to open the frontend",
        "version": "3.0.0",
        "agents":  5
    }

@app.get("/crosssell/{user_id}")
def crosssell(user_id: str):
    from app.services.crosssell import get_crosssell_suggestions, get_ai_crosssell
    suggestions = get_crosssell_suggestions(user_id)
    ai_message  = get_ai_crosssell(user_id)
    return {
        "user_id":     user_id,
        "suggestions": suggestions,
        "ai_message":  ai_message
    }