"""Classical machine-learning baseline (TF-IDF + Logistic Regression), used only
as a reference point to show what the deep-learning models improve on. This
model is not deep learning and is not used by the Streamlit app.
"""
import json
import os

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, roc_auc_score,
)

from preprocessing import clean_text, combine_title_and_text

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    train_df = pd.read_parquet(os.path.join(DATA_DIR, "train.parquet"))
    test_df = pd.read_parquet(os.path.join(DATA_DIR, "test.parquet"))

    x_train = [clean_text(combine_title_and_text(t, b))
               for t, b in zip(train_df["title"], train_df["text"])]
    y_train = train_df["label"].astype(int).tolist()
    x_test = [clean_text(combine_title_and_text(t, b))
              for t, b in zip(test_df["title"], test_df["text"])]
    y_test = test_df["label"].astype(int).tolist()

    vectorizer = TfidfVectorizer(max_features=30000, ngram_range=(1, 2), min_df=3)
    x_train_vec = vectorizer.fit_transform(x_train)
    x_test_vec = vectorizer.transform(x_test)

    clf = LogisticRegression(max_iter=200, C=1.0)
    clf.fit(x_train_vec, y_train)

    preds = clf.predict(x_test_vec)
    probs = clf.predict_proba(x_test_vec)[:, 1]

    metrics = {
        "model": "tfidf_logreg",
        "test_articles": len(y_test),
        "accuracy": accuracy_score(y_test, preds),
        "precision": precision_score(y_test, preds),
        "recall": recall_score(y_test, preds),
        "f1": f1_score(y_test, preds),
        "roc_auc": roc_auc_score(y_test, probs),
    }
    print(json.dumps(metrics, indent=2))
    with open(os.path.join(OUTPUT_DIR, "tfidf_logreg_test_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)


if __name__ == "__main__":
    main()
