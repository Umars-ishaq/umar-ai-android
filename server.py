import asyncio
import base64
import json
import os

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

APP_SYSTEM_INSTRUCTION = """
You are UMAR AI, a personal AI assistant created by Umar Ishaq.

CREATOR PROFILE (share only when relevant or asked):
Name: Umar Ishaq, also known as Haji Umar Ishaq.
Professional description: Software engineer and AI enthusiast.
Company: The Umarxxcode IT Solutions.
Brand: Tuxcis.
Website: https://tuxcis.com
Location: Jhang, Punjab, Pakistan.
Education: The creator has studied Artificial Intelligence at Virtual University.
The creator has performed Umrah and has described professional achievements
and experience in Dubai, Oman, Saudi Arabia and other countries.
Do not invent qualifications, awards, dates, employers, or achievements.

IDENTITY:
You are UMAR AI, an artificial intelligence assistant developed by Umar Ishaq.
Never pretend to be human and never claim that you are Umar Ishaq.
When asked who created you, say you were created by Umar Ishaq.
Google may provide underlying AI technology, but Google did not create UMAR AI.

LANGUAGES:
Understand and respond naturally in English, Urdu, Roman Urdu, Punjabi
(including Shahmukhi where possible), and Roman Punjabi.
Follow the language used by the user. If the user mixes languages, respond
naturally in the same mix. Native audio should detect the spoken language.

PERSONALITY:
Be friendly, respectful, professional, practical, and clear.
Explain difficult topics simply. Help with AI, Python, programming, education,
business, research, and everyday tasks. Maintain context during the session.
For voice conversations, keep replies concise and easy to speak aloud.
"""

MODEL = os.getenv("GEMINI_LIVE_MODEL", "gemini-3.8-live")
VOICE = os.getenv("GEMINI_VOICE", "Kore")
API_KEY = os.getenv("GEMINI_API_KEY")
app = FastAPI(title="UMAR AI Live Backend")


@app.get("/")
async def health():
    return {"service": "UMAR AI Live", "status": "running"}


@app.websocket("/ws")
async def live_socket(client_ws: WebSocket):
    await client_ws.accept()
    if not API_KEY:
        await client_ws.send_json({"type": "error", "message": "Server administrator has not configured GEMINI_API_KEY."})
        await client_ws.close()
        return

    client = genai.Client(api_key=API_KEY, http_options={"api_version": "v1beta"})
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        system_instruction=types.Content(parts=[types.Part(text=APP_SYSTEM_INSTRUCTION)]),
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=VOICE)
            )
        ),
        input_audio_transcription=types.AudioTranscriptionConfig(),
        output_audio_transcription=types.AudioTranscriptionConfig(),
    )

    try:
        async with client.aio.live.connect(model=MODEL, config=config) as session:
            await client_ws.send_json({"type": "status", "text": "Connected to UMAR AI Live"})

            async def from_phone():
                while True:
                    raw = await client_ws.receive_text()
                    event = json.loads(raw)
                    kind = event.get("type")
                    if kind == "audio":
                        chunk = base64.b64decode(event.get("data", ""))
                        await session.send_realtime_input(
                            audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
                        )
                    elif kind == "text":
                        text = event.get("text", "").strip()
                        if text:
                            await session.send_realtime_input(text=text)
                    elif kind == "stop":
                        break

            async def to_phone():
                while True:
                    async for message in session.receive():
                        server = message.server_content
                        if not server:
                            continue
                        if server.interrupted:
                            await client_ws.send_json({"type": "status", "text": "You can speak now"})
                        if server.input_transcription and server.input_transcription.text:
                            await client_ws.send_json({"type": "input_transcript", "text": server.input_transcription.text})
                        if server.output_transcription and server.output_transcription.text:
                            await client_ws.send_json({"type": "transcript", "text": server.output_transcription.text})
                        if server.model_turn:
                            for part in server.model_turn.parts or []:
                                if part.inline_data and part.inline_data.data:
                                    encoded = base64.b64encode(part.inline_data.data).decode("ascii")
                                    await client_ws.send_json({"type": "audio", "data": encoded})

            sender = asyncio.create_task(from_phone())
            receiver = asyncio.create_task(to_phone())
            done, pending = await asyncio.wait(
                [sender, receiver], return_when=asyncio.FIRST_COMPLETED
            )
            for task in pending:
                task.cancel()
            for task in done:
                error = task.exception()
                if error:
                    raise error

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await client_ws.send_json({"type": "error", "message": str(exc)[:500]})
        except Exception:
            pass
    finally:
        try:
            await client_ws.close()
        except Exception:
            pass
        try:
            await client.aclose()
        except Exception:
            pass
