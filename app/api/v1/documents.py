from core.constants import binary_extensions
from fastapi import FastAPI
import os
app = FastAPI()

@app.get("/documents/metadata")
async def read_documents_metadata():
    metadata = []
    for filename in os.listdir(os.path.join(os.getcwd(), "/data")):
        file_path = os.path.join(os.getcwd(), "../Docs", filename)
        file_size = os.path.getsize(file_path)
        metadata.append({"filename": filename, "size": file_size})
    return {"metadata": metadata}

@app.get("/documents/{filename}")
async def read_document(filename: str):
    file_path = os.path.join(os.getcwd(),"../Docs", filename)
    if os.path.exists(file_path):
        read_mode = "r"
        print(tuple(binary_extensions))
        if filename.lower().endswith(tuple(binary_extensions)):
            read_mode = "rb"
        with open(file_path, read_mode) as file:
            content = file.read()
        return {"filename": filename, "content": content}
    else:
        return {"error": "File not found or invalid file type"}

@app.get("/documents/data")
async def read_documents():
    print(os.getcwd())
    for file in os.listdir(os.path.join(os.getcwd(), "../Docs")):
        if not file.lower().endswith(tuple(binary_extensions)):
            print(f"Binary file: {file}")
    return {"documents": os.listdir(os.path.join(os.getcwd(), "../Docs"))}

@app.get("/documents")
async def read_documents():
    print(os.getcwd())
        
    return {"documents": os.listdir(os.path.join(os.getcwd(), "../Docs"))}