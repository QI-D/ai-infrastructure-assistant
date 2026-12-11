import os
import logging
from typing import Literal
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from openai import AsyncOpenAI, OpenAIError
from pydantic import BaseModel, Field
from src.tools.mock_kubernetes import execute_tool

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PROMPT_PATH = Path(__file__).parent / "prompts" / "investigation_plan.md"
SYSTEM_INSTRUCTIONS = PROMPT_PATH.read_text(encoding="utf-8")

# Configuration
MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")
MAX_TOOL_CALLS = 3

TOOLS = [
    {
        "type": "function",
        "name": "get_pod_status",
        "description": (
            "Look up synthetic pod status for a service in a namespace. "
            "This is mock fixture data, not a live Kubernetes query."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Kubernetes namespace to look up.",
                },
                "service_name": {
                    "type": "string",
                    "description": "Service name whose mock pod status is requested.",
                },
            },
            "required": ["namespace", "service_name"],
            "additionalProperties": False,
        },
        "strict": True,
    }
]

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
    evidence: list[str] = Field(
        description=(
            "Observed facts returned by tools. Label mock fixture evidence as synthetic. "
            "Do not include unsupported claims."
        )
    )
    investigation_steps: list[str] = Field(
        description="Concrete investigation checks, including any useful next checks."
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
            tools=TOOLS,
            tool_choice="auto",
            parallel_tool_calls=False,
        )

        for tool_call_count in range(MAX_TOOL_CALLS + 1):
            function_calls = [
                item for item in response.output if item.type == "function_call"
            ]
            if not function_calls:
                break

            if tool_call_count == MAX_TOOL_CALLS:
                logger.warning("Reached the maximum number of tool calls")
                raise HTTPException(
                    status_code=502,
                    detail="The investigation exceeded its tool-call limit.",
                )

            tool_outputs = []
            for function_call in function_calls:
                logger.info("Executing tool: %s", function_call.name)
                try:
                    output = execute_tool(
                        function_call.name,
                        function_call.arguments,
                    )
                except ValueError:
                    logger.warning("Tool argument validation failed")
                    output = '{"error":"Invalid tool arguments."}'

                tool_outputs.append(
                    {
                        "type": "function_call_output",
                        "call_id": function_call.call_id,
                        "output": output,
                    }
                )

            response = await client.responses.parse(
                model=MODEL,
                instructions=SYSTEM_INSTRUCTIONS,
                previous_response_id=response.id,
                input=tool_outputs,
                text_format=InvestigationPlan,
                tools=TOOLS,
                tool_choice="auto",
                parallel_tool_calls=False,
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
