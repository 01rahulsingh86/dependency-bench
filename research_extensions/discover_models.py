import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from anthropic import Anthropic
from google import genai

load_dotenv(
    dotenv_path=Path.cwd() / ".env"
)


def discover_openai():

    print("\n=== OPENAI MODELS ===")

    client = OpenAI(
        api_key=os.environ["OPENAI_API_KEY"]
    )

    models = client.models.list()

    for model in sorted(
        models.data, key=lambda m: m.id
    ):

        if model.id.startswith((
            "gpt-5",
            "gpt-6",
            "o3",
            "o4"
        )):
            print(model.id)


def discover_anthropic():

    print("\n=== ANTHROPIC MODELS ===")

    client = Anthropic(
        api_key=os.environ["ANTHROPIC_API_KEY"]
    )

    for model in client.models.list():

        if "opus" in model.id:
            print(model.id)

        elif "sonnet" in model.id:
            print(model.id)


def discover_gemini():

    print("\n=== GOOGLE GEMINI MODELS ===")

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"]
    )

    for model in client.models.list():

        name = model.name or ""

        if "gemini" in name and "pro" in name:

            actions = (
                model.supported_actions or []
            )

            if "generateContent" in actions:
                print(name)


for discover in [
    discover_openai,
    discover_anthropic,
    discover_gemini
]:

    try:
        discover()

    except Exception as error:
        print(
            "Discovery failed:",
            type(error).__name__
        )


print("\n=== MODEL DISCOVERY COMPLETE ===")
