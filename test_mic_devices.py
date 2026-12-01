import speech_recognition as sr

print("Available microphones:")
for i, name in enumerate(sr.Microphone.list_microphone_names()):
    print(i, "->", name)

print("\nTesting microphone index 1...")
r = sr.Recognizer()

with sr.Microphone(device_index=1) as source:
    print("Adjusting for noise...")
    r.adjust_for_ambient_noise(source, duration=1)

    print("Speak NOW: left click")
    audio = r.listen(source, timeout=10, phrase_time_limit=5)

print("Processing...")

try:
    text = r.recognize_google(audio)
    print("RESULT:", text)
except sr.UnknownValueError:
    print("Could not understand the audio.")
except sr.RequestError as e:
    print("Google recognition error:", e)