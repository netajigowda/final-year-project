import speech_recognition as sr

r = sr.Recognizer()

print("Say: left click")

with sr.Microphone() as source:
    print("Adjusting microphone...")
    r.adjust_for_ambient_noise(source, duration=1)

    print("Listening...")
    audio = r.listen(source, timeout=5, phrase_time_limit=5)

print("Processing...")

try:
    text = r.recognize_google(audio)
    print("You said:", text)
except sr.UnknownValueError:
    print("Could not understand the audio.")
except sr.RequestError as e:
    print("Google Speech Recognition error:", e)