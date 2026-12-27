"""Run the local FastAPI service with: python app.py"""
import uvicorn
from backend.api import app

if __name__ == "__main__":
    print("Open http://127.0.0.1:8000 in Chrome or Edge")
    uvicorn.run(app, host="127.0.0.1", port=8000)
