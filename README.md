# Financial Fraud Detection System

An end-to-end Machine Learning project that detects potentially fraudulent financial transactions using classification algorithms and presents predictions through an interactive Streamlit dashboard.

## Project Overview

Financial fraud is a major challenge for banking and financial institutions. Detecting fraudulent transactions is particularly difficult because fraudulent cases represent a very small proportion of total transactions.

This project explores transaction patterns, engineers relevant features, trains multiple classification models, and evaluates their ability to identify fraudulent transactions.

The final system uses **XGBoost** as its selected classification model.

## Dashboard Preview

The project includes an interactive Streamlit dashboard with four main sections:

- **Overview:** Transaction statistics and fraud distribution.
- **Transaction Checker:** Predict the fraud probability of an individual transaction.
- **Fraud Analytics:** Explore patterns and trends in fraudulent transactions.
- **Model Information:** Compare model performance and display evaluation results.

## Machine Learning Approach

Three classification algorithms were trained and evaluated:

| Model | PR-AUC |
|---|---:|
| Logistic Regression | 0.121 |
| Random Forest | 0.831 |
| XGBoost | 0.881 |

**Selected Model: XGBoost**

XGBoost achieved the highest Precision-Recall Area Under the Curve (PR-AUC), making it the strongest performer among the three evaluated models.

### Why PR-AUC?

The dataset is highly imbalanced, with fraudulent transactions representing less than 1% of the training data.

Accuracy would therefore be misleading. PR-AUC provides a more meaningful evaluation of how well the model identifies fraudulent transactions while accounting for precision and recall.

### Handling Class Imbalance

Class weights were used to address the imbalance between fraudulent and legitimate transactions.

- Logistic Regression and Random Forest use balanced class weights.
- XGBoost uses a positive-class weighting strategy (`scale_pos_weight`).

This approach avoids introducing synthetic fraudulent transactions into the training dataset.

## Feature Engineering

The project includes several engineered features:

- Transaction hour
- Day of the week
- Customer age
- Distance between customer and merchant locations (Haversine distance)

Numerical features are standardized, while categorical features are encoded using One-Hot Encoding.

## Project Structure

```text
financial-board-fraud-detection/
│
├── data/
│   ├── fraudTrain.csv
│   └── fraudTest.csv
│
├── images/
│   ├── amount_vs_fraud.png
│   ├── fraud_by_age.png
│   ├── fraud_by_category.png
│   ├── fraud_by_hour.png
│   └── pr_curves.png
│
├── notebooks/
│   ├── 01_eda.ipynb
│   └── 02_modeling.ipynb
│
├── src/
│   ├── predict.py
│   └── train.py
│
├── app.py
├── requirements.txt
├── README.md
└── .gitignore
```

## Installation and Usage

### 1. Clone the repository

```bash
git clone https://github.com/sabiqa118/financial-board-fraud-detection
cd financial-board-fraud-detection
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the dashboard

```bash
streamlit run app.py
```

The dashboard will open in your browser.

## Technologies Used

- Python
- Pandas
- NumPy
- Matplotlib
- Scikit-learn
- XGBoost
- Streamlit
- Jupyter Notebook
- Git and GitHub

## Future Improvements

- Deploy the dashboard using Streamlit Community Cloud.
- Improve model evaluation through cross-validation.
- Optimize the classification threshold using a separate validation dataset.
- Explore additional fraud detection algorithms.
- Monitor model performance over time.

## Disclaimer

This project is developed for educational and portfolio purposes. Predictions are model estimates and should not be treated as definitive financial fraud determinations.
