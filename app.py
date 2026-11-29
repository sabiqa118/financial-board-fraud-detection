
from pathlib import Path
import json
import sys

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go



BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "sample" / "sample_transactions.csv"
IMAGE_DIR = BASE_DIR / "images"
METRICS_PATH = BASE_DIR / "models" / "metrics.json"

sys.path.append(str(BASE_DIR / "src"))


st.set_page_config(
    page_title="Fraud Intelligence | Analytics",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

try:
    from predict import predict_transaction, threshold
except FileNotFoundError:
    st.error("Model file not found. Run: python src/train.py")
    st.stop()

metrics = (
    json.loads(METRICS_PATH.read_text())
    if METRICS_PATH.exists() else None
)



st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --background: #0B1120;
    --sidebar: #101A2D;
    --card: #151F32;
    --border: #25334B;
    --accent: #35D6C1;
    --text: #F1F5F9;
    --muted: #8297B1;
}

.stApp {
    background-color: var(--background);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

header[data-testid="stHeader"] {
    background: transparent;
}

.block-container {
    padding-top: 2.5rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

[data-testid="stSidebar"] {
    background-color: var(--sidebar);
    border-right: 1px solid var(--border);
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 2rem;
}

h1 {
    font-size: 34px !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
    color: var(--text) !important;
}

h2, h3 {
    color: var(--text) !important;
    font-weight: 700 !important;
}

p, label {
    color: #B5C2D3;
}

.metric-card {
    background: linear-gradient(145deg, #18263D, #131D30);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 21px;
    min-height: 125px;
}

.metric-label {
    color: var(--muted);
    font-size: 13px;
    font-weight: 600;
    margin-bottom: 12px;
}

.metric-value {
    color: var(--text);
    font-size: 29px;
    font-weight: 800;
}

.metric-accent {
    color: var(--accent);
}

.section-label {
    color: var(--accent);
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 3px;
    margin-bottom: 10px;
}

.info-card {
    background: #151F32;
    border: 1px solid #25334B;
    border-radius: 14px;
    padding: 22px;
    margin-bottom: 15px;
}

div.stButton > button {
    background: linear-gradient(90deg, #20BFAE, #35D6C1);
    color: #07131F;
    border: none;
    border-radius: 9px;
    font-weight: 800;
    padding: 10px 24px;
    transition: 0.2s;
}

div.stButton > button:hover {
    background: #65E8D6;
    color: #07131F;
    border: none;
}

div[data-testid="stMetric"] {
    background: #151F32;
    border: 1px solid #25334B;
    padding: 18px;
    border-radius: 12px;
}

div[data-testid="stMetricLabel"] {
    color: #8297B1;
}

div[data-testid="stMetricValue"] {
    color: #F1F5F9;
}

.stSelectbox, .stNumberInput {
    border-radius: 8px;
}

div[data-baseweb="select"] > div {
    background-color: #18263D;
    border-color: #35445D;
}

.stSlider > div {
    color: var(--accent);
}

hr {
    border-color: #25334B;
}

[data-testid="stDataFrame"] {
    border: 1px solid #25334B;
    border-radius: 10px;
}

.footer {
    text-align: center;
    padding: 25px;
    background: #151F32;
    border: 1px solid #25334B;
    border-radius: 12px;
    color: #8297B1;
    font-size: 11px;
    letter-spacing: 2px;
    margin-top: 45px;
}

</style>
""", unsafe_allow_html=True)



@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH)


try:
    df = load_data()
except Exception as error:
    st.error(f"Could not load dataset: {error}")
    st.stop()


if "is_fraud" not in df.columns:
    st.error("Dataset is missing the is_fraud column.")
    st.stop()



def page_header(label, title, description):
    st.markdown(
        f'<div class="section-label">{label}</div>',
        unsafe_allow_html=True
    )
    st.title(title)
    st.write(description)
    st.markdown("---")


def metric_card(label, value, accent=False):
    accent_class = "metric-accent" if accent else ""

    st.html(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value {accent_class}">{value}</div>
    </div>
    """)


def chart_layout(fig):
    fig.update_layout(
        paper_bgcolor="#151F32",
        plot_bgcolor="#151F32",
        font=dict(
            color="#DCE6F2",
            family="DM Sans"
        ),
        margin=dict(l=25, r=25, t=55, b=25),
        legend=dict(
            bgcolor="rgba(0,0,0,0)"
        )
    )
    return fig


with st.sidebar:

    st.html("""
    <div style="padding: 10px 0 25px 0;">
        <div style="
            color:#35D6C1;
            font-size:12px;
            font-weight:800;
            letter-spacing:3px;">
            ◈ FRAUD INTELLIGENCE
        </div>

        <div style="
            color:#F1F5F9;
            font-size:25px;
            font-weight:800;
            margin-top:10px;">
            Analytics Hub
        </div>

        <div style="
            color:#8297B1;
            font-size:12px;
            margin-top:7px;">
            Machine Learning Monitoring
        </div>
    </div>
    """)

    st.markdown("---")

    st.caption("NAVIGATION")

    page = st.radio(
        "Select a page",
        [
            "Overview",
            "Transaction Checker",
            "Fraud Analytics",
            "Model Information"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.html("""
    <div style="padding-top:15px;">
        <div style="
            color:#8297B1;
            font-size:11px;
            letter-spacing:2px;">
            SYSTEM STATUS
        </div>

        <div style="
            color:#35D6C1;
            font-size:14px;
            font-weight:700;
            margin-top:10px;">
            ● MODEL INTERFACE ACTIVE
        </div>

        <div style="
            color:#8297B1;
            font-size:11px;
            margin-top:5px;">
            XGBoost Classification
        </div>
    </div>
    """)



if page == "Overview":

    total_transactions = len(df)
    fraud_cases = int(df["is_fraud"].sum())
    legitimate_cases = total_transactions - fraud_cases

    fraud_rate = (
        fraud_cases / total_transactions * 100
        if total_transactions else 0
    )

    page_header(
        "DASHBOARD / OVERVIEW",
        "Fraud Detection Dashboard",
        "Monitor transaction activity and explore fraud detection insights."
    )

    st.caption("Based on a 10% random sample of the test set, kept small for deployment.")
    st.markdown("### Performance Overview")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric_card(
            "TOTAL TRANSACTIONS",
            f"{total_transactions:,}"
        )

    with c2:
        metric_card(
            "FRAUD CASES",
            f"{fraud_cases:,}",
            True
        )

    with c3:
        metric_card(
            "LEGITIMATE CASES",
            f"{legitimate_cases:,}"
        )

    with c4:
        metric_card(
            "FRAUD RATE",
            f"{fraud_rate:.2f}%",
            True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    left, right = st.columns([1.2, 1])

    with left:

        st.markdown("### Transaction Distribution")

        distribution = pd.DataFrame({
            "Transaction Type": [
                "Legitimate",
                "Fraudulent"
            ],
            "Count": [
                legitimate_cases,
                fraud_cases
            ]
        })

        fig = px.pie(
            distribution,
            names="Transaction Type",
            values="Count",
            hole=0.68,
            color="Transaction Type",
            color_discrete_map={
                "Legitimate": "#35D6C1",
                "Fraudulent": "#F06B78"
            }
        )

        fig.update_traces(
            textposition="inside",
            textinfo="percent"
        )

        st.plotly_chart(
            chart_layout(fig),
            use_container_width=True
        )

    with right:

        st.markdown("### Dataset Insights")

        st.markdown(f"""
        <div class="info-card">
            <div class="metric-label">FRAUD DETECTION DATASET</div>
            <div class="metric-value">{total_transactions:,}</div>
            <p>Transactions available for analysis.</p>
        </div>

        <div class="info-card">
            <div class="metric-label">FRAUDULENT TRANSACTIONS</div>
            <div class="metric-value metric-accent">
                {fraud_cases:,}
            </div>
            <p>Recorded fraudulent cases in the dataset.</p>
        </div>

        <div class="info-card">
            <div class="metric-label">LEGITIMATE TRANSACTIONS</div>
            <div class="metric-value">
                {legitimate_cases:,}
            </div>
            <p>Transactions labelled as legitimate.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    st.markdown("### Sample Transactions")

    display_columns = [
        col for col in [
            "amt",
            "category",
            "gender",
            "is_fraud"
        ]
        if col in df.columns
    ]

    st.dataframe(
        df[display_columns].head(10),
        use_container_width=True,
        hide_index=True
    )


elif page == "Transaction Checker":

    page_header(
        "ANALYSIS / PREDICTION",
        "Transaction Fraud Checker",
        "Evaluate an individual transaction using the trained XGBoost model."
    )

    st.markdown("### Transaction Details")

    st.info(
        "Enter the transaction information below to generate "
        "a machine learning fraud-risk estimate."
    )

    category_options = sorted(
        df["category"].dropna().unique().tolist()
    )

    with st.form("transaction_form"):

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("#### Transaction Information")

            amount = st.number_input(
                "Transaction Amount ($)",
                min_value=0.01,
                value=150.00,
                step=10.0
            )

            hour = st.slider(
                "Transaction Hour",
                0, 23, 12
            )

            day_of_week = st.selectbox(
                "Day of Week",
                options=list(range(7)),
                format_func=lambda x: [
                    "Monday", "Tuesday", "Wednesday",
                    "Thursday", "Friday", "Saturday",
                    "Sunday"
                ][x]
            )

            category = st.selectbox(
                "Transaction Category",
                category_options
            )

        with col2:

            st.markdown("#### Customer Information")

            age = st.number_input(
                "Customer Age",
                min_value=18,
                max_value=100,
                value=35
            )

            city_pop = st.number_input(
                "City Population",
                min_value=1,
                value=50000
            )

            distance_km = st.number_input(
                "Distance from Customer to Merchant (km)",
                min_value=0.0,
                value=10.5
            )

            gender = st.selectbox(
                "Gender",
                ["F", "M"]
            )

        submitted = st.form_submit_button(
            "Analyze Transaction →",
            use_container_width=True
        )

    if submitted:

        transaction = {
            "amt": amount,
            "hour": hour,
            "day_of_week": day_of_week,
            "age": age,
            "city_pop": city_pop,
            "distance_km": distance_km,
            "category": category,
            "gender": gender
        }

        try:

            result = predict_transaction(transaction)

            probability = float(
                result["fraud_probability"]
            )

            st.markdown("---")
            st.markdown("### Prediction Results")

            c1, c2 = st.columns(2)

            with c1:
                metric_card(
                    "FRAUD PROBABILITY",
                    f"{probability:.1%}",
                    True
                )

            with c2:
                metric_card(
                    "MODEL PREDICTION",
                    result["result"]
                )

            st.caption(
                f"A transaction is flagged when its risk score reaches "
                f"{result['threshold']:.1%}. The score is not a calibrated "
                f"probability, because the model was trained with class "
                f"weights that push scores upward."
            )

            st.markdown("#### Risk Score")

            st.progress(
                max(0.0, min(1.0, probability))
            )

            if result["prediction"] == 1:

                st.error(
                    "High-risk transaction flagged by the model."
                )

            else:

                st.success(
                    "Transaction not flagged by the model."
                )

            st.caption(
                "This is a machine learning estimate, "
                "not a confirmed fraud determination."
            )

        except Exception as error:

            st.error(
                f"Prediction failed: {error}"
            )



elif page == "Fraud Analytics":

    page_header(
        "DATA EXPLORATION",
        "Fraud Analytics",
        "Explore patterns and visualizations from the exploratory data analysis."
    )

    image_files = {
        "Amount vs Fraud": "amount_vs_fraud.png",
        "Fraud by Age": "fraud_by_age.png",
        "Fraud by Category": "fraud_by_category.png",
        "Fraud by Hour": "fraud_by_hour.png",
        "Precision-Recall Curves": "pr_curves.png"
    }

    available_images = [
        (title, IMAGE_DIR / filename)
        for title, filename in image_files.items()
        if (IMAGE_DIR / filename).exists()
    ]

    if available_images:

        for i in range(0, len(available_images), 2):

            col1, col2 = st.columns(2)

            with col1:

                title, path = available_images[i]

                st.markdown(f"### {title}")

                st.image(
                    str(path),
                    use_container_width=True
                )

            if i + 1 < len(available_images):

                with col2:

                    title, path = available_images[i + 1]

                    st.markdown(f"### {title}")

                    st.image(
                        str(path),
                        use_container_width=True
                    )

    else:

        st.warning(
            "No analytics images were found in the images folder."
        )


elif page == "Model Information":

    page_header(
        "SYSTEM / MODEL DETAILS",
        "Model Information",
        "Technical overview of the machine learning system and its evaluation."
    )

    st.markdown("### Model Specifications")

    c1, c2, c3 = st.columns(3)

    with c1:
        metric_card("ALGORITHM", "XGBoost")

    with c2:
        metric_card(
            "PR-AUC (TEST SET)",
            f"{metrics['pr_auc']:.3f}" if metrics else "n/a",
            True
        )

    with c3:
        metric_card("DECISION THRESHOLD", f"{threshold:.4f}",
        True
    )

    if metrics:
        c4, c5, c6 = st.columns(3)

        with c4:
            metric_card("PRECISION", f"{metrics['precision']:.2f}")

        with c5:
            metric_card("RECALL", f"{metrics['recall']:.2f}")

        with c6:
            metric_card("F1-SCORE", f"{metrics['f1']:.2f}")

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("### Notebook Model Comparison")

    comparison = pd.DataFrame({
        "Model": [
            "Logistic Regression",
            "Random Forest",
            "XGBoost"
        ],
        "PR-AUC": [
            0.121,
            0.831,
            0.881
        ]
    })

    fig = px.bar(
        comparison,
        x="Model",
        y="PR-AUC",
        text="PR-AUC",
        color="Model",
        color_discrete_sequence=[
            "#8297B1",
            "#438CBF",
            "#35D6C1"
        ]
    )

    fig.update_traces(
        texttemplate="%{text:.3f}",
        textposition="outside"
    )

    fig.update_yaxes(
        range=[0, 1],
        title="PR-AUC"
    )

    st.plotly_chart(
        chart_layout(fig),
        use_container_width=True
    )

    st.info(
        "The chart shows the experiments from the modeling notebook. "
        "The cards above show the final saved model, evaluated once "
        "on the untouched test set by train.py."
    )

    st.markdown("### About This System")

    st.html("""
    <div class="info-card">
        <h3 style="color:#35D6C1;">Fraud Intelligence Analytics</h3>

        <p>
        This application provides an interactive interface for
        exploring financial transaction data and estimating
        potential fraudulent activity.
        </p>

        <p>
        The system uses an XGBoost classification model to
        generate transaction-level predictions.
        </p>

        <p>
        The dashboard combines dataset exploration, model
        predictions and historical evaluation results
        in one interface.
        </p>
    </div>
    """)

st.html("""
<div class="footer">
    FRAUD INTELLIGENCE ANALYTICS
    <br><br>
    POWERED BY PYTHON & XGBOOST
    <br><br>
    MACHINE LEARNING PROJECT
</div>
""")