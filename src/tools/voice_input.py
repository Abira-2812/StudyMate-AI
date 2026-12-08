
from faster_whisper import WhisperModel
import os

# Model ko initially load nahi karenge.
# Pehli transcription par load hoga.
model = None


def load_whisper_model():
    global model

    if model is None:
        print("[VOICE INPUT] Loading Whisper model...")

        model = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8"
        )

        print("[VOICE INPUT] Model loaded successfully!")

    return model


def transcribe_audio(audio_path: str) -> str:
    """
    Convert audio speech into text.
    Automatically detects the spoken language.
    """

    print(f"[VOICE INPUT] Processing audio: {audio_path}")

    if not os.path.exists(audio_path):
        return "Error: Audio file not found."

    try:
        whisper = load_whisper_model()

        segments, info = whisper.transcribe(
            audio_path,
            task="transcribe",
            beam_size=5,
            vad_filter=True
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        print(f"[VOICE INPUT] Detected language: {info.language}")

        if not text:
            return "No speech detected."

        print(f"[VOICE INPUT] Transcription: {text}")

        return text

    except Exception as e:
        return f"Voice input error: {str(e)}"
