
import os
from dotenv import load_dotenv
from adaption import Adaption

load_dotenv()

API_KEY = os.getenv("ADAPTION_API_KEY")
MODEL = os.getenv("ADAPTION_MODEL", "deepseek-v4-flash")

if not API_KEY:
    raise RuntimeError(
        "ADAPTION_API_KEY is missing from the .env file"
    )

client = Adaption(api_key=API_KEY)


def ask_adaption(instructions: str, prompt: str) -> dict:
    response = client.responses.create(
        model=MODEL,
        instructions=instructions,
        input=prompt
    )

    return {
        "text": response.output_text,
        "usage": (
            response.usage.model_dump()
            if response.usage else None
        )
    }
