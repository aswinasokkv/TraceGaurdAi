"""
Pydantic Validation Schemas (`backend/app/models/schemas.py`).

Enforces strict API validation and privacy minimization: rejects or omits
typed key characters, passwords, or form input values from behavioural payloads.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=2, max_length=160)
    password: str = Field(min_length=4, max_length=128)


class SessionStartRequest(BaseModel):
    consent_acknowledged: bool = True
    user_agent: Optional[str] = Field(default=None, max_length=250)


class BehaviourEventIn(BaseModel):
    modality: str = Field(pattern="^(mouse|keyboard|browser)$")
    event_type: str = Field(min_length=2, max_length=32)
    timestamp: float = Field(ge=0.0)
    x_position: Optional[float] = None
    y_position: Optional[float] = None
    scroll_delta_y: Optional[float] = None
    scroll_speed: Optional[float] = None
    key_hold_duration: Optional[float] = None
    key_interval: Optional[float] = None
    element_type: Optional[str] = Field(default=None, max_length=48)
    interaction_duration: Optional[float] = None

    @field_validator("element_type")
    @classmethod
    def sanitize_element_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return v[:48].strip()


class BehaviourBatchRequest(BaseModel):
    events: List[BehaviourEventIn] = Field(min_length=1, max_length=500)
    trigger_predict: bool = True


class PredictRequest(BaseModel):
    events: Optional[List[BehaviourEventIn]] = Field(default=None, max_length=1000)


class VerifySessionRequest(BaseModel):
    verification_events: List[BehaviourEventIn] = Field(min_length=10, max_length=400)


class AdminOverrideRequest(BaseModel):
    action: str = Field(pattern="^(UNBLOCK|RESET_TRUST|BLOCK)$")
    reason: str = Field(min_length=3, max_length=300)
