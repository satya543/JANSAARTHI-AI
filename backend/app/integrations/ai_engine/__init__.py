"""AI engine integration facade (service owned by 24501A0575)."""

from app.services.ai_client import AIServiceProtocol, HttpAIService

__all__ = ["AIServiceProtocol", "HttpAIService"]
