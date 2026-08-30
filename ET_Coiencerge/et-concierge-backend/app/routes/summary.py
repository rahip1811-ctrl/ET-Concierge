from fastapi import APIRouter
from pydantic import BaseModel
from app.services.llm import create_chain

router = APIRouter()

class SummaryRequest(BaseModel):
    text: str
    title: str = ""
    style: str = "bullets"  # "bullets" or "short"

class SummaryResponse(BaseModel):
    title: str
    summary: str
    key_points: list
    style: str

@router.post("/", response_model=SummaryResponse)
def summarize(req: SummaryRequest):

    if req.style == "bullets":
        prompt_template = """You are a financial news summarizer for Economic Times.

Article Title: {title}
Article Text: {text}

Create a summary with:
1. One line summary (max 20 words)
2. Exactly 3 key bullet points

Format your response exactly like this:
SUMMARY: <one line summary here>
POINT1: <first key point>
POINT2: <second key point>
POINT3: <third key point>

Response:"""

    else:
        prompt_template = """You are a financial news summarizer for Economic Times.

Article Title: {title}
Article Text: {text}

Write a short 2-3 sentence summary that captures the main point.
Use simple language suitable for retail investors in India.

Summary:"""

    chain = create_chain(prompt_template)
    result = chain.invoke({
        "title": req.title,
        "text":  req.text[:2000]
    })

    # Parse response
    key_points = []
    summary    = ""

    if req.style == "bullets":
        lines = result.strip().split("\n")
        for line in lines:
            line = line.strip()
            if line.startswith("SUMMARY:"):
                summary = line.replace("SUMMARY:", "").strip()
            elif line.startswith("POINT1:"):
                key_points.append(line.replace("POINT1:", "").strip())
            elif line.startswith("POINT2:"):
                key_points.append(line.replace("POINT2:", "").strip())
            elif line.startswith("POINT3:"):
                key_points.append(line.replace("POINT3:", "").strip())

        if not summary:
            summary = result.strip()[:200]
        if not key_points:
            key_points = [result.strip()]
    else:
        summary    = result.strip()
        key_points = []

    return {
        "title":      req.title,
        "summary":    summary,
        "key_points": key_points,
        "style":      req.style
    }