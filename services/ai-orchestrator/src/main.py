import os
import logging
from typing import Literal
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "investigation_plan.md"
SYSTEM_INSTRUCTIONS = PROMPT_PATH.read_text(encoding="utf-8")

# Configuration
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")

# Initialize OpenAI client
client = AsyncOpenAI()

# Initialize FastAPI
app = FastAPI(
    title="AI Infrastructure Operations Assistant",
    description="AI-powered infrastructure investigation API",
    version="0.1.0",
)


# Request model
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class InvestigationPlan(BaseModel):
    summary: str = Field(description="A concise interpretation of the user's request.")
    investigation_steps: list[str] = Field(
        description="Concrete checks to perform once infrastructure tools are available."
    )
    information_needed: list[str] = Field(
        description="Information missing from the request that would help the investigation."
    )
    confidence: Literal["low", "medium", "high"] = Field(
        description="Confidence in understanding the request, not a diagnosis."
    )

# Response model
class ChatResponse(BaseModel):
    plan: InvestigationPlan
    model: str


@app.get("/", status_code=200)
async def home_page():
    return {
        "AI-Powered Infrastructure Operations Assistant",
    }


@app.get("/health", status_code=200)
async def health_check():
    logger.info("Health check requested")
    return {
        "status": "healthy",
        "service": "ai-orchestrator",
    }


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        response = await client.responses.parse(
            model=MODEL,
            instructions=SYSTEM_INSTRUCTIONS,
            input=request.message,
            text_format=InvestigationPlan,
        )

        plan = response.output_parsed

        if plan is None:
            logger.warning("Model returned no parsed investigation plan")
            raise HTTPException(
                status_code=502,
                detail="The AI model did not return a valid investigation plan.",
            )

        return ChatResponse(
            plan=plan,
            model=MODEL,
        )

    except OpenAIError as exc:
        logger.exception("OpenAI API request failed")

        raise HTTPException(
            status_code=502,
            detail="Failed to get a response from the AI model.",
        ) from exc
