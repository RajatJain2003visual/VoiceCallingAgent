import os
import json
import base64
import wave
import asyncio
from fastapi import FastAPI, WebSocket, Request
from fastapi.responses import PlainTextResponse
from twilio.rest import Client
from dotenv import load_dotenv
import audioop

load_dotenv()

app = FastAPI()
client = Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))

# Twilio sends μ-law 8kHz audio
TWILIO_RATE = 8000

@app.post("/twiml")
async def twiml(request: Request):
    host = "rotten-houses-make.loca.lt"
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="wss://{host}/media-stream" />
  </Connect>
</Response>'''
    return PlainTextResponse(xml, media_type="application/xml")

@app.get("/twiml")
async def twiml_get(request: Request):
    host = "rotten-houses-make.loca.lt"
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<Response>
  <Connect>
    <Stream url="wss://{host}/media-stream" />
  </Connect>
</Response>'''
    return PlainTextResponse(xml, media_type="application/xml")

@app.websocket("/media-stream")
async def media_stream(websocket: WebSocket):
    await websocket.accept()
    print("Call connected")

    # Open a WAV file to save incoming audio
    wav_file = wave.open("recording.wav", "wb")
    wav_file.setnchannels(1)
    wav_file.setsampwidth(2)  # 16-bit
    wav_file.setframerate(TWILIO_RATE)

    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message)

            if data["event"] == "media":
                # Decode base64 μ-law
                ulaw_bytes = base64.b64decode(data["media"]["payload"])
                # Convert μ-law to PCM16 (simple linear approximation)
                pcm_bytes = audioop.ulaw2lin(ulaw_bytes, 2)
                wav_file.writeframes(pcm_bytes)

            elif data["event"] == "stop":
                print("Call ended")
                break

    except Exception as e:
        print(f"Error: {e}")
    finally:
        wav_file.close()
        print("Saved to recording.wav")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)