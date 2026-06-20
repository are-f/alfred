# # import sounddevice as sd
# # import soundfile as sf

# # print("Recording for 5 seconds...")

# # audio = sd.rec(
# #     int(5 * 16000),
# #     samplerate=16000,
# #     channels=1
# # )

# # sd.wait()

# # sf.write("test.wav", audio, 16000)

# # print("Saved test.wav")
# from faster_whisper import WhisperModel

# model = WhisperModel(
#     "base",
#     device="cpu",
#     compute_type="int8"   
# )

# print("Loaded")
import simpleaudio as sa

wave_obj = sa.WaveObject.from_wave_file("C:\\Users\\devra\\Desktop\\alfred\\piper\\test.wav")
play_obj = wave_obj.play()
play_obj.wait_done()

print("Done")

