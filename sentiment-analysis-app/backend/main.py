import os
import logging
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from pymongo import MongoClient
from transformers import pipeline
from dotenv import load_dotenv
from datetime import datetime

# Load variables from .env when available (useful for local runs)
load_dotenv()


MODEL_NAME = os.getenv("MODEL_NAME", "tabularisai/multilingual-sentiment-analysis")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB", "sentiment_db")


class AnalyzeRequest(BaseModel):
    text: str


class AnalyzeResponse(BaseModel):
    # added text field and default None for language
    text: str
    sentiment: str
    confidence: float
    language: Optional[str] = None
    timestamp: datetime


app = FastAPI(title="Sentiment Analysis API")


def get_db():
    """Return a pymongo Database object. Uses default DB in URI if present, otherwise MONGO_DB."""
    if not MONGO_URI:
        raise RuntimeError("MONGO_URI not set in environment")
    client = MongoClient(MONGO_URI)
    # If URI contains a default database, use it; otherwise use MONGO_DB
    try:
        db = client.get_default_database()
        if db is None:
            db = client[MONGO_DB]
    except Exception:
        db = client[MONGO_DB]
    return db


# add global model container
nlp = None

@app.on_event("startup")
async def startup_load_model():
    # call sync loader from startup (no await)
    load_model()

def load_model():
    """Synchronous model loader usable from sync or async contexts."""
    global nlp
    if nlp is not None:
        return
    model_name = os.getenv("MODEL_NAME", "tabularisai/multilingual-sentiment-analysis")
    token = os.getenv("HUGGINGFACE_TOKEN")
    logging.info("Loading model %s", model_name)
    try:
        # Load tokenizer and model explicitly so we control use_auth_token usage.
        from transformers import AutoTokenizer, AutoModelForSequenceClassification

        hf_kwargs = {"use_auth_token": token} if token else {}
        tokenizer = AutoTokenizer.from_pretrained(model_name, **hf_kwargs)
        model = AutoModelForSequenceClassification.from_pretrained(model_name, **hf_kwargs)

        # Create pipeline with preloaded model + tokenizer
        nlp = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)
        logging.info("Model loaded")
    except Exception:
        logging.exception("Failed to load model")
        raise

@app.get("/ready")
def ready():
    return {"ready": nlp is not None}

@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze(req: AnalyzeRequest):
    global nlp
    try:
        if nlp is None:
            load_model()

        # run model inference
        result = nlp(req.text)
        if isinstance(result, list) and len(result) > 0:
            r = result[0]
            sentiment = r.get("label")
            confidence = float(r.get("score", 0.0))
            language = r.get("language") if isinstance(r.get("language"), str) else None
        else:
            raise ValueError("Unexpected model output")

        # persist to DB (best-effort; log failures but do not break response)
        try:
            db = get_db()
            collection = db["sentiments"]
            doc = {
                "text": req.text,
                "sentiment": sentiment,
                "confidence": confidence,
                "language": language,
                "timestamp": datetime.utcnow(),
            }
            collection.insert_one(doc)
        except Exception:
            logging.exception("Failed to save analysis to DB (continuing)")

        # build and return response
        return AnalyzeResponse(
            text=req.text,
            sentiment=sentiment,
            confidence=confidence,
            language=language,
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        # log and return structured error instead of crashing
        import traceback as _tb
        print("ERROR in /analyze:", e)
        _tb.print_exc()
        # return HTTP 500 with JSON body containing error message
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/history")
def history(limit: int = 100):
    try:
        db = get_db()
        collection = db["sentiments"]
        docs = list(collection.find().sort("timestamp", -1).limit(limit))
        # Convert ObjectId and datetime to serializable types
        out = []
        for d in docs:
            out.append({
                "text": d.get("text"),
                "sentiment": d.get("sentiment"),
                "confidence": float(d.get("confidence", 0.0)),
                "language": d.get("language"),
                "timestamp": d.get("timestamp"),
            })
        return {"count": len(out), "results": out}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch history: {e}")
