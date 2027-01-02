from dotenv import load_dotenv
from pathlib import Path
import os

ROOT_DIR = Path(__file__).resolve().parents[2]

load_dotenv(ROOT_DIR / ".env")

class Settings:
    def __init__(self):

        # Define directory paths
        self.ROOT_DIR = ROOT_DIR
        self.APP_DIR = ROOT_DIR / "app"
        self.DATA_DIR = self.ROOT_DIR / "data"
        self.UPLOAD_DIR = self.DATA_DIR / "uploads"
        self.EXTRACTED_DIR = self.DATA_DIR / "extracted"
        self.QDRANT_DIR = self.DATA_DIR / "qdrant"
        self.LOG_DIR = self.DATA_DIR / "logs"
        self.TEMP_DIR = self.DATA_DIR / "tmp"
        self.DATABASE_PATH =  self.DATA_DIR / "catalog.sqlite3"

        # Closed provider choices. An unknown selection fails only when used.
        self.AI_PROVIDER = os.getenv("AI_PROVIDER", "gemini")
        self.EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "sentence_transformers")
        self.VECTOR_DB_PROVIDER = os.getenv("VECTOR_DB_PROVIDER", "qdrant")
        self.NL_TO_SQL_PROVIDER = os.getenv("NL_TO_SQL_PROVIDER", "llama_index")
        self.MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
        self.MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
        self.MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "vertex_organization")
        self.MYSQL_USER = os.getenv("MYSQL_USER")
        self.MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
        from app.features.structured_data.policy import TABLES
        self.SQL_TABLES = TABLES
        self.MYSQL_READ_USER = os.getenv("MYSQL_READ_USER")
        self.MYSQL_READ_PASSWORD = os.getenv("MYSQL_READ_PASSWORD")

        # LLM configuration
        self.GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
        self.GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")

        # Embedding model settings
        self.EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
        self.EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))
        self.MAX_TOKENS = int(os.environ.get("MAX_TOKENS", 384))

        # Qdrant configuration
        self.QDRANT_COLLECTION = os.getenv(
            "QDRANT_COLLECTION",
            "document_chunks"
        )

        # Upload configuration
        self.MAX_FILE_SIZE_MB = int(
            os.getenv("MAX_FILE_SIZE_MB", "5")
        )

        # Allowed file extensions for uploads
        self.ALLOWED_EXTENSIONS = {
            ".pdf",
            ".docx",
            ".pptx",
            ".xlsx",
            ".txt",
            ".png",
            ".jpg",
            ".jpeg",
        }

    def build_ai(self, purpose, *, model=None):
        if self.AI_PROVIDER != "gemini":
            raise ValueError("Unsupported AI_PROVIDER")
        model = model or self.GEMINI_MODEL
        if purpose == "ingestion":
            from google import genai
            from google.genai import types
            return genai.Client(api_key=self.GEMINI_API_KEY,
                                http_options=types.HttpOptions(timeout=120_000))
        if purpose == "response":
            from app.providers.ai.gemini import GeminiClient
            return GeminiClient(model_id=model, api_key=self.GEMINI_API_KEY)
        if purpose in ("sql", "database_answer"):
            from llama_index.llms.google_genai import GoogleGenAI
            return GoogleGenAI(model=model, api_key=self.GEMINI_API_KEY)
        raise ValueError("Unknown AI purpose")

    def build_embeddings(self):
        if self.EMBEDDING_PROVIDER != "sentence_transformers":
            raise ValueError("Unsupported EMBEDDING_PROVIDER")
        from app.providers.ai.sentence_transformers import EmbeddingGenerator
        return EmbeddingGenerator(model_id=self.EMBEDDING_MODEL, batch_size=self.EMBEDDING_BATCH_SIZE)

    def build_vector_store(self, dimension):
        if self.VECTOR_DB_PROVIDER != "qdrant":
            raise ValueError("Unsupported VECTOR_DB_PROVIDER")
        from app.providers.vector_db.qdrant import VectorStore
        return VectorStore(path=self.QDRANT_DIR, collection_name=self.QDRANT_COLLECTION,
                           dimension=dimension)

    def build_sql_generator(self, *, username=None, password=None, model=None, reader=False):
        if self.NL_TO_SQL_PROVIDER != "llama_index":
            raise ValueError("Unsupported NL_TO_SQL_PROVIDER")
        from sqlalchemy import URL
        from app.providers.nl_to_sql.llama_index import LlamaIndexGenerator
        if reader:
            config = self.database_reader()
            username, password = config["user"], config["password"]
        username = username or self.MYSQL_USER
        password = password or self.MYSQL_PASSWORD
        if not username or not password or not self.GEMINI_API_KEY:
            raise ValueError("Missing backend credentials")
        url = URL.create("mysql+pymysql", username=username, password=password,
                         host=config['host'] if reader else self.MYSQL_HOST, port=int(self.MYSQL_PORT),
                         database=self.MYSQL_DATABASE)
        return LlamaIndexGenerator(url, self.SQL_TABLES, self.build_ai("sql", model=model), verify_reader=reader)

    def database_reader(self):
        from app.features.structured_data.policy import SCHEMA
        if (self.MYSQL_HOST not in ("localhost", "127.0.0.1", "::1")
                or self.MYSQL_DATABASE != SCHEMA or not self.MYSQL_READ_USER
                or not self.MYSQL_READ_PASSWORD):
            raise PermissionError("Local Vertex reader required")
        return dict(host='127.0.0.1', port=int(self.MYSQL_PORT), database=SCHEMA,
                    user=self.MYSQL_READ_USER, password=self.MYSQL_READ_PASSWORD)

    def init_directories(self):
        """Ensure that all necessary directories exist."""
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)
        self.QDRANT_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)
        self.TEMP_DIR.mkdir(parents=True, exist_ok=True)


env = Settings()
env.init_directories()

if __name__ == "__main__":
    print("Root directory:", env.ROOT_DIR)
    print("Data directory:", env.DATA_DIR)
    print("Upload directory:", env.UPLOAD_DIR)
    print("Extracted directory:", env.EXTRACTED_DIR)
    print("Qdrant directory:", env.QDRANT_DIR)
    print("Log directory:", env.LOG_DIR)
    print("Temp directory:", env.TEMP_DIR)