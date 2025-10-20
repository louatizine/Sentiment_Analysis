# frontend/app.py
import os
import requests
import streamlit as st
from dotenv import load_dotenv

# Load .env for local runs
load_dotenv()

BACKEND_URL = os.environ.get("BACKEND_URL", "http://backend:8000")
REQUEST_TIMEOUT = int(os.environ.get("REQUEST_TIMEOUT", "120"))

# session state defaults
if "loading" not in st.session_state:
    st.session_state.loading = False
if "last_result" not in st.session_state:
    st.session_state.last_result = None

def call_backend_analyze(text: str) -> dict:
    try:
        resp = requests.post(
            f"{BACKEND_URL}/analyze",
            json={"text": text},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "text": data.get("text", text),
            "sentiment": data.get("sentiment", "N/A"),
            "confidence": data.get("confidence")
            if isinstance(data.get("confidence"), (int, float, str))
            else None,
            "timestamp": data.get("timestamp", "N/A"),
            "error": data.get("detail") or data.get("error"),
        }
    except requests.exceptions.ReadTimeout:
        return {
            "text": text,
            "sentiment": "N/A",
            "confidence": None,
            "timestamp": "N/A",
            "error": "Backend read timed out.",
        }
    except Exception as e:
        return {
            "text": text,
            "sentiment": "N/A",
            "confidence": None,
            "timestamp": "N/A",
            "error": f"Backend request failed: {e}",
        }

def get_history() -> list:
    try:
        h = requests.get(f"{BACKEND_URL}/history", timeout=REQUEST_TIMEOUT)
        h.raise_for_status()
        data = h.json()
        return data.get("results", []) if isinstance(data, dict) else []
    except Exception as e:
        st.error(f"Failed to load history: {e}")
        return []

# Streamlit UI
st.set_page_config(page_title="Multilingual Sentiment Analyzer", layout="centered")
st.title("🌐 Multilingual Sentiment Analyzer")
st.write("Enter text in any language and get sentiment predictions.")

examples = [
    "",
    "I love this product, it's amazing!",
    "This is the worst experience I've had.",
    "El servicio fue excelente y rápido.",
    "C'est un produit correct, rien d'extraordinaire."
]
example = st.selectbox("Examples (choose to prefill)", options=examples, index=0)

with st.form(key="analyze_form"):
    text = st.text_area("Text to analyze", value=example or "", height=150)
    submitted = st.form_submit_button("Analyze Sentiment")

if submitted:
    if not text or not text.strip():
        st.warning("Please enter some text.")
    else:
        st.session_state.loading = True
        with st.spinner("Analyzing sentiment..."):
            result = call_backend_analyze(text)
        st.session_state.loading = False
        st.session_state.last_result = result

        with st.expander("🔍 Debug - Raw result", expanded=False):
            st.write(result)

        if result is None:
            st.error("No response received from backend")
        elif not isinstance(result, dict):
            st.error(f"Unexpected response type: {type(result)}")
        elif result.get("error"):
            st.error(f"Backend error: {result['error']}")
        else:
            sentiment = result.get("sentiment", "N/A")
            confidence = result.get("confidence")
            timestamp = result.get("timestamp", "N/A")

            if confidence is None:
                confidence_str = "N/A"
            else:
                try:
                    confidence_str = f"{float(confidence):.2f}"
                except Exception:
                    confidence_str = str(confidence)

            st.success(f"Sentiment: {sentiment} (confidence: {confidence_str})")
            st.write(f"Timestamp: {timestamp}")

            history = get_history()
            if history:
                st.info("History refreshed.")
            else:
                st.info("No history available yet.")

# Last result box (persist across reruns)
if st.session_state.last_result:
    st.write("---")
    st.subheader("Last result")
    lr = st.session_state.last_result
    conf_display = "N/A"
    try:
        if lr.get("confidence") is not None:
            conf_display = f"{float(lr.get('confidence')):.2f}"
    except Exception:
        conf_display = str(lr.get("confidence"))
    st.write(f"Sentiment: **{lr.get('sentiment','N/A')}** — confidence: {conf_display}")
    st.write(lr.get("text", ""))

# History section (fetched each run)
st.write("---")
st.header("📜 Analysis History")
history = get_history()
if not history:
    st.info("No history yet.")
else:
    for item in history:
        if not isinstance(item, dict):
            st.write("Invalid history item:", item)
            continue
        sentiment = item.get("sentiment", "N/A")
        confidence = item.get("confidence")
        timestamp = item.get("timestamp", "N/A")
        text_content = item.get("text", "")
        if confidence is None:
            confidence_str = "N/A"
        else:
            try:
                confidence_str = f"{float(confidence):.2f}"
            except Exception:
                confidence_str = "N/A"
        st.markdown(f"**{sentiment}** — confidence: {confidence_str} — {timestamp}")
        st.write(text_content)
        st.write("---")