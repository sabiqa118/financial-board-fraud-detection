<div align="center">

# Fraud-Guard: Personal Finance Dashboard with Fraud Detection

**A personal finance dashboard that learns each customer's normal spending and asks "Is this you?" when a purchase looks wrong. End to end: data analysis, a model compared honestly against a baseline, an API, a database and a deployed web app.**

<a href="https://financial-board-fraud-detection.vercel.app/"><img src="https://img.shields.io/badge/Live%20Demo-Fraud--Guard-2DD4BF?style=for-the-badge&logo=vercel&logoColor=white" alt="Live demo" /></a>
<a href="https://financial-fraud-detection-sabiqxa.streamlit.app/"><img src="https://img.shields.io/badge/Model%20v1%20Analysis-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit dashboard" /></a>
<br/>
<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
<img src="https://img.shields.io/badge/XGBoost-337AB7?style=for-the-badge" alt="XGBoost" />
<img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
<img src="https://img.shields.io/badge/Next.js-000000?style=for-the-badge&logo=nextdotjs&logoColor=white" alt="Next.js" />
<img src="https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />

<br/>

<img width="1897" height="906" alt="Screenshot 2026-12-03 200026" src="https://github.com/user-attachments/assets/a3e787ec-54d6-4dca-a430-ad0769e0c598" />
" alt="Fraud-Guard customer dashboard with an Is this you? alert" width="100%" />

</div>

> **Live demo:** open an account, click **Next 10** to replay that customer's real transactions as if they were happening now, and answer the "Is this you?" alerts. The free API server sleeps when idle, so the first load can take up to a minute.

---

## Why this project

Fraud is rare, so it is easy to build a model that looks great and catches nothing. In this dataset only **0.58%** of transactions are fraudulent: a model that always answers "not fraud" would be more than 99% accurate and completely useless.

A good fraud system also has to be bearable for the customer. Every false alarm is an annoyed person; every missed fraud costs money. So this project is about doing it properly:

- judging models with **precision, recall and PR-AUC** instead of accuracy,
- splitting data **by time**, so the model is always tested on transactions that happen *after* the ones it learned from,
- comparing every change against a **baseline**, so the gain is measured, not assumed,
- choosing decision thresholds on a **validation period** and touching the test set only once,
- turning the model into a product: alerts that explain themselves, and customer feedback that is stored.

## Results

**Model v2 adds customer history.** v1 only sees the transaction itself (amount, time, category, …). v2 also sees how this transaction compares with the same card's *earlier* activity. Both were trained and evaluated in exactly the same way, so the difference comes from the history features alone.

| Test set (Jun to Dec 2020, 555,719 transactions) | v1: transaction only | **v2: + customer history** |
|---|---|---|
| **PR-AUC** | 0.882 | **0.977** |
| Block tier: precision | 0.86 | **0.96** |
| Block tier: recall | 0.79 | **0.92** |
| Review tier: precision | 0.29 | **0.92** |
| Review tier: recall | 0.95 | **0.94** |
| Share of transactions flagged for review | 1.25% | **0.39%** |

In plain numbers, out of about 2,145 fraud cases in the test set, v2 misses roughly **60% fewer** (about 447 → 181) and raises roughly **70% fewer false alarms** at the block tier (about 275 → 76). At the review tier, v1 would ask a customer "Is this you?" about once every 80 purchases and usually be wrong; v2 asks about once every 250 and is usually right.

For reference, a random guess scores about 0.004 PR-AUC, which is the fraud rate.

> **Caveat:** the data is simulated, and in this generator fraud tends to come in fast bursts (several large purchases within minutes, often at night). That favours the spending-speed features, so I would not expect 0.977 on real bank data. The method carries over; the number does not.

**Is 0.977 a leak?** Near-perfect scores are a reason to look for leakage before celebrating. Two checks:

1. The v1 model retrained by the new script matches the original deployed model (PR-AUC 0.882 vs 0.883), so the pipeline itself did not change.
2. Every history feature only uses **earlier** transactions of the same card. A unit test adds future transactions and checks that the features of earlier rows do not change.

**Two thresholds, both chosen on validation data:**

- **block** (0.954): the best F1 on the validation period. The card is stopped and the customer is asked.
- **review** (0.888): the highest threshold that still caught 95% of fraud on validation. On the test set it caught 94%, slightly below target, which is expected when the threshold was not tuned on the test set.

<details>
<summary><b>Original model comparison (v1 notebook)</b></summary>

