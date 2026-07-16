from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
import base64
import os
import time
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIO_DIR = "data/uploads"
RECORDING_STATE_FILE = "data/recording_state.json"

@app.post("/save_audio")
async def save_audio(request: Request):
    data = await request.json()
    audio_data = data.get("audio", "")
    prompt_text = data.get("prompt", "")
    
    if not audio_data:
        return {"success": False, "message": "No audio data"}
    
    try:
        os.makedirs(AUDIO_DIR, exist_ok=True)
        audio_bytes = base64.b64decode(audio_data)
        
        filename = f"recorded_{int(time.time())}.wav"
        filepath = os.path.join(AUDIO_DIR, filename)
        
        with open(filepath, "wb") as f:
            f.write(audio_bytes)
        
        state = {
            "filename": filename,
            "filepath": filepath,
            "prompt": prompt_text,
            "timestamp": int(time.time())
        }
        
        with open(RECORDING_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
        
        return {"success": True, "filename": filename}
    except Exception as e:
        return {"success": False, "message": str(e)}

@app.get("/get_recording")
async def get_recording():
    try:
        if os.path.exists(RECORDING_STATE_FILE):
            with open(RECORDING_STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
            return state
        return {"filename": None}
    except Exception as e:
        return {"filename": None}

@app.post("/clear_recording")
async def clear_recording():
    try:
        if os.path.exists(RECORDING_STATE_FILE):
            os.remove(RECORDING_STATE_FILE)
        return {"success": True}
    except Exception as e:
        return {"success": False}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)