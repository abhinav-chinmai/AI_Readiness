from dotenv import load_dotenv
import os

load_dotenv()
binary_extensions = [".png", ".jpg", ".jpeg", ".gif", ".pdf", ".doc", ".docx", ".xls", ".xlsx"]
class Settings:
    def __init__(self):
        self.GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
        self.GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")
        self.EMBEDDING_MODEL = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
        self.DATA_DIR = os.environ.get("DATA_DIR", "../Docs")
        self.MAX_TOKENS = int(os.environ.get("MAX_TOKENS", 384))

env = Settings()