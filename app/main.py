import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.models import ChatRequest, ChatResponse, HealthResponse
from app.agent import RecommendationAgent
from app.retriever import AssessmentRetriever
from app.utils import CatalogParser

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = FastAPI(title="SHL Assessment Recommendation Agent", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

retriever = None
agent = None


def initialize_service():
    global retriever, agent
    logger.info("Initializing service...")
    try:
        catalog_path = os.path.join("data", "catalog.json")
        assessments = CatalogParser.parse_catalog(catalog_path)
        logger.info(f"Loaded {len(assessments)} assessments")
        retriever = AssessmentRetriever()
        retriever.build_index(assessments)
        agent = RecommendationAgent(retriever)
        logger.info("Service initialized!")
        return True
    except Exception as e:
        logger.error(f"Init failed: {e}", exc_info=True)
        return False


@app.on_event("startup")
async def startup():
    initialize_service()


@app.get("/health")
async def health():
    if agent is None:
        if initialize_service():
            return HealthResponse(status="ok")
        return JSONResponse(status_code=503, content={"status": "initializing"})
    return HealthResponse(status="ok")


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    global agent
    if agent is None:
        if not initialize_service():
            raise HTTPException(status_code=503, detail="Service initializing")
    try:
        history = []
        for msg in request.conversation_history:
            if isinstance(msg, dict):
                history.append(msg)
        response = agent.process_message(conversation_history=history, user_message=request.user_message)
        return response
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)