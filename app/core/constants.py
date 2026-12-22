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