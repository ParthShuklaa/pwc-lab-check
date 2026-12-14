"""Tiny expense API - proves FastAPI + validation work in the lab."""
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="lab-check expense API")
CLAIMS = []


class Claim(BaseModel):
    title: str = Field(min_length=3)
    amount_inr: float = Field(gt=0, le=50000)  # policy limit checked in code


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/claims", status_code=201)
def create_claim(claim: Claim):
    CLAIMS.append(claim)
    return {"id": len(CLAIMS), **claim.model_dump()}
