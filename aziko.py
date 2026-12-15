import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

chat = client.chats.create(
    model="gemini-3.5-flash-lite",
    config=types.GenerateContentConfig(
        system_instruction="You are a smart assistant named Aziko. Your answers are clear, concise, and helpful."
    ),
)

print("Welcome to Aziko AI (Terminal Mode)! Type your question (or 'exit' to quit):")

while True:
    user_input = input("\nYou: ").strip()
    if not user_input or user_input.lower() in ("exit", "quit"):
        print("Aziko: Goodbye!")
        break

    try:
        response = chat.send_message(user_input)
        print(f"\nAziko: {response.text}")
    except Exception as e:
        print(f"\nAziko: Server is busy right now, retrying in 2 seconds... ({e})")
        time.sleep(2)
        try:
            response = chat.send_message(user_input)
            print(f"\nAziko: {response.text}")
        except Exception as retry_err:
            print(f"\nAziko: Still busy, please try again. ({retry_err})")