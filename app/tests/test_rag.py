from pathlib import Path

from experiments.test_chunking import chunk_directory
from core.constants import env
from src.chat.indexing.embeddings import EmbeddingGenerator
from src.chat.indexing.vector_store import VectorStore
from src.chat.retrieval.retriever import Retriever
from src.chat.generation.context_builder import ContextBuilder
from src.chat.generation.llm import GeminiClient
from src.chat.rag_pipeline import RAGPipeline


DATA_DIR = Path(env.DATA_DIR)
TOP_K = 5
REINDEX = True


def main():

    embedding_generator = EmbeddingGenerator()

    vector_store = VectorStore(
        path="./storage/qdrant",
        collection_name="document_chunks",
        dimension=embedding_generator.dimension,
    )

    try:

        # Index all supported files in the Docs directory.
        if REINDEX or vector_store.count() == 0:

            print(f"\nProcessing directory: {DATA_DIR.resolve()}")

            chunks = chunk_directory(DATA_DIR)

            if chunks:
                print(f"\nGenerating embeddings for {len(chunks)} chunks")

                embeddings = embedding_generator.embed_documents(
                    chunks
                )

                print("Embedding shape:", embeddings.shape)

                vector_store.upsert(
                    chunks=chunks,
                    embeddings=embeddings,
                )

                print("Indexing completed")
            else:
                print("No chunks found to index")

        # Initialize retrieval.
        retriever = Retriever(
            embedding_generator=embedding_generator,
            vector_store=vector_store,
        )

        # Initialize RAG pipeline.
        pipeline = RAGPipeline(
            retriever=retriever,
            context_builder=ContextBuilder(),
            llm=GeminiClient(),
        )

        print("\nIndexed chunks:", vector_store.count())
        print("RAG pipeline initialized")

        while True:

            query = input("\nEnter query: ").strip()

            if query.lower() in {"exit", "quit"}:
                break

            if not query:
                continue

            try:

                response = pipeline.query(
                    query=query,
                    top_k=TOP_K,
                )

                print("\nANSWER")
                print("=" * 80)
                print(response.answer)

                print("\nRETRIEVED SOURCES")
                print("=" * 80)

                for source in response.sources:

                    print(
                        f"[Source {source.source_id}] "
                        f"{source.source_file} | "
                        f"Pages: {source.page_numbers} | "
                        f"Score: {source.score:.4f}"
                    )

            except Exception as exc:
                print(f"\nQuery failed: {exc}")

    finally:
        vector_store.close()


if __name__ == "__main__":
    main()