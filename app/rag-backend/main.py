from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from hubspot import router as hubspot_router
from xero import router as xero_router

app = FastAPI(title="RAG Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"], 
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(hubspot_router)
app.include_router(xero_router)

class ChatRequest(BaseModel):
    question: str

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.post("/api/chat")
def chat(req: ChatRequest):
    
    return {"answer": f"You asked: {req.question}", "sources": []}