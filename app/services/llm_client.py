"""LLM client wrapper supporting OpenRouter and local Ollama."""
from openai import AsyncOpenAI
from app.config import get_settings
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


class LLMClient:
    """Async OpenAI-compatible client that works with OpenRouter or local models."""

    def __init__(self):
        self.client: AsyncOpenAI | None = None
        self.model = settings.llm_model
        self._initialize()

    def _initialize(self):
        """Initialize the OpenAI client with appropriate settings."""
        provider = settings.llm_provider
        base_url = settings.llm_base_url
        api_key = settings.llm_api_key or "not-needed"  # Local models don't need key

        try:
            self.client = AsyncOpenAI(
                base_url=base_url,
                api_key=api_key,
                timeout=60.0
            )
            logger.info(f"LLM client initialized: {provider} ({base_url})")
        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {e}")
            self.client = None

    async def chat(
        self,
        messages: list[dict],
        tools: list[dict] | None = None
    ) -> dict | None:
        """
        Send a chat completion request.

        Args:
            messages: List of message dicts with 'role' and 'content'
            tools: Optional list of tool definitions in OpenAI format

        Returns:
            The assistant's response message dict, or None on error
        """
        if not self.client:
            logger.error("LLM client not available")
            return None

        try:
            kwargs = {
                "model": self.model,
                "messages": messages,
            }
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"

            response = await self.client.chat.completions.create(**kwargs)

            if response.choices:
                return response.choices[0].message
            return None

        except Exception as e:
            logger.error(f"LLM request failed: {e}")
            return None

    @property
    def is_available(self) -> bool:
        return self.client is not None


llm_client = LLMClient()