| Model | PR-AUC |
|---|---|
| Logistic Regression | 0.121 |
| Random Forest | 0.831 |
| XGBoost | **0.881** |

<p align="center">
  <img src="images/pr_curves.png" alt="Precision-recall curves" width="70%" />
</p>

Logistic regression struggles because the signals are non-linear. For example, the hour of day matters in a loop (late night is risky, morning is not), which a straight line cannot capture. Tree-based models handle this naturally, and gradient boosting did best.

</details>

## What the data shows

<table>
  <tr>
    <td width="50%"><img src="images/fraud_by_category.png" alt="Fraud rate by category" /></td>
    <td width="50%"><img src="images/fraud_by_hour.png" alt="Fraud rate by hour" /></td>
  </tr>
  <tr>
    <td align="center"><sub>Online shopping and miscellaneous online purchases have the highest fraud rates.</sub></td>
    <td align="center"><sub>Fraud is concentrated between 22:00 and 03:59.</sub></td>
  </tr>
</table>

- **Rare event:** 7,506 fraudulent transactions out of 1,296,675 in the training data (0.58%).
- **Category:** `shopping_net` (about 1.75%), `misc_net` and `grocery_pos` (about 1.4%) are the riskiest. `health_fitness`, `home` and `food_dining` are around 0.15%.
- **Amount:** fraudulent transactions are much larger than normal ones.
- **Time:** about 2.9% of transactions at 22:00 and 23:00 are fraud, about 1.5% from midnight to 03:59, and only about 0.1% during the rest of the day.
- **Age:** differences are small, so age is a weak signal.

## How it works

```mermaid
flowchart LR
    B[Browser] --> W["Next.js app<br/>(Vercel)"]
    W -- "server-side requests" --> A["FastAPI + XGBoost<br/>(Render)"]
    A --> D[("PostgreSQL<br/>(Neon)")]
    F["src/features.py"] -. "same code" .-> T["src/train_v2.py"]
    F -. "same code" .-> A
    T -- "models/v2/" --> A
```

