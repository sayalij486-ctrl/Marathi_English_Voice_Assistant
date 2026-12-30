
from io import BytesIO
import subprocess


def transcribe_audio(audio_bytes, language="mr-IN"):
    try:
        import speech_recognition as sr
        import imageio_ffmpeg

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

        if hasattr(audio_bytes, "read"):
            audio_bytes = audio_bytes.read()

        result = subprocess.run(
            [
                ffmpeg,
                "-i", "pipe:0",
                "-f", "wav",
                "-acodec", "pcm_s16le",
                "-ac", "1",
                "-ar", "16000",
                "pipe:1"
            ],
            input=audio_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True
        )

        recognizer = sr.Recognizer()

        with sr.AudioFile(BytesIO(result.stdout)) as source:
            audio = recognizer.record(source)

        recognized_text = recognizer.recognize_google(
            audio,
            language=language
        )

        return recognized_text, None

    except Exception as exc:
        return None, (
            "आवाज ओळखता आला नाही. पुन्हा स्पष्ट बोल किंवा command type कर. "
            f"Details: {exc}"
        )


def speak_text(text, language="Marathi"):
    try:
        from gtts import gTTS
        import streamlit as st

        language_codes = {
            "Marathi": "mr",
            "English": "en",
            "Hindi": "hi",
            "mr": "mr",
            "en": "en",
            "hi": "hi"
        }

        selected_language = language_codes.get(language, "mr")

        audio = BytesIO()

        tts = gTTS(
            text=str(text),
            lang=selected_language,
            slow=False
        )

        tts.write_to_fp(audio)
        audio.seek(0)

        st.audio(
            audio.read(),
            format="audio/mp3"
        )

    except Exception as exc:
        st.warning(
            f"Voice playback उपलब्ध नाही. Text response खाली दिले आहे. Details: {exc}"
        )
