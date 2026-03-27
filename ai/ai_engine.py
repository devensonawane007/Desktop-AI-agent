"""
JARVIS AI Engine
Unified AI interface with local/cloud routing and fallback logic.
"""

from typing import Optional
from core.command_schema import Command
from ai.local_llm import local_llm
from ai.cloud_llm import cloud_llm
from ai.classifier import classify_intent
from utils.helpers import safe_json_parse
from utils.logger import setup_logger

log = setup_logger("ai.engine")


class AIEngine:
    """Unified AI processing with intelligent routing."""

    def __init__(self):
        self._context: list[dict] = []

    def add_context(self, role: str, content: str):
        """Add a message to the conversation context."""
        self._context.append({"role": role, "content": content})
        # Keep context window manageable
        if len(self._context) > 20:
            self._context = self._context[-20:]

    def clear_context(self):
        """Clear conversation context."""
        self._context.clear()

    async def process(self, user_input: str) -> tuple[Optional[Command], str]:
        """Process user input and return (command_or_none, response_text).
        
        Returns:
            Tuple of (Command if actionable, response text for display/speech)
        """
        self.add_context("user", user_input)

        # Classify intent
        intent = classify_intent(user_input)
        log.info(f"Intent: {intent} for: '{user_input[:80]}'")

        # Route to appropriate AI
        raw_response = None

        if intent == "complex_reasoning":
            # Try cloud first for complex tasks
            raw_response = await self._try_cloud(user_input, use_flash=True)
            if not raw_response:
                # Fall back to local
                raw_response = await self._try_local(user_input)
        else:
            # Try local first for simple commands and conversation
            raw_response = await self._try_local(user_input)
            if not raw_response:
                # Fall back to cloud (lite model)
                raw_response = await self._try_cloud(user_input, use_flash=False)

        # If both fail, provide a fallback
        if not raw_response:
            response_text = "I'm having trouble connecting to my AI models. Please check that Ollama is running or that a Gemini API key is configured."
            self.add_context("assistant", response_text)
            return None, response_text

        # Parse the response
        return self._parse_response(raw_response)

    async def _try_local(self, prompt: str) -> Optional[str]:
        """Attempt local LLM generation."""
        if not local_llm.is_available():
            log.debug("Local LLM not available, skipping")
            return None

        import asyncio
        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(
                None, local_llm.generate, prompt, self._context
            )
            return result
        except Exception as e:
            log.error(f"Local LLM failed: {e}")
            return None

    async def _try_cloud(self, prompt: str, use_flash: bool = False) -> Optional[str]:
        """Attempt cloud LLM generation."""
        if not cloud_llm.is_available():
            log.debug("Cloud LLM not available, skipping")
            return None

        import asyncio
        loop = asyncio.get_event_loop()
        try:
            result = await loop.run_in_executor(
                None, cloud_llm.generate, prompt, self._context, use_flash
            )
            return result
        except Exception as e:
            log.error(f"Cloud LLM failed: {e}")
            return None

    def _parse_response(self, raw: str) -> tuple[Optional[Command], str]:
        """Parse AI response into Command + display text. Retries if JSON is invalid."""
        parsed = safe_json_parse(raw)

        if not parsed:
            # JSON parse failed — attempt to extract actionable content anyway
            log.warning(f"Non-JSON response, treating as conversational: {raw[:100]}")
            self.add_context("assistant", raw)
            return None, raw

        action = parsed.get("action", "")

        if action == "respond":
            # Conversational response — no command to execute
            text = parsed.get("target", "") or parsed.get("message", "") or str(parsed)
            self.add_context("assistant", text)
            return None, text

        # It's an actionable command
        command = Command.from_dict(parsed)
        if command:
            command.raw_response = raw
            response_text = f"Executing: {command.action}"
            if command.target:
                response_text += f" → {command.target}"
            self.add_context("assistant", response_text)
            return command, response_text
        else:
            # Malformed command
            self.add_context("assistant", raw)
            return None, raw


# Global AI engine instance
ai_engine = AIEngine()