1. **A transaction arrives** (in the demo: the customer's next real transaction from the dataset, "replayed" as if it happened now).
2. **The API loads that customer's history** from Postgres and builds the features with **the same `features.py` used in training**, so training and serving cannot drift apart.
3. **XGBoost scores it** and the score is mapped to a tier: `low`, `review` or `high`.
4. **The API explains the score** using XGBoost's built-in per-feature contributions (SHAP values), turned into plain sentences such as *"… is 9.8x your usual spend"* or *"Only 6 minutes after your previous purchase"*.
5. **The result is stored** with the score, tier, reasons and model version. Flagged transactions appear as "Is this you?" cards; the customer's answer is saved as feedback.

The browser only talks to Next.js. Next.js calls the API from the server, so the API address and the database are never exposed to the browser.

## Approach

1. **Data:** the [Credit Card Transactions Fraud Detection Dataset](https://www.kaggle.com/datasets/kartik2112/fraud-detection) on Kaggle (simulated transactions, 2019 to 2020). Training data runs from 2019-01-01 to 2020-06-21, test data from 2020-06-21 to 2020-12-31.
2. **Transaction features (v1):** amount, hour, day of week, customer age, city population, distance in km between customer and merchant (haversine formula), merchant category and gender.
3. **Customer-history features (v2):** for each transaction, computed only from the same card's **earlier** transactions:
   - amount ÷ the customer's average past amount,
   - amount ÷ the customer's average past amount in this category,
   - first purchase in this category (yes/no),
   - seconds since the previous purchase,
   - number of purchases in the previous hour and previous 24 hours,
   - amount spent in the previous 24 hours.
4. **Leakage control:** identifiers such as card number, names, street, merchant and zip code are never model inputs. The card number is only used to group a customer's history.
5. **Preprocessing:** a scikit-learn `Pipeline` (scaling, one-hot encoding) stored with the model, so training and prediction use identical steps.
6. **Imbalance:** class weights (`scale_pos_weight`) instead of SMOTE. Simpler, no synthetic data, easy to deploy.
7. **Validation:** training data is sorted by time and the last 20% is the validation period. Thresholds are chosen there, then the model is refit on all training data and evaluated **once** on the test set.

## The app

**[Open Fraud-Guard](https://financial-board-fraud-detection.vercel.app/)**

| Page | What it does |
|---|---|
| **Accounts** | Eight demo customers, each a real card from the dataset with its full history |
| **Customer dashboard** | Spending by category (last 30 days) and by month, latest transactions with risk score, tier and status, "Is this you?" cards with reasons and **Yes / No** buttons, and **Next transaction / Next 10** buttons that replay the customer's next real transactions |
| **Model evaluation** | v1 vs v2 table, precision-recall curve, what the model relies on, and why accuracy is the wrong metric |

The transaction table also shows the dataset's **ground-truth label**, so you can see where the model is right and where it misses.

The original Streamlit dashboard for model v1 is still live as an analysis tool: **[open it here](https://financial-fraud-detection-sabiqxa.streamlit.app/)**.

## Project structure

```
financial-board-fraud-detection/
├── src/
│   ├── features.py         # shared feature code (training + API), past-only history features
│   ├── train_v2.py         # trains v1 and v2, picks thresholds on validation, saves models/v2/
│   ├── train.py            # original v1 training script (Streamlit model)
│   ├── predict.py          # v1 prediction (Streamlit)
│   └── make_sample.py      # 10% sample for the Streamlit dashboard
├── api/
│   ├── main.py             # FastAPI endpoints
│   ├── scoring.py          # loads model v2, scores a transaction, explains the score
│   └── db.py               # Postgres connection pool
├── db/schema.sql           # tables: customers, transactions, replay_queue, feedback
├── scripts/
│   ├── seed_db.py          # loads demo customers from the Kaggle data
│   └── replay.py           # replays queued transactions from the command line
├── web/                    # Next.js frontend
├── tests/test_features.py  # known values, no-future-leakage, API-vs-training consistency
├── models/                 # v1 model (Streamlit) and models/v2/ (API)
├── notebooks/              # 01_eda.ipynb, 02_modeling.ipynb
├── images/                 # charts and screenshots
└── app.py                  # Streamlit dashboard (model v1)
```

## Run it locally

You need Python 3 (developed on 3.14), Node.js 20.9+ and a PostgreSQL database (a free [Neon](https://neon.tech) project works). Download `fraudTrain.csv` and `fraudTest.csv` from Kaggle into `data/`.

```bash
git clone https://github.com/sabiqa118/financial-board-fraud-detection.git
cd financial-board-fraud-detection

python -m venv .venv
.venv\Scripts\activate              # macOS/Linux: source .venv/bin/activate
pip install -r api/requirements.txt

python -m pytest                    # feature tests, including the leakage test
python src/train_v2.py              # trains v1 + v2, writes models/v2/
```

Create `.env` in the project root:

```
DATABASE_URL=postgresql://user:password@host/dbname?sslmode=require
```

Load the demo customers and start the API:

```bash
python scripts/seed_db.py --reset   # deletes and recreates all tables
uvicorn api.main:app --reload       # http://localhost:8000/docs
```

Create `web/.env.local`:

```
API_URL=http://localhost:8000
```

Then, in a second terminal, start the frontend:

```bash
cd web
npm install
npm run dev                         # http://localhost:3000
```

The Streamlit dashboard still runs with `pip install -r requirements.txt` and `streamlit run app.py`.

## Limitations

- **The data is simulated.** Patterns such as "fraud at night" and fraud bursts reflect how the generator works. Real fraud is harder and changes over time.
- **No login.** Anyone with the link sees all demo accounts, and the demo endpoints (replay, feedback) are public. Running `seed_db.py --reset` restores the demo.
- **Scores are not calibrated probabilities** because of the class weights. They are risk scores compared with thresholds.
- **Thresholds come from an F1 trade-off and a recall target.** A bank would set them from the real cost of a missed fraud versus a blocked customer.
- **Single time split, no hyperparameter search.** The settings were chosen by hand.
- **Feedback is stored but not used yet.** The "Is this you?" answers could measure live precision and become new training labels.
- **Free hosting.** The API sleeps when idle, so the first request after a break is slow.

## What I would do next

- Run the tests automatically on every push (GitHub Actions).
- Show live precision from customer feedback on the evaluation page.
- Add a rule layer: after an unanswered high-risk alert, hold the card's next purchases for review.
- Tune hyperparameters with time-based cross-validation, calibrate the scores and choose thresholds from a cost model.
- Monitor score distributions over time to detect drift.

## Author

**Sabiqa Zehra** | B.Sc. Artificial Intelligence student at Deggendorf Institute of Technology

[LinkedIn](https://www.linkedin.com/in/syeda-sabiqazehra-187897306) · [GitHub profile](https://github.com/sabiqa118)
