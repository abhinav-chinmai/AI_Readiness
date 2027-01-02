from dataclasses import dataclass, field
from sqlalchemy import URL, create_engine


@dataclass
class LlamaIndexGenerator:
    url: URL = field(repr=False)
    tables: tuple[str, ...]
    llm: object = field(repr=False)
    verify_reader: bool = False

    def generate(self, question: str) -> str:
        from llama_index.core import SQLDatabase
        from llama_index.core.embeddings import MockEmbedding
        from llama_index.core.retrievers import NLSQLRetriever

        engine = create_engine(self.url, hide_parameters=True, connect_args={"connect_timeout": 5})
        try:
            if self.verify_reader:
                from sqlalchemy import event
                from app.features.structured_data.reader import verify_connection
                event.listen(engine, "connect", lambda dbapi, _: verify_connection(dbapi))
            schema = SQLDatabase(
                engine, include_tables=list(self.tables), sample_rows_in_table_info=0
            )
            generator = NLSQLRetriever(
                sql_database=schema, tables=list(self.tables), sql_only=True,
                llm=self.llm,
                context_str_prefix=(
                    "Return one MySQL SELECT. Use explicit columns, JOIN ON, standard "
                    "aggregates and short aliases. No comments, subqueries or wildcards "
                    "except COUNT(*). Select only fields needed to answer the question."
                ),
                # Static table selection needs no embedding provider.
                embed_model=MockEmbedding(embed_dim=1),
            )
            return generator.retrieve(question)[0].node.get_content().strip()
        finally:
            engine.dispose()
