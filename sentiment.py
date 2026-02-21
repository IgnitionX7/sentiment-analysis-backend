import os
import time
import requests


HF_MODEL_URL = (
    "https://router.huggingface.co/hf-inference/models/"
    "cardiffnlp/twitter-roberta-base-sentiment"
)

LABEL_MAP = {
    "LABEL_0": "negative",
    "LABEL_1": "neutral",
    "LABEL_2": "positive",
}

MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds


def _call_hf_api(headers, text):
    """Send a single text to HF Inference API with retry on cold start."""
    for attempt in range(MAX_RETRIES):
        response = requests.post(
            HF_MODEL_URL,
            headers=headers,
            json={"inputs": text},
            timeout=30,
        )

        if response.status_code == 503:
            time.sleep(RETRY_DELAY)
            continue

        if response.status_code != 200:
            raise RuntimeError(
                f"HuggingFace API error ({response.status_code}): {response.text}"
            )

        return response.json()

    raise RuntimeError("HuggingFace model did not load after retries")


def analyze_sentiment(texts):
    """Analyze sentiment for a list of texts using HuggingFace Inference API.

    Processes each text individually to get reliable label/score results.
    Retries on 503 (model cold start).
    """
    api_token = os.getenv("HF_API_TOKEN")
    if not api_token:
        raise RuntimeError("HF_API_TOKEN not set in environment")

    headers = {"Authorization": f"Bearer {api_token}"}

    results = []
    for text in texts:
        # Response for single input: [[{label, score}, {label, score}, {label, score}]]
        raw = _call_hf_api(headers, text)
        scores = raw[0]
        top = max(scores, key=lambda x: x["score"])
        results.append({
            "label": LABEL_MAP.get(top["label"], top["label"]),
            "score": round(top["score"], 4),
        })

    return results
