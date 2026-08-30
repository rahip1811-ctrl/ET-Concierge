from pydantic import BaseModel, validator
from typing import List, Optional
from enum import Enum

class UserType(str, Enum):
    student = "student"
    investor = "investor"
    professional = "professional"

class FinancialGoal(str, Enum):
    start_investing = "start_investing"
    save_tax = "save_tax"
    grow_wealth = "grow_wealth"
    save_money = "save_money"
    retirement = "retirement"

class ExperienceLevel(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"

class Plan(str, Enum):
    purchased = "purchased"
    not_purchased = "not_purchased"

class UserProfile(BaseModel):
    user_id: str
    name: str
    user_type: UserType
    interests: List[str]
    financial_goal: FinancialGoal
    experience_level: ExperienceLevel
    plan: Plan

    @validator("name")
    def name_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v

    @validator("interests")
    def interests_must_not_be_empty(cls, v):
        if len(v) == 0:
            raise ValueError("At least one interest is required")
        return v

class ProfileResponse(BaseModel):
    message: str
    user_id: str

class SearchRequest(BaseModel):
    query: str
    user_type: str = "all"
    n_results: int = 5

class SearchResult(BaseModel):
    text: str
    title: str
    category: str
    source: str
    score: float

class SearchResponse(BaseModel):
    results: List[SearchResult]

class RecommendationRequest(BaseModel):
    user_id: str
    n_results: Optional[int] = 5

class InsightRequest(BaseModel):
    user_type: str
    financial_goal: str