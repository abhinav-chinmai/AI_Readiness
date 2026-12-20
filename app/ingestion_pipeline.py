import os
from pathlib import Path
from core.constants import env

print("Gemini API Key is set:", env.GEMINI_API_KEY is not None)
print("Gemini Model:", env.GEMINI_MODEL)

from src.chat.ingestion.discovery import discover_dir, process_file

file_path = Path(os.path.abspath("../Data/PPT_with_multiple_slides.pptx"))
process_file(file_path)

# if __name__ == "__main__":
#     data_dir = Path(os.path.abspath("../Data"))
#     print('-'*100)
#     print(f"Starting discovery in directory: {data_dir}")
#     print('-'*100)
#     discover_dir(data_dir)
