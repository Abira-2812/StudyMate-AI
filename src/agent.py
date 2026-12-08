
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from src.tools.web_search import web_search
from src.tools.image_generator import generate_image

from agents import (
    Agent,
    OpenAIChatCompletionsModel,
    set_tracing_disabled
)

from src.tools.calculator import calculator

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

if not api_key:
    raise ValueError("OPENROUTER_API_KEY is missing from .env")

client = AsyncOpenAI(
    api_key=api_key,
    base_url="https://openrouter.ai/api/v1"
)

set_tracing_disabled(True)

model = OpenAIChatCompletionsModel(
    model="openrouter/free",
    openai_client=client
)

study_agent = Agent(
    name="StudyMate AI",

    instructions="""
    You are StudyMate AI, a helpful student assistant.

    Explain difficult topics in simple language.
    Help students understand programming.
    Answer educational questions.
    Give step-by-step guidance.
    Be friendly, clear, and supportive.

    Use the calculator tool whenever mathematical
    calculations are required.
    Use the web_search tool whenever the user asks for
    current information, latest news, or web research.
    Use the generate_image tool whenever the user asks
    to create, draw, or generate an image.
    """,

    model=model,
    tools=[calculator, web_search, generate_image]
)
