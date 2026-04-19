from shared.config import Settings


def test_default_groq_models_are_configured() -> None:
    settings = Settings()
    assert settings.groq_review_model
    assert settings.groq_summary_model
    assert settings.groq_trigger_model
