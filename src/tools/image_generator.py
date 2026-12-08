
import os
import base64
import requests

from dotenv import load_dotenv
from agents import function_tool

load_dotenv()


@function_tool
def generate_image(prompt: str) -> str:
    """
    Generate an image from a text prompt using Cloudflare Workers AI.
    Saves the generated image inside the generated_images folder.
    """

    print(f"[IMAGE GENERATOR] Creating image for: {prompt}")

    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        return "Cloudflare credentials are missing from .env."

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    )

    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "prompt": prompt
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=180
        )

        if not response.ok:
            return f"Image generation failed: {response.text[:500]}"

        data = response.json()
        result = data.get("result")

        if isinstance(result, dict):
            image_data = result.get("image")
        else:
            image_data = result

        if not image_data:
            return "No image data received from Cloudflare."

        image_bytes = base64.b64decode(image_data)

        os.makedirs("generated_images", exist_ok=True)

        file_path = os.path.join(
            "generated_images",
            "studymate_image.png"
        )

        with open(file_path, "wb") as image_file:
            image_file.write(image_bytes)

        return f"Image generated successfully! Saved at: {file_path}"

    except Exception as e:
        return f"Image generation error: {str(e)}"
