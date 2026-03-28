from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

from app.core.config import get_settings


def get_chat_model() -> BaseChatModel:
    settings = get_settings()
    provider = settings.llm_provider.lower()

    if provider == "openai":
        return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key)

    return ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key)
