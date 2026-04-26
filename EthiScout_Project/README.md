# 🔍 EthiScout — Multi-Platform Developer Ethics Analyzer

## Setup & Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Optional API Keys (set as env vars)
| Variable         | Used For                     |
|------------------|------------------------------|
| `GITHUB_TOKEN`   | Higher rate limits (GitHub)  |
| `YOUTUBE_API_KEY`| YouTube channel stats        |

## Architecture
- `app.py`      — Streamlit UI dashboard
- `scraper.py`  — Public API fetchers (GitHub, Reddit, YouTube, Kaggle)
- `analyzer.py` — VADER sentiment + ethics scoring engine
- `requirements.txt`

## How Scoring Works
Each platform's public text (commits, comments, video titles) is passed through
VADER sentiment analysis. Ethics score (0–100) is derived from:
- Base: normalised VADER compound score
- Penalty: toxic language pattern matches (−8 per hit, max −40)
- Bonus: constructive engagement patterns (+3 per hit, max +20)

Overall score = average of all platform scores.
