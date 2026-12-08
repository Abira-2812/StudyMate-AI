
from agents import function_tool


@function_tool
def calculator(expression: str) -> str:
    print(f"[CALCULATOR] Tool called with: {expression}")
    """
    Perform basic mathematical calculations.
    Supports addition, subtraction, multiplication and division.
    """

    allowed_chars = "0123456789+-*/(). "

    if not expression or any(char not in allowed_chars for char in expression):
        return "Invalid mathematical expression."

    try:
        result = eval(expression, {"__builtins__": {}}, {})
        return str(result)

    except ZeroDivisionError:
        return "Error: Cannot divide by zero."

    except Exception:
        return "Invalid calculation."
