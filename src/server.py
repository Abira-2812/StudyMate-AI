
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from agents import Runner

from src.agent import study_agent
from src.tools.voice_input import transcribe_audio
from src.tools.osm_search import nearby_search, nearby_search_data, CATEGORIES

import tempfile
import os


# =====================================
# APP CONFIGURATION
# =====================================

app = FastAPI(title="StudyMate AI API")

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

IMAGE_DIR = os.path.join(BASE_DIR, "generated_images")
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

os.makedirs(IMAGE_DIR, exist_ok=True)

print("BASE DIR:", BASE_DIR)
print("IMAGE DIR:", IMAGE_DIR)
print(
    "IMAGE EXISTS:",
    os.path.exists(
        os.path.join(IMAGE_DIR, "studymate_image.png")
    )
)


# =====================================
# CORS
# =====================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================
# STATIC IMAGE FILES
# =====================================

app.mount(
    "/generated_images",
    StaticFiles(directory=IMAGE_DIR),
    name="generated_images"
)


# =====================================
# CHAT REQUEST MODEL
# =====================================

class ChatRequest(BaseModel):
    message: str
    instructions: str = ""
    language: str = "English"
    style: str = "Simple"
    length: str = "Medium"


# =====================================
# AI CHAT ENDPOINT
# =====================================
@app.post("/chat")
def chat(request: ChatRequest):

    try:
        image_path = os.path.join(
            IMAGE_DIR,
            "studymate_image.png"
        )

        previous_mtime = (
            os.path.getmtime(image_path)
            if os.path.exists(image_path)
            else 0
        )

        preferences = f"""
        USER PREFERENCES:

        Response style: {request.style}
        Answer length: {request.length}
        Custom instructions: {request.instructions}

        LANGUAGE RULES:

        Detect the language of the user's latest message.

        - English prompt = English response.
        - Roman Urdu prompt = Roman Urdu response.
        - Urdu script prompt = Urdu script response.

        If the user switches language, switch your response
        language accordingly.

        Do not let the saved preferred language override
        automatic language detection.

        Preserve technical terms and programming code
        in their original form.
        """

        user_prompt = f"""
        {preferences}

        USER QUESTION:

        {request.message}
        """

        result = Runner.run_sync(
            study_agent,
            user_prompt
        )

        image_url = None

        if os.path.exists(image_path):

            new_mtime = os.path.getmtime(image_path)

            if new_mtime != previous_mtime:
                image_url = (
                    "/generated_images/studymate_image.png"
                )

        return {
            "reply": result.final_output,
            "image_url": image_url
        }

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
# =====================================
# OPENSTREETMAP DATA ENDPOINT
# =====================================

@app.get("/osm/nearby")
def osm_nearby(location: str, category: str = "hospital"):

    location = location.strip()
    category = category.strip().lower()

    if not location:
        raise HTTPException(
            status_code=400,
            detail="Please provide a location."
        )

    if len(location) > 200:
        raise HTTPException(
            status_code=400,
            detail="Location query is too long."
        )

    if category not in CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail="Unsupported category."
        )

    try:
        result = nearby_search_data(location, category)

        if result.get("error"):
            raise HTTPException(
                status_code=404,
                detail=result["error"]
            )

        if not result.get("results"):
            raise HTTPException(
                status_code=404,
                detail=f"No nearby {category}s found around {location}."
            )

        return result

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail=f"OSM search failed: {str(error)}"
        )
# =====================================
# VOICE INPUT ENDPOINT
# =====================================

@app.post("/voice")
def voice(file: UploadFile = File(...)):

    temp_path = None

    try:
        suffix = (
            os.path.splitext(file.filename or "")[1]
            or ".webm"
        )

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=suffix
        ) as temp_file:

            temp_path = temp_file.name
            temp_file.write(file.file.read())

        transcript = transcribe_audio(temp_path)

        return {
            "transcript": transcript
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

# =====================================
# SERVE FRONTEND
# =====================================

app.mount(
    "/",
    StaticFiles(
        directory=FRONTEND_DIR,
        html=True
    ),
    name="frontend"
)