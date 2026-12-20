from src.chat.retrieval.retriever import Retriever
from src.chat.generation.context_builder import ContextBuilder
from src.chat.generation.llm import LLMClient
from src.chat.generation.models import RAGResponse


class RAGPipeline:

    def __init__(
        self,
        retriever: Retriever,
        context_builder: ContextBuilder,
        llm: LLMClient,
    ):

        self.retriever = retriever
        self.context_builder = context_builder
        self.llm = llm

    def query(
        self,
        query: str,
        top_k: int = 3,
        score_threshold: float | None = None,
    ) -> RAGResponse:

        results = self.retriever.retrieve(
            query=query,
            top_k=top_k,
            score_threshold=score_threshold,
        )

        if not results:
            return RAGResponse(
                query=query,
                answer=(
                    "The available documents do not "
                    "contain enough relevant information "
                    "to answer this question."
                ),
                sources=[],
            )

        context = self.context_builder.build(results)

        answer = self.llm.generate(
            query=query,
            context=context.text,
        )

        return RAGResponse(
            query=query,
            answer=answer,
            sources=context.sources,
        )