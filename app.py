"""Streamlit interface for the Fake News Detection System.

Run with:  streamlit run app.py
"""
import json
import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
from predict import predict_article, load_artifacts  # noqa: E402

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")

st.set_page_config(page_title="Fake News Detection System", page_icon="📰", layout="wide")


@st.cache_resource
def get_artifacts(model_name):
    return load_artifacts(model_name)


def load_test_metrics(model_name):
    path = os.path.join(OUTPUT_DIR, f"{model_name}_test_metrics.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def try_fetch_url(url):
    """Best-effort article extraction from a news URL. Returns (title, text) or (None, error_message)."""
    try:
        import trafilatura
    except ImportError:
        return None, "URL fetching requires the 'trafilatura' package, which is not installed."
    try:
        downloaded = trafilatura.fetch_url(url, no_ssl=True)
        if not downloaded:
            return None, "Could not download the page (check the URL and your internet connection)."
        extracted = trafilatura.extract(downloaded, include_comments=False, with_metadata=True)
        metadata = trafilatura.extract_metadata(downloaded)
        title = metadata.title if metadata and metadata.title else ""
        if not extracted:
            return None, "The page was downloaded but no article text could be extracted."
        return title, extracted
    except Exception as exc:  # best-effort demo feature, any failure is reported, not crashed on
        return None, f"Extraction failed: {exc}"


def attention_html(tokens, attention):
    """Renders the article with a yellow highlight proportional to attention weight."""
    if not attention:
        return "<p><i>Attention weights are only available for the BiLSTM + Attention model.</i></p>"
    max_w = max(attention) if attention else 1.0
    max_w = max(max_w, 1e-8)
    spans = []
    for tok, w in zip(tokens, attention):
        intensity = min(w / max_w, 1.0)
        alpha = 0.15 + 0.65 * intensity
        spans.append(
            f'<span style="background-color: rgba(255, 196, 0, {alpha:.2f}); '
            f'padding: 1px 2px; border-radius: 3px;">{tok}</span>'
        )
    return '<div style="line-height: 2.1; font-size: 0.95rem;">' + " ".join(spans) + "</div>"


st.title("📰 Fake News Detection System")
st.info(
    "**Academic prototype.** This tool estimates whether the *writing style and wording* of an "
    "article resembles the fake or real articles it was trained on. It does **not** verify facts, "
    "check sources, or access the internet for fact-checking. It must not be used as the sole basis "
    "for deciding whether a real news story is true.",
    icon="⚠️",
)

with st.sidebar:
    st.header("Settings")
    model_choice = st.selectbox(
        "Model",
        options=["bilstm_attention", "cnn"],
        format_func=lambda x: {
            "bilstm_attention": "BiLSTM + Attention (recommended)",
            "cnn": "TextCNN (baseline)",
        }[x],
    )
    threshold = st.slider(
        "Decision threshold (P(real) ≥ threshold → REAL)", 0.30, 0.70, 0.50, 0.01
    )

    metrics = load_test_metrics(model_choice)
    if metrics:
        st.caption("Measured on the held-out test set (see Chapter 7 of the report):")
        st.metric("Test accuracy", f"{metrics['accuracy']*100:.1f}%")
        c1, c2 = st.columns(2)
        c1.metric("Precision", f"{metrics['precision']*100:.1f}%")
        c2.metric("Recall", f"{metrics['recall']*100:.1f}%")
        st.metric("F1-score", f"{metrics['f1']*100:.1f}%")
    else:
        st.warning("No measured test metrics found yet for this model. Run evaluate.py first.")

tab_text, tab_url = st.tabs(["Paste article text", "Paste a URL (best effort)"])

title_input, body_input = "", ""

with tab_text:
    title_input = st.text_input("Headline (optional)", key="title_text")
    body_input = st.text_area("Article body", height=250, key="body_text",
                               placeholder="Paste the full text of a news article here...")

with tab_url:
    url = st.text_input("Article URL")
    if st.button("Fetch article from URL"):
        with st.spinner("Downloading and extracting article text..."):
            fetched_title, fetched_text_or_error = try_fetch_url(url)
        if fetched_title is None:
            st.error(fetched_text_or_error)
        else:
            st.session_state["title_text"] = fetched_title
            st.session_state["body_text"] = fetched_text_or_error
            st.success("Article extracted below. Switch to the 'Paste article text' tab, then click Analyze.")
            st.text_area("Extracted preview", fetched_text_or_error, height=150, disabled=True)

st.divider()

if st.button("Analyze", type="primary"):
    body_text = st.session_state.get("body_text", body_input)
    title_text = st.session_state.get("title_text", title_input)

    if not body_text or len(body_text.strip()) < 20:
        st.error("Please paste a longer article (at least a few sentences) before analyzing.")
    else:
        with st.spinner("Running the model..."):
            get_artifacts(model_choice)  # ensures the model is cached before timing the call
            result = predict_article(title_text, body_text, model_name=model_choice, threshold=threshold)

        label = result["label"]
        color = "#2e7d32" if label == "REAL" else "#c62828"
        st.markdown(
            f"### Prediction: <span style='color:{color}'>{label}</span> "
            f"&nbsp; (confidence: {result['confidence']*100:.1f}%)",
            unsafe_allow_html=True,
        )

        prob_df = pd.DataFrame({
            "Class": ["Fake", "Real"],
            "Probability": [result["prob_fake"], result["prob_real"]],
        }).set_index("Class")
        st.bar_chart(prob_df)

        if result["truncated"]:
            st.caption(
                f"Note: the article has {result['n_tokens_total']} words; only the first "
                f"{result['n_tokens_used']} were used by the model (maximum input length)."
            )

        if model_choice == "bilstm_attention":
            st.subheader("Which words influenced the prediction most?")
            st.caption(
                "Highlight intensity = the attention weight the model placed on each word. "
                "This shows what the model focused on, not whether a claim is factually true."
            )
            st.markdown(attention_html(result["tokens"], result.get("attention")), unsafe_allow_html=True)

with st.expander("About this system and its limitations"):
    st.markdown(
        """
- **Training data**: a cleaned, English-language dataset of about 40,000 news articles
  (title + body) labelled fake or real, derived from the ISOT Fake News Dataset. Most
  articles are US political and world news from around 2016-2017.
- **What it actually measures**: linguistic patterns that were statistically associated
  with the fake/real label in this dataset (word choice, punctuation, structure, article
  length), not fact-checking against real-world knowledge.
- **It will not work well on**: articles far outside the training domain (other
  languages, other countries' news, satire, scientific papers, social-media posts),
  or on very short snippets.
- **No live fact-checking.** The system does not search the web, does not check
  sources, and does not verify named facts, dates or quotes.
- **Use responsibly.** Treat the output as one weak signal among many, not a verdict.
        """
    )
