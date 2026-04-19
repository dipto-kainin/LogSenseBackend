from langchain_groq import ChatGroq

from shared.config import Settings


class GroqLLMFactory:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _build(self, model_name: str, temperature: float) -> ChatGroq:
        if not self.settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is required to run the agent pipeline.")
        return ChatGroq(
            api_key=self.settings.groq_api_key,
            model_name=model_name,
            temperature=temperature,
        )

    def review_model(self) -> ChatGroq:
        return self._build(self.settings.groq_review_model, 0.1)

    def summary_model(self) -> ChatGroq:
        return self._build(self.settings.groq_summary_model, 0.2)

    def trigger_model(self) -> ChatGroq:
        return self._build(self.settings.groq_trigger_model, 0.2)

