import os
import logging

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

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


# Response model
class ChatResponse(BaseModel):
    message: str
    model: str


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
        response = await client.responses.create(
            model=MODEL,
            input=request.message,
        )

        return ChatResponse(
            message=response.output_text,
            model=MODEL,
        )

    except OpenAIError as exc:
        logger.exception("OpenAI API request failed")

        raise HTTPException(
            status_code=502,
            detail="Failed to get a response from the AI model.",
        ) from exc
