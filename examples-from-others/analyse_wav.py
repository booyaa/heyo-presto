import os
import wave

def analyze_wav(file_path):
    with wave.open(file_path, 'rb') as wav_file:
        print("Number of channels:", wav_file.getnchannels())
        print("Sample width (bytes):", wav_file.getsampwidth())
        print("Frame rate (samples per second):", wav_file.getframerate())
        print("Number of frames:", wav_file.getnframes())
        print("Duration (seconds):", wav_file.getnframes() / wav_file.getframerate())

analyze_wav('r2d2-cheerful.wav')