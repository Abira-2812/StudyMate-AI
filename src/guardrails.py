
from agents import (
    Agent,
    GuardrailFunctionOutput,
    RunContextWrapper,
    input_guardrail,
    output_guardrail,
    TResponseInputItem,
)


# INPUT GUARDRAIL
@input_guardrail(run_in_parallel=False)
async def input_check(
    ctx: RunContextWrapper,
    agent: Agent,
    user_input: str | list[TResponseInputItem],
) -> GuardrailFunctionOutput:

    text = (
        user_input
        if isinstance(user_input, str)
        else str(user_input)
    )

    is_invalid = (
        not text.strip()
        or len(text) > 5000
    )

    return GuardrailFunctionOutput(
        output_info="Input validation completed.",
        tripwire_triggered=is_invalid,
    )


# OUTPUT GUARDRAIL
@output_guardrail
async def output_check(
    ctx: RunContextWrapper,
    agent: Agent,
    output: str,
) -> GuardrailFunctionOutput:

    text = str(output)

    is_invalid = (
        not text.strip()
        or len(text) > 12000
    )

    return GuardrailFunctionOutput(
        output_info="Output validation completed.",
        tripwire_triggered=is_invalid,
    )
