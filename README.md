# Fake News Detection System

Academic deep learning project: classifies English news articles as FAKE or
REAL based on writing style, using a BiLSTM + Attention model trained from
scratch on the ISOT Fake News Dataset, with a Streamlit web interface.

**This is a style classifier, not a fact-checker.** See `report/` for the
full write-up, including honest limitations.

## Project layout

```
Fake_News_Detection/
  app.py                  Streamlit web interface
  test_system.py          31 automatic functional checks
  requirements.txt
  data/                   train/validation/test parquet files (ISOT dataset)
  src/
    preprocessing.py      text cleaning, tokenisation, vocabulary
    dataset.py            PyTorch Dataset
    model.py              BiLSTMAttention and TextCNN architectures
    train.py              training loop (from scratch, no pretrained model)
    evaluate.py            test-set metrics, confusion matrix, ROC curve
    baseline_tfidf.py     classical TF-IDF + Logistic Regression baseline
    predict.py             shared inference helper (used by app.py)
    generate_figures.py   architecture/workflow diagrams, training curves
    screenshot_app.py     Playwright script used to test/screenshot the app
  models/                 vocab.pkl, *_best.pt checkpoints
  outputs/                metrics json, plots, screenshots
  report/
    build_report.py       generates the Word report from outputs/*.json
    Fake_News_Detection_Project_Report.docx
```

## Quick start

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# train both deep models (GPU strongly recommended)
python src/train.py --model bilstm_attention --epochs 6
python src/train.py --model cnn --epochs 6
python src/baseline_tfidf.py            # optional classical baseline

# evaluate on the held-out test set
python src/evaluate.py --model bilstm_attention
python src/evaluate.py --model cnn

python src/generate_figures.py          # report figures
python test_system.py                   # 31 functional checks

streamlit run app.py                    # open http://localhost:8501
```

## Measured results (test set, 8,117 articles)

| Model | Accuracy | F1-score |
|---|---|---|
| TF-IDF + Logistic Regression (classical) | 97.01% | 97.19% |
| TextCNN | 98.12% | 98.23% |
| BiLSTM + Attention | 98.37% | 98.46% |

See `report/Fake_News_Detection_Project_Report.docx` Chapter 7 for the full
breakdown, confusion matrices, training curves, and an honest discussion of
why ISOT accuracy is high (source-separated dataset bias).

## Regenerating the report

```bash
cd report
python3 build_report.py
```

Pulls live numbers from `outputs/*.json`, so re-run after re-training to
keep the report in sync.
