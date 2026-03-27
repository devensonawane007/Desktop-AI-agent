"""
JARVIS Cloud LLM Integration
Google Gemini API integration for complex reasoning fallback.
"""

from typing import Optional
from config import config
from utils.logger import setup_logger

log = setup_logger("ai.cloud_llm")

# Import the system prompt from local_llm
from ai.local_llm import SYSTEM_PROMPT


class CloudLLM:
    """Google Gemini-based cloud language model client."""

    def __init__(self):
        self.api_key = config.ai.gemini_api_key
        self.flash_model = config.ai.gemini_flash_model
        self.lite_model = config.ai.gemini_lite_model
        self.timeout = config.ai.cloud_timeout
        self._client = None
        self._available = None

    def _get_client(self):
        """Lazy-initialize the Gemini client."""
        if self._client is None and self.api_key:
            try:
                from google import genai
                self._client = genai.Client(api_key=self.api_key)
                log.info("Gemini client initialized")
            except Exception as e:
                log.error(f"Failed to init Gemini client: {e}")
                self._client = None
        return self._client

    def is_available(self) -> bool:
        """Check if Gemini API is configured and reachable."""
        if self._available is not None:
            return self._available
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            log.info("Gemini API key not configured")
            self._available = False
            return False
        client = self._get_client()
        self._available = client is not None
        return self._available

    def generate(self, prompt: str, context: list[dict] = None,
                 use_flash: bool = False) -> Optional[str]:
        """Generate a response using Gemini.
        
        Args:
            prompt: User input text
            context: Previous conversation messages
            use_flash: If True, use the more powerful flash model.
                       If False, use the lighter flash-lite model.
        """
        client = self._get_client()
        if not client:
            return None

        model_name = self.flash_model if use_flash else self.lite_model

        # Build conversation content
        full_prompt = f"{SYSTEM_PROMPT}\n\n"
        if context:
            for msg in context[-config.ai.max_context_messages:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                full_prompt += f"{role}: {content}\n"

        full_prompt += f"user: {prompt}"

        try:
            from google.genai import types

            response = client.models.generate_content(
                model=model_name,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=1024,
                    response_mime_type="application/json",
                )
            )

            if response and response.text:
                log.debug(f"Cloud LLM ({model_name}): {response.text[:200]}")
                return response.text
            else:
                log.warning(f"Empty response from {model_name}")
                return None

        except Exception as e:
            log.error(f"Gemini API error ({model_name}): {e}")
            return None

    def reset_availability(self):
        """Reset cached availability."""
        self._available = None
        self._client = None


cloud_llm = CloudLLM()
