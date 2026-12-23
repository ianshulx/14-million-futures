from typing import Optional
from pydantic import BaseModel, Field


class RandomSimulationRequest(BaseModel):
    n_heroes: Optional[int] = Field(default=None, ge=1, le=6)
    n_villains: Optional[int] = Field(default=None, ge=1, le=6)  # was le=4
    iterations: int = Field(default=1000, ge=100, le=10000)


class CustomSimulationRequest(BaseModel):
    heroes: list[str] = Field(min_length=1, max_length=6)
    villains: list[str] = Field(min_length=1, max_length=6)  # was max_length=4
    conditions: dict = Field(default_factory=dict)
    iterations: int = Field(default=1000, ge=100, le=10000)
