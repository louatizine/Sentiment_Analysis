import os
import requests
import streamlit as st
from datetime import datetime
from dotenv import load_dotenv

# Load .env for local runs
load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")


st.set_page_config(page_title="Multilingual Sentiment", layout="centered")

st.title("Multilingual Sentiment Analyzer")
st.write("Enter text in any language and get sentiment predictions.")

with st.form(key="analyze_form"):
    text = st.text_area("Text to analyze", height=150)
    submitted = st.form_submit_button("Analyze Sentiment")

if submitted:
    if not text.strip():
        st.warning("Please enter some text.")
    else:
        payload = {"text": text}
        try:
            resp = requests.post(f"{BACKEND_URL}/analyze", json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            st.success(f"Sentiment: {data.get('sentiment')} (confidence: {data.get('confidence'):.2f})")
            st.write(f"Timestamp: {data.get('timestamp')}")
        except Exception as e:
            st.error(f"Analysis failed: {e}")

st.write("---")
st.header("History")
try:
    h = requests.get(f"{BACKEND_URL}/history")
    h.raise_for_status()
    history = h.json().get("results", [])
    if not history:
        st.info("No history yet.")
    else:
        for item in history:
            st.markdown(f"**{item.get('sentiment')}** — {item.get('confidence'):.2f} — {item.get('timestamp')}")
            st.write(item.get('text'))
            st.write("---")
except Exception as e:
    st.error(f"Failed to load history: {e}")
