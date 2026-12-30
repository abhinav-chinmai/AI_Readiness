import logging
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import env
from app.features.response.context_builder import ContextBuilder
from app.features.response.models import RAGResponse
from app.features.response.rag_service import RAGPipeline
from app.features.retrieval.retriever import Retriever
from .dependencies import get_index, index_lock

router = APIRouter()
logger = logging.getLogger(__name__)


class ChatRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1)
    mode: Literal["rag"] = "rag"


class SharedRetriever(Retriever):
    def retrieve(self, *args, **kwargs):
        # Release the index before the network call so uploads can continue.
        with index_lock:
            return super().retrieve(*args, **kwargs)


class AnswerGenerator:
    def generate(self, query: str, context: str) -> str:
        # Empty searches return from RAGPipeline without requiring Gemini.
        from app.providers.gemini import GeminiClient
        llm = GeminiClient(model_id=env.GEMINI_MODEL, api_key=env.GEMINI_API_KEY)
        try:
            return llm.generate(query=query, context=context)
        finally:
            llm.client.close()


@router.post("/chat", response_model=RAGResponse)
def chat(body: ChatRequest) -> RAGResponse:
    try:
        with index_lock:
            index = get_index()
        retriever = SharedRetriever(index.embedding_generator, index.vector_store)
        pipeline = RAGPipeline(retriever, ContextBuilder(), AnswerGenerator())
        return pipeline.query(body.question)
    except Exception as error:
        logger.error("Chat provider failed: %s", type(error).__name__)
        raise HTTPException(503, "Document search or answer generation is unavailable.") from error
