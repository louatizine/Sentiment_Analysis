import os
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from pymongo import MongoClient
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
from dotenv import load_dotenv

# Load variables from .env when available (useful for local runs)
load_dotenv()


MODEL_NAME = os.getenv("MODEL_NAME", "tabularisai/multilingual-sentiment-analysis")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB", "sentiment_db")


class AnalyzeRequest(BaseModel):
    text: str


class AnalyzeResponse(BaseModel):
    sentiment: str
    confidence: float
    language: Optional[str]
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


# Load model once at startup
nlp = None


@app.on_event("startup")
def startup_event():
    global nlp
    # Load tokenizer and model explicitly to pass token if provided
    token = HUGGINGFACE_TOKEN
    if token:
        # set environment var so huggingface libs can access it
        os.environ["HF_HOME"] = os.getenv("HF_HOME", "/root/.cache/huggingface")
        os.environ["HUGGINGFACE_HUB_TOKEN"] = token

    # Instantiate pipeline once
    try:
        tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
        model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
        nlp = pipeline("sentiment-analysis", model=model, tokenizer=tokenizer)
        # quick warm-up (no-op)
    except Exception as e:
        print("Failed to load model:", e)
        raise


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest):
    global nlp
    if nlp is None:
        raise HTTPException(status_code=500, detail="Model not loaded")

    text = req.text
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text must be provided")

    # Run model
    try:
        result = nlp(text, return_all_scores=False)
        # result is a list of dicts when single input
        if isinstance(result, list) and len(result) > 0:
            r = result[0]
            sentiment = r.get("label")
            confidence = float(r.get("score", 0.0))
        else:
            raise ValueError("Unexpected model output")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model inference failed: {e}")

    # language detection is not provided by this model; set to None
    language = None
    timestamp = datetime.utcnow()

    # Save to MongoDB
    try:
        db = get_db()
        collection = db["sentiments"]
        doc = {
            "text": text,
            "sentiment": sentiment,
            "confidence": confidence,
            "language": language,
            "timestamp": timestamp,
        }
        collection.insert_one(doc)
    except Exception as e:
        print("Warning: failed to save to MongoDB:", e)

    return AnalyzeResponse(sentiment=sentiment, confidence=confidence, language=language, timestamp=timestamp)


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
