<div align="center">

# Credit Card Fraud Detection + Analytics Dashboard

**An end-to-end machine learning project: exploring transaction data, training and comparing models on a heavily imbalanced dataset, and shipping the best model as a live web app.**

<a href="https://financial-fraud-detection-sabiqxa.streamlit.app/"><img src="https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Live demo" /></a>
<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
<img src="https://img.shields.io/badge/XGBoost-337AB7?style=for-the-badge" alt="XGBoost" />
<img src="https://img.shields.io/badge/scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" alt="scikit-learn" />

<br/>

<img width="1917" height="907" alt="dashboard" src="https://github.com/user-attachments/assets/36537b32-6a82-4d07-86d1-59d30da934ed" />

</div>

---

## Why this project

Fraud is rare, so it is easy to build a model that looks great and catches nothing. In this dataset only **0.58%** of transactions are fraudulent: a model that always answers "not fraud" would be more than 99% accurate and completely useless.

This project is about doing it properly:

- judging models with **precision, recall and PR-AUC** instead of accuracy,
- splitting data **by time**, so the model is tested on transactions that happen *after* the ones it was trained on,
- choosing the decision threshold on a **validation period**, and touching the test set only once,
- turning the result into something people can actually use: a deployed dashboard.

## Results

Final model: **XGBoost**, trained on data from 2019 to mid-2020 and evaluated once on later transactions (June to December 2020).

| Metric | Test result |
|---|---|
| **PR-AUC** | **0.883** |
| Precision | 0.828 |
| Recall | 0.808 |
| F1-score | 0.818 |
| Decision threshold | 0.9643 (chosen on a validation period) |

For reference, a random guess scores about 0.004 PR-AUC on the test set, which is the fraud rate.

**Model comparison** (PR-AUC on the test set, from the modeling notebook):

| Model | PR-AUC |
|---|---|
| Logistic Regression | 0.121 |
| Random Forest | 0.831 |
| XGBoost | **0.881** |

<p align="center">
  <img src="images/pr_curves.png" alt="Precision-recall curves" width="70%" />
</p>

Logistic regression struggles because the signals are non-linear. For example, the hour of day matters in a loop (late night is risky, morning is not), which a straight line cannot capture. Tree-based models handle this naturally, and gradient boosting did best.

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

## Approach

1. **Data:** the Credit Card Transactions Fraud Detection Dataset on Kaggle (simulated transactions, 2019 to 2020). Training data runs from 2019-01-01 to 2020-06-21, test data from 2020-06-21 to 2020-12-31.
2. **Features:** transaction amount, hour, day of week, customer age, city population, the distance in km between customer and merchant (haversine formula, my own engineered feature), merchant category and gender.
3. **Leakage control:** identifiers such as card number, transaction number, names, street, merchant, zip code and exact timestamps were left out, so the model cannot memorise individual customers.
4. **Preprocessing:** a scikit-learn `Pipeline` (scaling for numbers, one-hot encoding for categories) stored together with the model, so training and prediction use identical steps.
5. **Imbalance:** class weights (`class_weight` for the scikit-learn models, `scale_pos_weight` for XGBoost) instead of SMOTE. It is simpler, needs no synthetic data and is easy to deploy.
6. **Threshold selection:** training data is sorted by time and the last 20% is used as a validation period. The threshold with the best F1 on that period is chosen, then the model is refit on all training data and evaluated once on the test set.
7. **Evaluation:** PR-AUC, precision, recall and F1.

## The dashboard

**[Open the live app](https://financial-fraud-detection-sabiqxa.streamlit.app/)**

| Page | What it does |
|---|---|
| **Overview** | Transaction counts, fraud rate and distribution (based on a 10% random sample of the test set) |
| **Transaction Checker** | Enter a transaction and get a fraud risk score and a flag from the trained model |
| **Fraud Analytics** | The exploratory analysis charts and the precision-recall curves |
| **Model Information** | Final test metrics, decision threshold and the model comparison |

> **About the score:** the model was trained with class weights, which push its scores upward. The output is therefore a *risk score*, not a calibrated probability, and a transaction is flagged only when the score reaches the chosen threshold (about 0.96).

## Project structure

```
financial-board-fraud-detection/
├── app.py                  # Streamlit dashboard
├── src/
│   ├── train.py            # training, validation split, threshold, evaluation
│   ├── predict.py          # loads the model and scores a transaction
│   └── make_sample.py      # creates the small sample used by the dashboard
├── notebooks/
│   ├── 01_eda.ipynb        # exploratory data analysis
│   └── 02_modeling.ipynb   # model comparison
├── models/                 # saved model, threshold and metrics
├── sample/                 # 10% sample of the test set (for the dashboard)
├── images/                 # charts used in this README and the dashboard
├── .streamlit/config.toml  # dashboard theme
└── requirements.txt
```

## Run it locally

```bash
git clone https://github.com/sabiqa118/financial-board-fraud-detection.git
cd financial-board-fraud-detection

python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

streamlit run app.py
```

To retrain the model, download `fraudTrain.csv` and `fraudTest.csv` from Kaggle into a `data/` folder, then run:

```bash
python src/train.py
python src/make_sample.py
```

To open the notebooks you also need `pip install jupyter matplotlib seaborn`.

## Limitations

- **The data is simulated.** Patterns such as "fraud at night" reflect how the data generator works, and real fraud is harder and changes over time. The method carries over, but I would not expect the same scores on real transactions.
- **Scores are not calibrated probabilities** because of the class weights (see the note above).
- **No customer history features.** Real systems use things like "spending in the last 24 hours compared to this customer's average", which this model does not have.
- **Single split, no hyperparameter search.** The settings were chosen by hand.
- **The threshold reflects an F1 trade-off.** A bank would choose it from the real cost of a missed fraud versus a blocked customer.
- **The dashboard uses a 10% sample** of the test set to keep the repository small.

## What I would do next

- Add per-customer history features and compare their effect.
- Tune hyperparameters with time-based cross-validation.
- Calibrate the scores and choose the threshold from a cost model.
- Serve the model through an API (for example FastAPI) and add monitoring for data drift.

## Author

**Sabiqa Zehra** | B.Sc. Artificial Intelligence student at Deggendorf Institute of Technology

[LinkedIn](https://www.linkedin.com/in/syeda-sabiqazehra-187897306) · [GitHub profile](https://github.com/sabiqa118)
