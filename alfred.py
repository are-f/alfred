# ALFRED - Voice Assistant powered by Gemini and Faster-Whisper
import keyboard
import requests
import threading
import subprocess
import tempfile
import sounddevice as sd
import soundfile as sf
import numpy as np
import os
import time
import playsound    
from faster_whisper import WhisperModel
import simpleaudio as sa    

# CONFIG

WEBHOOK_URL = "http://localhost:5678/webhook-test/alfred"

PIPER_EXE = r"piper\piper.exe"
PIPER_MODEL = r"en_US-norman-medium.onnx"

SAMPLE_RATE = 16000

# GLOBALS

conversation_mode = False
speaking = False

# LOAD WHISPER

print("Loading Faster-Whisper...")

model = WhisperModel(
    "base",
    device="cpu",
    compute_type="int8"
)

print("Whisper Ready")

# TTS

def _speak_worker(text):
    global speaking

    speaking = True

    try:

        wav_file = tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        ).name

        subprocess.run(
            [
                PIPER_EXE,
                "--model",
                PIPER_MODEL,
                "--output_file",
                wav_file
            ],
            cwd=r"piper",
            input=text.encode("utf-8"),
            check=True
        )

        # Plays audio and waits until it finishes
        wave_obj = sa.WaveObject.from_wave_file(wav_file)

        play_obj = wave_obj.play()

        play_obj.wait_done()

        # Cleanup temp file
        if os.path.exists(wav_file):
            os.remove(wav_file)

    except Exception as e:
        print("Piper Error:", e)

    finally:
        speaking = False

def speak(text):

    t = threading.Thread(
        target=_speak_worker,
        args=(text,),
        daemon=True
    )

    t.start()

# RECORD AUDIO

import queue

def record_audio_vad(sample_rate=16000, threshold=0.01, silence_duration=1.0):
    print("Listening...")
    
    q = queue.Queue()
    
    def callback(indata, frames, time, status):
        if status:
            print(status)
        q.put(indata.copy())

    audio_chunks = []
    speech_started = False
    silence_counter = 0
    chunk_duration = 0.1  # Smaller, smoother chunks
    
    # Open a non-blocking stream
    stream = sd.InputStream(samplerate=sample_rate, channels=1, dtype='float32', 
                            callback=callback, blocksize=int(sample_rate * chunk_duration))
    
    with stream:
        while True:
            try:
                chunk = q.get(timeout=1.0)
            except queue.Empty:
                continue
                
            volume = np.abs(chunk).mean()
            
            if not speech_started:
                if volume > threshold:
                    speech_started = True
                    print("Speech detected...")
                    audio_chunks.append(chunk)
                continue
            
            audio_chunks.append(chunk)
            
            if volume < threshold:
                silence_counter += chunk_duration
            else:
                silence_counter = 0
                
            if silence_counter >= silence_duration:
                break

    # Process and save
    audio = np.concatenate(audio_chunks)
    wav_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    sf.write(wav_file, audio, sample_rate)
    return wav_file

# STT

def transcribe(audio_file):
    # beam_size=5 allows the model to look at multiple paths instead of guessing blindly
    segments, _ = model.transcribe(
        audio_file,
        beam_size=5,
        vad_filter=True, # Uses Faster-Whisper's built-in Silero VAD to clean up the clip
        word_timestamps=False
    )

    text = " ".join(segment.text for segment in segments).strip()
    return text
# GEMINI VIA N8N

def ask_alfred(query):

    payload = {
        "query": query
    }

    response = requests.post(
        WEBHOOK_URL,
        json=payload,
        timeout=120
    )

    return response.text.strip()

# MAIN LOOP

def conversation_loop():

    global conversation_mode

    while conversation_mode:

        while speaking and conversation_mode:
            time.sleep(0.2)

        if not conversation_mode:
            break

        try:

            audio_file = record_audio_vad()

            user_text = transcribe(audio_file)

            if not user_text:
                continue

            print(f"\nYou: {user_text}")

            response = ask_alfred(user_text)

            print(f"\nAlfred: {response}")

            speak(response)

        except Exception as e:
            print("Error:", e)

# TOGGLE

def toggle_alfred():

    global conversation_mode

    if not conversation_mode:

        conversation_mode = True

        print("\n=== ALFRED ON ===")

        threading.Thread(
            target=conversation_loop,
            daemon=True
        ).start()

        speak("Alfred activated.")

    else:

        conversation_mode = False

        print("\n=== ALFRED OFF ===")

        speak("Alfred deactivated.")

# START

print("=" * 40)
print("ALFRED READY")
print("Press Ctrl + Alt + A")
print("=" * 40)

keyboard.add_hotkey(
    "ctrl+alt+a",
    toggle_alfred
)

keyboard.wait()