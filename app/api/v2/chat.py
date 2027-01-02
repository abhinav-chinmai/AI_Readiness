import logging
from uuid import UUID

from app.features.response import history

from app.features.structured_data.service import DatabaseAnswer, SQLPreview, StructuredDataService
from app.features.structured_data.policy import Rejected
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
    conversation_id: UUID | None = None
    mode: Literal["rag", "sql", "database"] = "rag"


class SharedRetriever(Retriever):
    def retrieve(self, *args, **kwargs):
        # Release the index before the network call so uploads can continue.
        with index_lock:
            return super().retrieve(*args, **kwargs)


class AnswerGenerator:
    def generate(self, query: str, context: str) -> str:
        # Empty searches return from RAGPipeline without requiring Gemini.
        llm = env.build_ai("response")
        try:
            return llm.generate(query=query, context=context)
        finally:
            llm.client.close()


def preview_sql(question: str) -> SQLPreview:
    try:
        generator = env.build_sql_generator(reader=bool(env.MYSQL_READ_USER or env.MYSQL_READ_PASSWORD))
        return StructuredDataService(generator).preview(question)
    except Exception as error:
        logger.error("SQL preview failed: %s", type(error).__name__)
        raise HTTPException(503, "SQL preview unavailable. Check MySQL and Gemini settings.") from None


@router.get("/conversations")
def conversations():
    return history.recent()


@router.get("/conversations/{conversation_id}")
def saved_turns(conversation_id: UUID):
    return history.turns(str(conversation_id))


@router.post("/chat", response_model=RAGResponse | SQLPreview | DatabaseAnswer)
def chat(body: ChatRequest) -> RAGResponse | SQLPreview | DatabaseAnswer:
    # Existing API clients can continue to make stateless requests.
    if body.conversation_id is None:
        return answer(body)
    turn_id = history.start(str(body.conversation_id), body.question, body.mode)
    try:
        result = answer(body)
    except Exception as error:
        detail = error.detail if isinstance(error, HTTPException) else "Reply unavailable."
        history.finish(turn_id, error=str(detail))
        raise
    history.finish(turn_id, response=result.model_dump_json())
    return result


def answer(body: ChatRequest) -> RAGResponse | SQLPreview | DatabaseAnswer:
    if body.mode == "database":
        try:
            return StructuredDataService(env.build_sql_generator(reader=True)).ask(body.question)
        except Rejected:
            raise HTTPException(422, "Query outside the allowed read-only SQL subset. Try a simpler question.") from None
        except PermissionError:
            raise HTTPException(503, "Ask Database requires a dedicated local read-only Vertex account.") from None
        except Exception as error:
            logger.error("Database request failed: %s", type(error).__name__)
            raise HTTPException(503, "Database query unavailable. Check reader grants, model and timeout.") from None
    if body.mode == "sql":
        return preview_sql(body.question)

    try:
        with index_lock:
            index = get_index()
        retriever = SharedRetriever(index.embedding_generator, index.vector_store)
        pipeline = RAGPipeline(retriever, ContextBuilder(), AnswerGenerator())
        return pipeline.query(body.question)
    except Exception as error:
        logger.error("Chat provider failed: %s", type(error).__name__)
        raise HTTPException(503, "Document search or answer generation is unavailable.") from error
