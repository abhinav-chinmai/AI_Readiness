import os
from typing import Protocol

from dotenv import load_dotenv
from google import genai
from google.genai import types

from app.features.response.prompts import SYSTEM_PROMPT, build_user_prompt


class LLMClient(Protocol):

    def generate(
        self,
        query: str,
        context: str,
    ) -> str:
        ...


class GeminiClient:

    def __init__(
        self,
        model_id: str | None = None,
        api_key: str | None = None,
    ):

        load_dotenv()

        api_key = api_key or os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is not configured"
            )

        self.model_id = model_id or os.getenv(
            "GEMINI_MODEL",
            "gemini-2.5-flash",
        )

        self.client = genai.Client(api_key=api_key)

    def generate(
        self,
        query: str,
        context: str,
    ) -> str:

        response = self.client.models.generate_content(
            model=self.model_id,
            contents=build_user_prompt(
                query=query,
                context=context,
            ),
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.2,
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty response"
            )

        return response.text