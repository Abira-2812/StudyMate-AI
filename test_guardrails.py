
import asyncio

from agents import Runner, OutputGuardrailTripwireTriggered
from src.agent import study_agent


async def main():
    print("Testing output guardrail...")

    try:
        await Runner.run(study_agent, "Reply with exactly 13000 letter x characters.")

        print("FAILED: Output was not blocked.")

    except OutputGuardrailTripwireTriggered:
        print("PASSED: Long output was successfully blocked!")


asyncio.run(main())
