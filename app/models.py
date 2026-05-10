from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from enum import Enum


class TestType(str, Enum):
    KNOWLEDGE = "K"
    PERSONALITY = "P"
    COGNITIVE = "C"
    SITUATIONAL = "S"
    BEHAVIORAL = "B"
    ABILITY = "A"
    DEVELOPMENT = "D"


class Assessment(BaseModel):
    id: str = ""
    name: str
    url: str
    test_type: TestType
    description: Optional[str] = ""
    job_levels: Optional[List[str]] = Field(default_factory=list)
    skills: Optional[List[str]] = Field(default_factory=list)
    duration: Optional[int] = None
    languages: Optional[List[str]] = Field(default_factory=list)
    remote_testing: Optional[bool] = False
    adaptive_support: Optional[bool] = False
    
    class Config:
        use_enum_values = True


class Recommendation(BaseModel):
    name: str
    url: str
    test_type: TestType
    
    class Config:
        use_enum_values = True


class Message(BaseModel):
    role: str
    content: str
    
    @validator('role')
    def validate_role(cls, v):
        if v not in ['user', 'assistant', 'system']:
            raise ValueError('Role must be user, assistant, or system')
        return v


class ChatRequest(BaseModel):
    conversation_history: List[Dict] = Field(default_factory=list)
    user_message: str = Field(..., min_length=1, max_length=1000)


class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation] = Field(default_factory=list)
    end_of_conversation: bool = False


class HealthResponse(BaseModel):
    status: str = "ok"