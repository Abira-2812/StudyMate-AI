
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from agents import Runner
from src.agent import study_agent
from src.tools.voice_input import transcribe_audio
from fastapi.staticfiles import StaticFiles

import tempfile
import os

app = FastAPI(title="StudyMate AI API")
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

IMAGE_DIR = os.path.join(BASE_DIR, "generated_images")

print("BASE DIR:", BASE_DIR)
print("IMAGE DIR:", IMAGE_DIR)
print("IMAGE EXISTS:", os.path.exists(os.path.join(IMAGE_DIR, "studymate_image.png")))

os.makedirs(IMAGE_DIR, exist_ok=True)

app.mount(
    "/generated_images",
    StaticFiles(directory=IMAGE_DIR),
    name="generated_images"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        image_path = os.path.join(IMAGE_DIR, "studymate_image.png")

        # Check image's previous modification time
        previous_mtime = (
            os.path.getmtime(image_path)
            if os.path.exists(image_path)
            else 0
        )

        result = Runner.run_sync(study_agent, request.message)

        image_url = None

        # Check whether a new image was generated
        if os.path.exists(image_path):
            new_mtime = os.path.getmtime(image_path)

            if new_mtime != previous_mtime:
                image_url = "/generated_images/studymate_image.png"

        return {
            "reply": result.final_output,
            "image_url": image_url
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))



@app.post("/voice")
def voice(file: UploadFile = File(...)):
    temp_path = None

    try:
        suffix = os.path.splitext(file.filename or "")[1] or ".webm"

        with tempfile.NamedTemporaryFile(
            delete=False, suffix=suffix
        ) as temp_file:
            temp_path = temp_file.name
            temp_file.write(file.file.read())

        transcript = transcribe_audio(temp_path)

        return {"transcript": transcript}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
 # Serve StudyMate AI frontend
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

app.mount(
    "/",
    StaticFiles(directory=FRONTEND_DIR, html=True),
    name="frontend"
)
