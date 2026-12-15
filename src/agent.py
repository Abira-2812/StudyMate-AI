
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from src.tools.web_search import web_search
from src.tools.image_generator import generate_image
from src.guardrails import input_check, output_check
from src.tools.osm_search import osm_search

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
    
    Detect the language used in the user's latest message
    and reply in that same language.

    Language rules:
    - If the user writes in English, reply in English.
    - If the user writes in Roman Urdu, reply in Roman Urdu.
    - If the user writes in Urdu script, reply in Urdu script.
    - If the user switches language, switch your response
      language accordingly.
    - Do not force one language on every conversation.
    - Preserve technical terms and code in their original form.

    Use the calculator tool whenever mathematical
    calculations are required.
    Use the web_search tool whenever the user asks for
    current information, latest news, or web research.
    Use the generate_image tool whenever the user asks
    to create, draw, or generate an image.

        Use the osm_search tool whenever the user asks about
    locations, addresses, landmarks, cities, or places.
    Use the returned OpenStreetMap results to answer
    location-related questions accurately.
    """,

    model=model,
   tools=[calculator, web_search, generate_image, osm_search],
   input_guardrails=[input_check],
   output_guardrails=[output_check]
)
