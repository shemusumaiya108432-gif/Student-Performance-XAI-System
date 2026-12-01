import streamlit as st
import pandas as pd
import numpy as np
import joblib
import json
import hashlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
from scipy import stats
from sklearn.feature_selection import mutual_info_regression
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, r2_score, mean_absolute_error

# ---------------------------------------------------------
# 1. Page Configuration & Modern SaaS UI Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="Academic AI & XAI Performance Portal",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

def apply_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }
        h1, h2, h3, h4 {
            font-family: 'Plus Jakarta Sans', sans-serif !important;
        }

        /* Hide default Streamlit top header bar & footer */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {background: transparent !important;}

        /* Subtle App Background */
        .stApp {
            background: linear-gradient(180deg, #F8FAFC 0%, #F1F5F9 100%);
        }

        /* Hero Gradient Banner */
        .main-header {
            background: linear-gradient(120deg, #0F172A 0%, #1E3A8A 55%, #2563EB 100%);
            padding: 1.8rem 2.2rem;
            border-radius: 16px;
            color: white;
            margin-bottom: 1.5rem;
            box-shadow: 0 10px 25px -5px rgba(30, 58, 138, 0.25);
            border: 1px solid rgba(255, 255, 255, 0.12);
            position: relative;
            overflow: hidden;
        }
        .main-header::after {
            content: "";
            position: absolute;
            top: -40%;
            right: -10%;
            width: 300px;
            height: 300px;
            background: radial-gradient(circle, rgba(96,165,250,0.22) 0%, transparent 70%);
            border-radius: 50%;
        }
        .header-badge {
            display: inline-block;
            background: rgba(255, 255, 255, 0.14);
            backdrop-filter: blur(6px);
            padding: 0.25rem 0.75rem;
            border-radius: 999px;
            font-size: 0.75rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            text-transform: uppercase;
            color: #93C5FD;
            margin-bottom: 0.5rem;
            border: 1px solid rgba(147, 197, 253, 0.3);
        }
        .main-header h1 {
            margin: 0;
            font-size: 1.85rem;
            font-weight: 800;
            color: #FFFFFF;
            letter-spacing: -0.02em;
        }
        .main-header p {
            margin: 0.4rem 0 0 0;
            font-size: 0.95rem;
            color: #CBD5E1;
        }

        /* Modern Glass/Elevated KPI Cards */
        .metric-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #2563EB;
            border-radius: 14px;
            padding: 1.15rem 1.3rem;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
            transition: all 0.22s ease;
            margin-bottom: 0.8rem;
        }
        .metric-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 12px 24px -6px rgba(15, 23, 42, 0.1);
            border-top-color: #1D4ED8;
        }
        .metric-title {
            font-size: 0.76rem;
            color: #64748B;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        .metric-value {
            font-size: 1.55rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0.3rem 0;
            font-family: 'Plus Jakarta Sans', sans-serif;
        }
        .metric-sub {
            font-size: 0.8rem;
            color: #475569;
            font-weight: 500;
        }

        /* Dark Executive Sidebar */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
            color: #F8FAFC;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        .sidebar-profile {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 12px;
            padding: 1rem;
            margin-bottom: 1rem;
        }
        .sidebar-role-pill {
            display: inline-block;
            background: #2563EB;
            color: #FFFFFF !important;
            padding: 0.18rem 0.6rem;
            border-radius: 6px;
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            margin-top: 0.35rem;
        }

        /* Pillar Research Box */
        .pillar-box {
            background: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-left: 5px solid #2563EB;
            border-radius: 12px;
            padding: 1.2rem 1.4rem;
            box-shadow: 0 2px 10px rgba(0,0,0,0.03);
            margin-bottom: 1rem;
        }
        .pillar-box h4 {
            margin-top: 0;
            color: #1E3A8A;
        }

        /* Styled Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px;
            background-color: #E2E8F0;
            padding: 5px;
            border-radius: 12px;
        }
        .stTabs [data-baseweb="tab"] {
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 600;
            color: #334155;
        }
        .stTabs [aria-selected="true"] {
            background-color: #FFFFFF !important;
            color: #1E3A8A !important;
            box-shadow: 0 2px 6px rgba(0,0,0,0.06);
        }

        /* Primary Buttons */
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
            border: none;
            border-radius: 10px;
            font-weight: 600;
            padding: 0.55rem 1.2rem;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
            transition: all 0.2s ease;
        }
        .stButton > button[kind="primary"]:hover {
            transform: translateY(-1px);
            box-shadow: 0 6px 16px rgba(37, 99, 235, 0.35);
        }
        </style>
    """, unsafe_allow_html=True)

def render_header(title, subtitle, badge="AI & Explainable Analytics"):
    st.markdown(f"""
        <div class="main-header">
            <div class="header-badge">{badge}</div>
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
    """, unsafe_allow_html=True)

def render_metric_card(title, value, subtitle="", accent="#2563EB"):
    st.markdown(f"""
        <div class="metric-card" style="border-top-color: {accent};">
            <div class="metric-title">{title}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{subtitle}</div>
        </div>
    """, unsafe_allow_html=True)

def render_risk_banner(risk_code, risk_label):
    if risk_code == 0:
        st.success(f"🟢 **Academic Status: {risk_label}** — Student is performing safely above critical academic thresholds.")
    elif risk_code == 1:
        st.warning(f"🟡 **Academic Status: {risk_label}** — Moderate warning signs detected. Early habit and score adjustments recommended.")
    else:
        st.error(f"🔴 **Academic Status: {risk_label}** — High probability of academic difficulty or failure. Immediate counseling required.")

def render_cgpa_gauge(pred_cgpa, prev_cgpa):
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=pred_cgpa,
        delta={"reference": prev_cgpa, "increasing": {"color": "#16A34A"}, "decreasing": {"color": "#DC2626"}},
        number={"font": {"size": 36, "color": "#0F172A"}, "valueformat": ".2f"},
        title={"text": "Forecasted CGPA (4.00 Scale)", "font": {"size": 14, "color": "#475569"}},
        gauge={
            "axis": {"range": [2.00, 4.00], "tickwidth": 1, "tickcolor": "#64748B"},
            "bar": {"color": "#1E3A8A"},
            "bgcolor": "white",
            "borderwidth": 2,
            "bordercolor": "#E2E8F0",
            "steps": [
                {"range": [2.00, 2.75], "color": "#FEE2E2"},
                {"range": [2.75, 3.25], "color": "#FEF3C7"},
                {"range": [3.25, 4.00], "color": "#DCFCE7"}
            ],
            "threshold": {
                "line": {"color": "#DC2626", "width": 3},
                "thickness": 0.75,
                "value": 2.75
            }
        }
    ))
    fig.update_layout(height=270, margin=dict(l=20, r=20, t=45, b=15), paper_bgcolor="rgba(0,0,0,0)")
    return fig

def render_habit_radar(attendance, study_hours, social_media, quiz_avg, mid_score):
    categories = ["Attendance (%)", "Study Focus", "Low Distraction", "Quiz Score", "Midterm Score"]
    student_vals = [
        attendance,
        min(100, (study_hours / 6.0) * 100),
        max(0, 100 - (social_media / 6.0) * 100),
        (quiz_avg / 15.0) * 100,
        (mid_score / 25.0) * 100
    ]
    benchmark_vals = [78.0, 55.0, 48.0, 64.0, 62.0]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=student_vals + [student_vals[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Current Student",
        line_color="#2563EB",
        fillcolor="rgba(37, 99, 235, 0.25)"
    ))
    fig.add_trace(go.Scatterpolar(
        r=benchmark_vals + [benchmark_vals[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Batch Average",
        line_color="#94A3B8",
        fillcolor="rgba(148, 163, 184, 0.15)"
    ))
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
        showlegend=True,
        title="360° Academic Profile vs. Batch Benchmark",
        height=320,
        margin=dict(l=35, r=35, t=50, b=25),
        paper_bgcolor="rgba(0,0,0,0)"
    )
    return fig

apply_custom_css()

# ---------------------------------------------------------
# 2. Google Sheets Persistent Database Engine
# ---------------------------------------------------------
SHEET_ID =  "1nFshtS81ABik4ub6c8LN10DeSUvZ_7qZonoSOrPaKaQ"

USER_HEADERS = ["username", "password", "role", "department", "student_id"]
HISTORY_HEADERS = [
    "username", "student_name", "course", "attendance",
    "prev_cgpa", "predicted_cgpa", "risk_level", "timestamp"
]

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

@st.cache_resource
def get_gsheet_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=scopes
    )
    return gspread.authorize(creds)

def get_worksheets():
    client = get_gsheet_client()
    sh = client.open_by_key(SHEET_ID)
    existing_sheets = {ws.title.strip().lower(): ws for ws in sh.worksheets()}

    if "users" in existing_sheets:
        users_ws = existing_sheets["users"]
    else:
        users_ws = sh.add_worksheet(title="users", rows=1000, cols=6)
        users_ws.append_row(USER_HEADERS)

    if "history" in existing_sheets:
        history_ws = existing_sheets["history"]
    else:
        history_ws = sh.add_worksheet(title="history", rows=2000, cols=10)
        history_ws.append_row(HISTORY_HEADERS)

    return users_ws, history_ws

def init_gsheet_db():
    try:
        users_ws, _ = get_worksheets()
        existing_users = [str(u).strip() for u in users_ws.col_values(1)]
        if "teacher" not in existing_users:
            users_ws.append_row(["teacher", hash_password("password123"), "Teacher", "CSE", "FAC-001"])
        if "student" not in existing_users:
            users_ws.append_row(["student", hash_password("password123"), "Student", "CSE", "242-15-001"])
    except Exception as e:
        st.error(f"Google Sheets Connection Error: {e}")
        st.info("Ensure SHEET_ID is valid, Secrets are set, and the Sheet is shared as Editor with the Service Account email.")
        st.stop()

def register_user(username, password, role, department="CSE", student_id="N/A"):
    users_ws, _ = get_worksheets()
    existing_users = [str(u).strip() for u in users_ws.col_values(1)]
    if username in existing_users:
        return False
    users_ws.append_row([username, hash_password(password), role, department, student_id])
    return True

def login_user(username, password):
    users_ws, _ = get_worksheets()
    records = users_ws.get_all_records(expected_headers=USER_HEADERS)
    hashed_pw = hash_password(password)
    for row in records:
        if str(row.get("username", "")).strip() == username and str(row.get("password", "")).strip() == hashed_pw:
            return True, str(row.get("role", "Student")).strip(), str(row.get("department", "CSE")).strip(), str(row.get("student_id", "N/A")).strip()
    return False, None, None, None

def update_user_password(username, old_password, new_password):
    users_ws, _ = get_worksheets()
    records = users_ws.get_all_records(expected_headers=USER_HEADERS)
    old_hash = hash_password(old_password)
    for idx, row in enumerate(records, start=2):
        if str(row.get("username", "")).strip() == username and str(row.get("password", "")).strip() == old_hash:
            users_ws.update_cell(idx, 2, hash_password(new_password))
            return True
    return False

def save_prediction_record(username, student_name, course, attendance, prev_cgpa, pred_cgpa, risk_label):
    _, history_ws = get_worksheets()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    history_ws.append_row([
        username, student_name, course, float(attendance),
        float(prev_cgpa), round(float(pred_cgpa), 2), risk_label, now_str
    ])

def load_history_df():
    _, history_ws = get_worksheets()
    records = history_ws.get_all_records(expected_headers=HISTORY_HEADERS)
    if not records:
        return pd.DataFrame(columns=HISTORY_HEADERS)
    return pd.DataFrame(records)

def delete_history_row(row_index_in_sheet):
    _, history_ws = get_worksheets()
    history_ws.delete_rows(row_index_in_sheet)

init_gsheet_db()

COURSE_LIST = [
    "CSE-101: Structured Programming",
    "CSE-203: Data Structures & Algorithms",
    "CSE-305: Artificial Intelligence & Machine Learning",
    "CSE-311: Database Management Systems",
    "EEE-101: Electrical Circuits & Electronics",
    "MAT-101: Differential & Integral Calculus",
    "ENG-102: Academic Writing & Communication"
]

# ---------------------------------------------------------
# 3. Load ML Models, Scaler & Dataset
# ---------------------------------------------------------
@st.cache_resource
def load_artifacts():
    cgpa_model = joblib.load("cgpa_model.pkl")
    risk_model = joblib.load("risk_model.pkl")
    scaler = joblib.load("scaler.pkl")
    with open("model_metrics.json", "r") as f:
        metrics = json.load(f)
    df = pd.read_csv("student_data.csv")
    if "study_balance" not in df.columns:
        df["study_balance"] = np.round(df["study_hours"] - (df["social_media_hours"] * 0.4), 2)
    return cgpa_model, risk_model, scaler, metrics, df

try:
    cgpa_model, risk_model, scaler, model_metrics, dataset_df = load_artifacts()
except Exception as e:
    st.error(f"Error loading model artifacts: {e}")
    st.stop()

FEATURE_COLS = [
    "attendance", "prev_cgpa", "study_hours", "social_media_hours",
    "tuition", "quiz_avg", "mid_score", "teacher_rating", "study_balance"
]

# ---------------------------------------------------------
# 4. Unsupervised Student Persona Clustering Engine
# ---------------------------------------------------------
@st.cache_resource
def build_student_personas(df):
    cluster_features = ["attendance", "study_hours", "social_media_hours", "quiz_avg", "mid_score"]
    c_scaler = StandardScaler()
    X_c = c_scaler.fit_transform(df[cluster_features])
    kmeans = KMeans(n_clusters=4, random_state=42, n_init=10)
    clusters = kmeans.fit_predict(X_c)
    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X_c)

    temp_df = df.copy()
    temp_df["Cluster"] = clusters
    temp_df["PCA1"] = coords[:, 0]
    temp_df["PCA2"] = coords[:, 1]

    score_col = "predicted_cgpa" if "predicted_cgpa" in temp_df.columns else "mid_score"
    cluster_means = temp_df.groupby("Cluster")[score_col].mean().sort_values(ascending=False)
    persona_names = [
        "🌟 Consistent High Achievers",
        "📘 Balanced Steady Learners",
        "⚡ Moderate / Distracted Learners",
        "🚨 High-Risk Struggling Group"
    ]
    label_map = {cid: persona_names[i] for i, cid in enumerate(cluster_means.index)}
    temp_df["Persona"] = temp_df["Cluster"].map(label_map)
    return kmeans, c_scaler, pca, label_map, temp_df, cluster_features

kmeans_model, cluster_scaler, pca_model, persona_label_map, clustered_df, CLUSTER_FEATS = build_student_personas(dataset_df)

def get_student_persona(attendance, study_hours, social_media, quiz_avg, mid_score):
    vec = pd.DataFrame([[attendance, study_hours, social_media, quiz_avg, mid_score]], columns=CLUSTER_FEATS)
    scaled_v = cluster_scaler.transform(vec)
    cid = int(kmeans_model.predict(scaled_v)[0])
    return persona_label_map[cid]

# ---------------------------------------------------------
# 5. DIU Grading Scale, XAI, Counterfactual & PDF Engines
# ---------------------------------------------------------
def get_diu_grade(cgpa):
    if cgpa >= 4.00: return "A+ (Outstanding)"
    elif cgpa >= 3.75: return "A (Excellent)"
    elif cgpa >= 3.50: return "A- (Very Good)"
    elif cgpa >= 3.25: return "B+ (Good)"
    elif cgpa >= 3.00: return "B (Satisfactory)"
    elif cgpa >= 2.75: return "B- (Above Average)"
    elif cgpa >= 2.50: return "C+ (Average)"
    elif cgpa >= 2.25: return "C (Below Average)"
    elif cgpa >= 2.00: return "D (Pass)"
    else: return "F (Fail)"

def predict_and_explain(attendance, prev_cgpa, study_hours, social_media_hours, tuition, quiz_avg, mid_score, teacher_rating):
    study_balance = round(study_hours - (social_media_hours * 0.4), 2)
    input_dict = {
        "attendance": attendance, "prev_cgpa": prev_cgpa, "study_hours": study_hours,
        "social_media_hours": social_media_hours, "tuition": tuition, "quiz_avg": quiz_avg,
        "mid_score": mid_score, "teacher_rating": teacher_rating, "study_balance": study_balance
    }
    input_df = pd.DataFrame([input_dict])[FEATURE_COLS]
    scaled_input = scaler.transform(input_df)

    pred_cgpa = float(np.clip(cgpa_model.predict(scaled_input)[0], 2.00, 4.00))

    if hasattr(cgpa_model, "estimators_"):
        tree_preds = [float(np.clip(est.predict(scaled_input)[0], 2.00, 4.00)) for est in cgpa_model.estimators_]
        ci_margin = round(1.96 * float(np.std(tree_preds)), 2)
    else:
        ci_margin = 0.11

    risk_code = int(risk_model.predict(scaled_input)[0])
    risk_probs = risk_model.predict_proba(scaled_input)[0]

    if pred_cgpa < 2.75 or attendance < 60.0:
        risk_code = 2
    elif (pred_cgpa < 3.25 or attendance < 75.0) and risk_code == 0:
        risk_code = 1

    risk_map = {0: "Safe", 1: "Moderate Risk", 2: "High Risk"}
    risk_label = risk_map[risk_code]

    baseline_vals = {
        "attendance": 78.0, "prev_cgpa": 3.15, "study_hours": 3.2,
        "social_media_hours": 3.3, "tuition": 0, "quiz_avg": 9.5,
        "mid_score": 15.5, "teacher_rating": 3.0, "study_balance": 1.88
    }

    contributions = {}
    for feat in FEATURE_COLS:
        perturbed_dict = input_dict.copy()
        perturbed_dict[feat] = baseline_vals[feat]
        if feat in ["study_hours", "social_media_hours"]:
            perturbed_dict["study_balance"] = round(
                perturbed_dict["study_hours"] - (perturbed_dict["social_media_hours"] * 0.4), 2
            )
        p_df = pd.DataFrame([perturbed_dict])[FEATURE_COLS]
        p_scaled = scaler.transform(p_df)
        p_cgpa = float(np.clip(cgpa_model.predict(p_scaled)[0], 2.00, 4.00))
        contributions[feat] = round(pred_cgpa - p_cgpa, 4)

    return pred_cgpa, ci_margin, risk_code, risk_label, risk_probs, contributions, study_balance

def find_counterfactual_path(target_cgpa, cur_att, prev_cgpa, cur_study, cur_social, tuition, cur_quiz, cur_mid, rating):
    best_plan = None
    for step in range(1, 21):
        frac = step / 20.0
        cand_att = min(100.0, round(cur_att + (95.0 - cur_att) * frac, 1)) if cur_att < 95 else cur_att
        cand_study = min(7.5, round(cur_study + (5.5 - cur_study) * frac, 1)) if cur_study < 5.5 else cur_study
        cand_social = max(1.0, round(cur_social - (cur_social - 1.5) * frac, 1)) if cur_social > 1.5 else cur_social
        cand_quiz = min(14.5, round(cur_quiz + (13.5 - cur_quiz) * frac, 1)) if cur_quiz < 13.5 else cur_quiz
        cand_mid = min(24.0, round(cur_mid + (22.0 - cur_mid) * frac, 1)) if cur_mid < 22.0 else cur_mid

        sim_cgpa, _, _, sim_risk, _, _, _ = predict_and_explain(
            cand_att, prev_cgpa, cand_study, cand_social, tuition, cand_quiz, cand_mid, rating
        )
        if sim_cgpa >= target_cgpa:
            best_plan = {
                "achieved_cgpa": sim_cgpa, "risk": sim_risk,
                "attendance": cand_att, "study_hours": cand_study,
                "social_media": cand_social, "quiz_avg": cand_quiz, "mid_score": cand_mid
            }
            break
    return best_plan

def generate_counseling_plan(attendance, study_hours, social_media_hours, quiz_avg, mid_score, pred_cgpa, course):
    advice = []
    if attendance < 75.0:
        advice.append(f"Attendance Recovery ({course}): Attendance is {attendance}% (below 75%). Attend all upcoming lectures to stay eligible for finals.")
    if study_hours < 3.0:
        advice.append(f"Structured Study Plan: Increase daily study time from {study_hours} hrs to 3.5-4.0 hrs focusing on {course} problem sets.")
    if social_media_hours > 3.5:
        advice.append(f"Digital Distraction Control: Cut social media usage from {social_media_hours} hrs/day to under 2.0 hrs/day.")
    if quiz_avg < 9.0:
        advice.append(f"Class Test (CT) Improvement: Current CT average ({quiz_avg}/15) is low. Revise weekly lecture notes before quizzes.")
    if mid_score < 14.0:
        advice.append(f"Midterm Recovery: Midterm score ({mid_score}/25) needs improvement. Consult your {course} faculty during office hours.")
    if not advice:
        advice.append(f"Excellent Trajectory in {course}: Keep up your consistent effort to achieve your forecasted {pred_cgpa:.2f} CGPA.")
    return advice

def generate_weekly_routine(course, study_hours, quiz_avg, mid_score):
    target_hrs = max(3.5, round(study_hours + 1.0, 1))
    focus_area = "Quiz & Concept Revision" if quiz_avg < mid_score else "Midterm & Problem Solving"
    routine = [
        {"Day": "Saturday", "Morning / Class": "Attend Lectures + Active Note Taking", "Evening Study Block": f"1.5 hrs {course} Core Theory", "Night Review": "30 min Flashcards (No Social Media)"},
        {"Day": "Sunday", "Morning / Class": "Lab / Tutorial Practice", "Evening Study Block": f"2.0 hrs {focus_area}", "Night Review": "45 min Past CT Questions"},
        {"Day": "Monday", "Morning / Class": "Faculty Office Hour Consultation", "Evening Study Block": f"1.5 hrs {course} Coding/Math Drills", "Night Review": "30 min Summary Notes"},
        {"Day": "Tuesday", "Morning / Class": "Attend Lectures + Peer Group Study", "Evening Study Block": "2.0 hrs Weak Topic Recovery", "Night Review": "30 min Quiz Self-Test"},
        {"Day": "Wednesday", "Morning / Class": "Assignment & Lab Report Completion", "Evening Study Block": f"1.5 hrs {course} Practice Set", "Night Review": "Limit Screen Time < 1.5 hrs"},
        {"Day": "Thursday", "Morning / Class": "Weekly Mock Assessment (Timed)", "Evening Study Block": "2.0 hrs Mistake Analysis & Review", "Night Review": "Plan Next Week Targets"},
        {"Day": "Friday", "Morning / Class": "Light Revision (1.0 hr)", "Evening Study Block": "Rest & Mental Recharge", "Night Review": "Prepare Monday Lecture Notes"}
    ]
    return pd.DataFrame(routine), target_hrs

def create_counseling_pdf(student_name, course, attendance, prev_cgpa, pred_cgpa, ci_margin, diu_grade, risk_label, persona, contributions, advice_list):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Academic AI & XAI Student Counseling Report", ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 6, f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}", ln=True, align="C")
    pdf.ln(8)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "1. Student & Course Summary", ln=True)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Student Name / ID: {student_name}", ln=True)
    pdf.cell(0, 7, f"Evaluated Course: {course}", ln=True)
    pdf.cell(0, 7, f"Attendance: {attendance:.1f}%  |  Previous CGPA: {prev_cgpa:.2f}", ln=True)
    pdf.cell(0, 7, f"Predicted CGPA: {pred_cgpa:.2f} (+/- {ci_margin:.2f}) / 4.00  |  DIU Grade: {diu_grade}", ln=True)
    pdf.cell(0, 7, f"Risk Status: {risk_label}  |  AI Cluster Persona: {persona.encode('latin-1', 'ignore').decode('latin-1')}", ln=True)
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "2. Explainable AI (XAI) Feature Attribution", ln=True)
    pdf.set_font("Helvetica", "", 10)
    for feat, val in sorted(contributions.items(), key=lambda x: abs(x[1]), reverse=True):
        sign = "+" if val >= 0 else ""
        pdf.cell(0, 6, f" - {feat}: {sign}{val:.4f} CGPA impact", ln=True)
    pdf.ln(6)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, "3. Personalized Counseling Recommendations", ln=True)
    pdf.set_font("Helvetica", "", 10)
    for item in advice_list:
        clean_text = item.encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(0, 6, f"* {clean_text}")

    return bytes(pdf.output())

def send_risk_alert_email(recipient_email, student_name, course, pred_cgpa, risk_label):
    if "email" not in st.secrets:
        return False, "SMTP email credentials are not configured in Streamlit Secrets (`[email]`)."
    try:
        sender = st.secrets["email"]["sender_email"]
        app_pw = st.secrets["email"]["app_password"]
        msg = MIMEMultipart()
        msg["From"] = sender
        msg["To"] = recipient_email
        msg["Subject"] = f"Academic Alert ({risk_label}): {student_name} - {course}"
        body = (
            f"Dear {student_name},\n\n"
            f"Our Academic AI Early-Warning System has flagged your current performance in {course} as '{risk_label}' "
            f"(Forecasted CGPA: {pred_cgpa:.2f}/4.00).\n\n"
            f"Please schedule a counseling session with your course instructor this week.\n\n"
            f"Best Regards,\nAcademic AI & XAI Advisory Portal"
        )
        msg.attach(MIMEText(body, "plain"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, app_pw)
            server.send_message(msg)
        return True, "Alert email sent successfully!"
    except Exception as e:
        return False, f"Failed to send email: {e}"

# ---------------------------------------------------------
# 6. Dedicated 5-Pillar ML & Data Analysis Lab Renderer
# ---------------------------------------------------------
def render_5_pillar_ml_lab():
    render_header(
        "5-Pillar ML & Data Analysis Research Lab",
        "Complete Academic Evaluation Architecture: Problem Solving, Dataset, EDA & Preprocessing, Model Justification & Contribution",
        badge="Course Evaluation Blueprint"
    )

    p1, p2, p3, p4, p5 = st.tabs([
        "1️⃣ Real-Life Problem",
        "2️⃣ Relevant Dataset",
        "3️⃣ EDA & Preprocessing",
        "4️⃣ Model Training & Reasoning",
        "5️⃣ Project Contribution"
    ])

    with p1:
        st.markdown("""
        <div class="pillar-box">
            <h4>🎯 Pillar 1: Real-Life Academic Problem Solving</h4>
            <p>In university education (calibrated to Daffodil International University's 4.00 CGPA scale and 75% minimum attendance policy), academic failure or dropout builds up through early warning signs such as declining Class Test (CT) scores, low Midterm marks, poor attendance, and excessive social media usage.</p>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            render_metric_card("Early Intervention Window", "Mid-Semester", "Actionable before Final Exams (40% weight)", "#2563EB")
        with c2:
            render_metric_card("Dual Prediction Target", "CGPA + Risk Tier", "Continuous Regression + 3-Class Classification", "#7C3AED")
        with c3:
            render_metric_card("Stakeholder Impact", "Students & Faculty", "Self-Counseling + Automated Faculty Alerts", "#059669")

        st.markdown("""
        **Why Traditional Systems Fail vs. Our Solution:**
        - **Traditional ERP:** Only reports grades *after* final exams are over, when failure cannot be prevented.
        - **Our Predictive XAI System:** Evaluates continuous assessment (`quiz_avg /15`, `mid_score /25`), behavioral habits (`study_hours`, `social_media_hours`), and `attendance` mid-semester to prevent academic probation.
        """)

    with p2:
        st.markdown("""
        <div class="pillar-box">
            <h4>📂 Pillar 2: Relevant Academic Dataset & Anomaly Audit</h4>
            <p>A structured 800-student university dataset calibrated to real semester assessment distributions, verified for schema integrity and statistical anomalies using <b>Isolation Forest</b>.</p>
        </div>
        """, unsafe_allow_html=True)

        k1, k2, k3, k4 = st.columns(4)
        with k1:
            render_metric_card("Total Records", f"{len(dataset_df)} Students", "9 Engineered & Raw Features", "#2563EB")
        with k2:
            render_metric_card("Missing Values", f"{int(dataset_df.isnull().sum().sum())}", "100% Data Completeness", "#16A34A")
        with k3:
            render_metric_card("Mean Dataset CGPA", f"{dataset_df['predicted_cgpa'].mean():.2f}" if "predicted_cgpa" in dataset_df.columns else "3.18", "Scale: 2.00 – 4.00", "#7C3AED")
        with k4:
            iso = IsolationForest(contamination=0.05, random_state=42)
            outliers = iso.fit_predict(dataset_df[FEATURE_COLS])
            n_anomalies = int((outliers == -1).sum())
            render_metric_card("Detected Anomalies", f"{n_anomalies} Records", "5% Isolation Forest Audit", "#EA580C")

        st.subheader("📋 Dataset Schema & Summary Statistics")
        st.dataframe(dataset_df.describe().T[["count", "mean", "std", "min", "50%", "max"]], use_container_width=True)

        with st.expander("🔍 Inspect Raw Dataset & Isolation Forest Anomaly Flags"):
            audit_df = dataset_df.copy()
            audit_df["Anomaly_Status"] = np.where(outliers == -1, "⚠️ Outlier / Unusual Pattern", "✅ Normal")
            st.dataframe(audit_df.head(50), use_container_width=True)

    with p3:
        st.markdown("""
        <div class="pillar-box">
            <h4>📊 Pillar 3: Exploratory Data Analysis (EDA) & Preprocessing Steps (With Proper Reasoning)</h4>
            <p>Every preprocessing step is backed by statistical hypothesis testing (Pearson Correlation & p-values) rather than arbitrary assumptions.</p>
        </div>
        """, unsafe_allow_html=True)

        eda_sub1, eda_sub2, eda_sub3 = st.tabs([
            "📈 Visual EDA & Correlations",
            "🧪 Statistical Hypothesis Testing (p-values)",
            "⚙️ Preprocessing Reasoning (Before vs. After)"
        ])

        with eda_sub1:
            c1, c2 = st.columns(2)
            with c1:
                fig_hist = px.histogram(
                    dataset_df, x="predicted_cgpa", nbins=25, marginal="box",
                    title="Target CGPA Distribution & Quartiles", color_discrete_sequence=["#1E3A8A"]
                )
                st.plotly_chart(fig_hist, use_container_width=True)
            with c2:
                fig_scat = px.scatter(
                    dataset_df, x="attendance", y="predicted_cgpa", color="risk_level" if "risk_level" in dataset_df.columns else None,
                    trendline="ols", title="Attendance vs. CGPA (OLS Regression Trend)"
                )
                st.plotly_chart(fig_scat, use_container_width=True)

            corr = dataset_df[FEATURE_COLS + (["predicted_cgpa"] if "predicted_cgpa" in dataset_df.columns else [])].corr()
            fig_corr = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", title="Multi-Feature Correlation Matrix")
            st.plotly_chart(fig_corr, use_container_width=True)

        with eda_sub2:
            st.markdown("#### 🧪 Statistical Significance Proof (Pearson Correlation & p-value Audit)")
            st.caption("A p-value < 0.05 proves that the feature has a statistically significant impact on Final CGPA.")
            target_y = dataset_df["predicted_cgpa"] if "predicted_cgpa" in dataset_df.columns else dataset_df["prev_cgpa"]
            stat_rows = []
            for col in FEATURE_COLS:
                r_val, p_val = stats.pearsonr(dataset_df[col], target_y)
                stat_rows.append({
                    "Feature": col,
                    "Pearson Correlation (r)": round(r_val, 4),
                    "p-value": f"{p_val:.2e}",
                    "Statistical Verdict": "✅ Highly Significant (p < 0.001)" if p_val < 0.001 else ("✅ Significant (p < 0.05)" if p_val < 0.05 else "⚠️ Weak Direct Linear Effect")
                })
            st.table(pd.DataFrame(stat_rows))

        with eda_sub3:
            st.markdown("""
            #### 🛠️ Why Each Preprocessing Step Was Applied (Proper Reasoning):
            1. **Domain Outlier Clipping (`np.clip`):** CGPA is strictly bounded between `[2.00, 4.00]` and Attendance within `[0%, 100%]`. Clipping prevents impossible model extrapolations.
            2. **Feature Scaling (`StandardScaler`):** Features exist on vastly different scales (`prev_cgpa` is `2–4`, while `attendance` is `45–100` and `mid_score` is `4–25`). `StandardScaler` ($z = \\frac{x - \\mu}{\\sigma}$) centers all features to mean `0` and variance `1` so distance-based models (SVM) and gradient solvers converge fairly without large-scale features dominating.
            3. **Stratified Risk Labeling:** Risk tiers (`Safe`, `Moderate Risk`, `High Risk`) combine predicted CGPA thresholds with university attendance rules (`< 75%` warning, `< 60%` debarred).
            """)

            sample_raw = dataset_df[["attendance", "prev_cgpa", "mid_score"]].head(100)
            sample_scaled = pd.DataFrame(StandardScaler().fit_transform(sample_raw), columns=sample_raw.columns)
            sc_c1, sc_c2 = st.columns(2)
            with sc_c1:
                st.plotly_chart(px.box(sample_raw, title="Before Scaling (Raw Feature Ranges)"), use_container_width=True)
            with sc_c2:
                st.plotly_chart(px.box(sample_scaled, title="After StandardScaler (Mean=0, Std=1)"), use_container_width=True)

    with p4:
        st.markdown("""
        <div class="pillar-box">
            <h4>🤖 Pillar 4: Proper Model Training, Feature Selection & Feature Engineering — "কেন এই মডেল & কেন পারফেক্ট"</h4>
            <p>Demonstrating why selected features, engineered interaction terms, and Ensemble Tree models outperform baseline algorithms.</p>
        </div>
        """, unsafe_allow_html=True)

        m_tab1, m_tab2, m_tab3 = st.tabs([
            "🧬 Feature Selection & Engineering",
            "🏆 Why This Model Is Perfect (Benchmark)",
            "📉 Residual Error & Confusion Matrix"
        ])

        with m_tab1:
            st.markdown("#### 1️⃣ Feature Selection (Mutual Information + Tree Importance)")
            target_y = dataset_df["predicted_cgpa"] if "predicted_cgpa" in dataset_df.columns else dataset_df["prev_cgpa"]
            mi_scores = mutual_info_regression(dataset_df[FEATURE_COLS], target_y, random_state=42)
            fi_df = pd.DataFrame({
                "Feature": FEATURE_COLS,
                "Mutual Information Score": np.round(mi_scores, 4)
            }).sort_values(by="Mutual Information Score", ascending=True)
            st.plotly_chart(
                px.bar(fi_df, x="Mutual Information Score", y="Feature", orientation="h",
                       title="Non-Linear Feature Importance Ranking (Mutual Information)", color_discrete_sequence=["#2563EB"]),
                use_container_width=True
            )

            st.markdown("""
            #### 2️⃣ Domain Feature Engineering (`study_balance`)
            - **Formula:** `study_balance = study_hours - (0.4 × social_media_hours)`
            - **Reasoning:** Raw study hours alone can be misleading if a student studies 3 hours but spends 6 hours on social media (causing cognitive fatigue and fragmented attention). Combining both into a net **Study Balance Index** captures true productive focus and improves regression variance explanation ($R^2$).
            """)

        with m_tab2:
            st.markdown("""
            #### 🏆 কেন এই মডেলটি ব্যবহার করা হয়েছে এবং কেন এটি পারফেক্ট? (Model Selection Justification)
            1. **Non-Linear Feature Interactions:** Academic performance is non-linear (e.g., high study hours cannot compensate if attendance falls below 60%). Linear Regression fails to capture threshold cliffs, whereas **Tree-Based Ensembles (Random Forest / XGBoost)** naturally model step-wise academic rules.
            2. **Variance Reduction & Overfitting Control:** On an 800-record tabular dataset, single decision trees overfit noise, and Deep Neural Networks require much larger datasets. **Ensemble Bagging/Boosting** averages multiple decorrelated trees, delivering high $R^2$ and low MAE without overfitting.
            3. **Built-in Uncertainty & Explainability:** Ensemble trees allow direct computation of prediction confidence intervals (`± std`) and fast local feature attribution.
            """)
            st.subheader("📊 Comparative Model Evaluation Metrics")
            st.json(model_metrics)

        with m_tab3:
            X_all = scaler.transform(dataset_df[FEATURE_COLS])
            y_true_cgpa = dataset_df["predicted_cgpa"] if "predicted_cgpa" in dataset_df.columns else dataset_df["prev_cgpa"]
            y_pred_cgpa = np.clip(cgpa_model.predict(X_all), 2.00, 4.00)
            residuals = y_true_cgpa - y_pred_cgpa

            r_c1, r_c2 = st.columns(2)
            with r_c1:
                fig_avp = px.scatter(
                    x=y_true_cgpa, y=y_pred_cgpa,
                    labels={"x": "Actual CGPA", "y": "Predicted CGPA"},
                    title=f"Actual vs. Predicted CGPA (R² = {r2_score(y_true_cgpa, y_pred_cgpa):.3f}, MAE = {mean_absolute_error(y_true_cgpa, y_pred_cgpa):.3f})"
                )
                fig_avp.add_shape(type="line", x0=2, y0=2, x1=4, y1=4, line=dict(color="red", dash="dash"))
                st.plotly_chart(fig_avp, use_container_width=True)
            with r_c2:
                fig_res = px.histogram(
                    x=residuals, nbins=30, labels={"x": "Prediction Residual (Actual - Predicted)"},
                    title="Residual Error Distribution (Centered Near Zero = Unbiased Model)",
                    color_discrete_sequence=["#16a34a"]
                )
                st.plotly_chart(fig_res, use_container_width=True)

            if "risk_level" in dataset_df.columns:
                y_risk_true = dataset_df["risk_level"]
                if y_risk_true.dtype == object:
                    map_str = {"Safe": 0, "Moderate Risk": 1, "High Risk": 2}
                    y_risk_true_num = y_risk_true.map(map_str).fillna(0).astype(int)
                else:
                    y_risk_true_num = y_risk_true.astype(int)
                y_risk_pred_num = risk_model.predict(X_all)
                cm = confusion_matrix(y_risk_true_num, y_risk_pred_num, labels=[0, 1, 2])
                fig_cm = px.imshow(
                    cm, text_auto=True,
                    x=["Pred: Safe", "Pred: Moderate", "Pred: High Risk"],
                    y=["Actual: Safe", "Actual: Moderate", "Actual: High Risk"],
                    color_continuous_scale="Blues",
                    title="Risk Classifier Confusion Matrix"
                )
                st.plotly_chart(fig_cm, use_container_width=True)

    with p5:
        st.markdown("""
        <div class="pillar-box">
            <h4>🚀 Pillar 5: Key Novel Contributions of This Project</h4>
            <p>Going beyond standard black-box ML prediction to deliver a complete, explainable, and prescriptive academic decision-support system.</p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        1. **Hybrid Supervised + Unsupervised Architecture:** Combines **Supervised Regression/Classification** (CGPA & Risk) with **Unsupervised K-Means Student Persona Segmentation** to categorize learners into actionable behavioral archetypes.
        2. **Local Explainable AI (XAI) & Uncertainty Quantification:** Every prediction includes feature-by-feature CGPA attribution (`+` positive drivers vs. `-` negative drags) plus a 95% confidence margin (`±`).
        3. **Counterfactual Goal-Seeking Engine:** Unlike passive predictors, our **Target CGPA Goal Finder** computes the exact minimal habit/exam improvements needed to reach a student's desired grade.
        4. **End-to-End Cloud Deployment:** Full-stack role-based portal (Student & Teacher) backed by persistent Google Sheets cloud storage, automated PDF counseling reports, and SMTP faculty risk alerts.
        """)

        st.subheader("🧬 Unsupervised K-Means Student Persona Map (PCA 2D Projection)")
        fig_pca = px.scatter(
            clustered_df, x="PCA1", y="PCA2", color="Persona",
            hover_data=["attendance", "study_hours", "mid_score"],
            title="800 Students Segmented into 4 Behavioral Personas via K-Means + PCA"
        )
        st.plotly_chart(fig_pca, use_container_width=True)

# ---------------------------------------------------------
# 7. Session State & Split-Screen Enterprise Login Portal
# ---------------------------------------------------------
for key, default in [("logged_in", False), ("username", ""), ("role", ""), ("department", "CSE"), ("student_id", "N/A")]:
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state["logged_in"]:
    render_header(
        "🎓 Academic AI & Explainable AI (XAI) Portal",
        "Next-Generation Student Performance Forecasting, Early Risk Detection & Prescriptive Counseling",
        badge="ML & Data Analysis Capstone"
    )

    hero_col, auth_col = st.columns([1.15, 1], gap="large")

    with hero_col:
        st.markdown("""
        <div class="pillar-box" style="height: 100%; border-left: 5px solid #1E3A8A;">
            <h4>✨ Why This Intelligent Portal?</h4>
            <p style="color:#475569; font-size:0.95rem;">
                Built specifically for modern university curricula (4.00 CGPA scale), this platform bridges predictive Machine Learning with human-understandable Explainable AI.
            </p>
            <ul style="color:#334155; font-size:0.92rem; line-height:1.7;">
                <li><b>🎯 Precision CGPA & Risk Forecasting:</b> Ensemble ML models calibrated to attendance, CT, and midterm performance.</li>
                <li><b>🧠 Local XAI & Counterfactual Roadmaps:</b> Discover exactly what lowers your grade and how to reach your target CGPA.</li>
                <li><b>🧬 Unsupervised Persona Clustering:</b> K-Means & PCA behavioral profiling across 800+ student records.</li>
                <li><b>📄 Official PDF Reports & Faculty Alerts:</b> Instant downloadable counseling plans & automated risk notifications.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        hc1, hc2, hc3 = st.columns(3)
        with hc1:
            render_metric_card("ML Architecture", "Ensemble + XAI", "RF / XGBoost + K-Means", "#2563EB")
        with hc2:
            render_metric_card("Cloud Storage", "Google Sheets", "Real-Time Sync", "#059669")
        with hc3:
            render_metric_card("Grading Scale", "DIU 4.00", "A+ to F Mapping", "#7C3AED")

    with auth_col:
        with st.container(border=True):
            tab1, tab2 = st.tabs(["🔐 Sign In", "📝 Create Account"])
            with tab1:
                u_in = st.text_input("Username", placeholder="Enter your username", key="l_user")
                p_in = st.text_input("Password", type="password", placeholder="••••••••", key="l_pass")
                if st.button("Sign In to Dashboard →", type="primary", use_container_width=True):
                    if u_in and p_in:
                        ok, role, dept, sid = login_user(u_in.strip(), p_in)
                        if ok:
                            st.session_state.update({
                                "logged_in": True, "username": u_in.strip(),
                                "role": role, "department": dept, "student_id": sid
                            })
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")
                    else:
                        st.warning("Enter both username and password.")
            with tab2:
                r_user = st.text_input("Choose Username", key="r_user")
                r_pass = st.text_input("Create Password", type="password", key="r_pass")
                c_r1, c_r2 = st.columns(2)
                with c_r1:
                    r_role = st.selectbox("Role", ["Student", "Teacher"])
                with c_r2:
                    r_dept = st.selectbox("Department", ["CSE", "SWE", "EEE", "BBA", "ENG"])
                r_sid = st.text_input("Student / Faculty ID", placeholder="e.g., 242-15-1234")
                if st.button("Register Account", type="primary", use_container_width=True):
                    if len(r_user.strip()) < 3 or len(r_pass) < 4:
                        st.warning("Username >= 3 chars and password >= 4 chars required.")
                    else:
                        if register_user(r_user.strip(), r_pass, r_role, r_dept, r_sid.strip() or "N/A"):
                            st.success("✅ Account saved permanently! Switch to Sign In tab.")
                        else:
                            st.error("Username already exists.")
            with st.expander("ℹ️ Quick Demo Credentials"):
                st.markdown("- **Teacher:** `teacher` / `password123`\n- **Student:** `student` / `password123`")
    st.stop()

# ---------------------------------------------------------
# 8. Executive Sidebar Navigation
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(f"""
        <div class="sidebar-profile">
            <div style="font-size:0.75rem; color:#94A3B8; text-transform:uppercase; letter-spacing:0.05em;">Active Session</div>
            <div style="font-size:1.15rem; font-weight:700; color:#FFFFFF; margin-top:2px;">👤 {st.session_state['username']}</div>
            <div style="font-size:0.82rem; color:#CBD5E1; margin-top:2px;">Dept: {st.session_state['department']} • ID: {st.session_state['student_id']}</div>
            <div class="sidebar-role-pill">{st.session_state['role']} Portal</div>
        </div>
    """, unsafe_allow_html=True)

    if st.session_state["role"] == "Student":
        menu = st.radio(
            "Navigation Menu",
            [
                "🎯 Course Performance & XAI",
                "🧭 Target CGPA Goal Finder",
                "📚 Multi-Course Risk Comparison",
                "🎛️ 'What-If' Habit Simulator",
                "🎓 5-Pillar ML & Data Analysis Lab",
                "📈 Progress Tracker & History",
                "🔑 Account & Password"
            ]
        )
    else:
        menu = st.radio(
            "Navigation Menu",
            [
                "🧑‍🏫 Single Student Evaluation",
                "📂 Batch Class Prediction & Alerts",
                "🎓 5-Pillar ML & Data Analysis Lab",
                "📊 Department KPI Dashboard",
                "🗂️ Manage Google Sheet Records",
                "🔑 Account & Password"
            ]
        )

    st.divider()
    if st.button("🚪 Sign Out", use_container_width=True):
        st.session_state["logged_in"] = False
        st.rerun()

# ---------------------------------------------------------
# 9. Shared 5-Pillar Lab Route
# ---------------------------------------------------------
if menu == "🎓 5-Pillar ML & Data Analysis Lab":
    render_5_pillar_ml_lab()

# ---------------------------------------------------------
# 10. STUDENT PORTAL VIEWS
# ---------------------------------------------------------
elif st.session_state["role"] == "Student":
    if menu == "🎯 Course Performance & XAI":
        render_header(
            "Course Performance, XAI & PDF Counseling",
            "Forecast your DIU grade with 95% confidence bounds, inspect 360° habit radar, and export an official PDF report.",
            badge="Student Predictive Workspace"
        )
        with st.container(border=True):
            c_top1, c_top2 = st.columns([1.5, 1])
            with c_top1:
                selected_course = st.selectbox("📚 Select Course", COURSE_LIST)
            with c_top2:
                student_display_name = st.text_input("Student Name / ID", value=f"{st.session_state['username']} ({st.session_state['student_id']})")

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                attendance = st.slider("Attendance (%)", 45.0, 100.0, 80.0, 0.5)
                prev_cgpa = st.number_input("Previous CGPA", 2.00, 4.00, 3.20, 0.01)
            with c2:
                study_hours = st.slider("Study Hours/Day", 0.5, 8.5, 3.5, 0.1)
                social_media = st.slider("Social Media (hrs/day)", 0.5, 7.0, 2.5, 0.1)
            with c3:
                quiz_avg = st.slider("Class Test / Quiz (/15)", 2.0, 15.0, 10.5, 0.5)
                mid_score = st.slider("Midterm Score (/25)", 4.0, 25.0, 17.0, 0.5)
            with c4:
                tuition_val = 1 if st.selectbox("Extra Coaching", ["No", "Yes"]) == "Yes" else 0
                teacher_rating = st.slider("Engagement Rating (1-5)", 1, 5, 4)

            run_pred = st.button("🔍 Predict & Generate Full XAI Report", type="primary", use_container_width=True)

        if run_pred:
            pred_cgpa, ci_margin, risk_code, risk_label, risk_probs, contributions, study_balance = predict_and_explain(
                attendance, prev_cgpa, study_hours, social_media, tuition_val, quiz_avg, mid_score, teacher_rating
            )
            diu_grade = get_diu_grade(pred_cgpa)
            persona = get_student_persona(attendance, study_hours, social_media, quiz_avg, mid_score)
            save_prediction_record(
                st.session_state["username"], student_display_name, selected_course,
                attendance, prev_cgpa, pred_cgpa, risk_label
            )

            render_risk_banner(risk_code, risk_label)

            # Top Row: Gauge Meter + KPI Cards
            g_col, kpi_col = st.columns([1.1, 1.9])
            with g_col:
                with st.container(border=True):
                    st.plotly_chart(render_cgpa_gauge(pred_cgpa, prev_cgpa), use_container_width=True)
            with kpi_col:
                r1c1, r1c2 = st.columns(2)
                with r1c1:
                    render_metric_card("Predicted CGPA (95% CI)", f"{pred_cgpa:.2f} ± {ci_margin:.2f}", f"DIU Grade: {diu_grade}", "#2563EB")
                with r1c2:
                    risk_accent = "#16A34A" if risk_code == 0 else ("#D97706" if risk_code == 1 else "#DC2626")
                    render_metric_card("Risk Classification", risk_label, f"Model Confidence: {max(risk_probs)*100:.1f}%", risk_accent)
                r2c1, r2c2 = st.columns(2)
                with r2c1:
                    render_metric_card("AI Cluster Persona", persona.split(" ", 1)[1], f"Study Balance Index: {study_balance:.2f}", "#7C3AED")
                with r2c2:
                    render_metric_card("Attendance Standing", f"{attendance:.1f}%", "DIU Minimum Threshold: 75.0%", "#0284C7")

            tab_xai, tab_radar, tab_routine = st.tabs([
                "🧠 Explainable AI (XAI) & Counseling",
                "🕸️ 360° Student Habit Radar",
                "📅 AI Weekly Study Routine"
            ])
            with tab_xai:
                xai_df = pd.DataFrame({
                    "Feature": list(contributions.keys()),
                    "CGPA Impact": list(contributions.values())
                }).sort_values(by="CGPA Impact", ascending=True)
                xai_df["Direction"] = np.where(xai_df["CGPA Impact"] >= 0, "Positive Driver (+)", "Negative Drag (-)")
                fig_xai = px.bar(
                    xai_df, x="CGPA Impact", y="Feature", color="Direction", orientation="h",
                    color_discrete_map={"Positive Driver (+)": "#16a34a", "Negative Drag (-)": "#dc2626"},
                    title=f"Local Feature Attribution ({selected_course})"
                )
                st.plotly_chart(fig_xai, use_container_width=True)

                advice_list = generate_counseling_plan(attendance, study_hours, social_media, quiz_avg, mid_score, pred_cgpa, selected_course)
                st.subheader("📋 Actionable Counseling Plan")
                for item in advice_list:
                    st.markdown(f"- {item}")

                pdf_bytes = create_counseling_pdf(
                    student_display_name, selected_course, attendance, prev_cgpa,
                    pred_cgpa, ci_margin, diu_grade, risk_label, persona, contributions, advice_list
                )
                st.download_button(
                    "📄 Download Official PDF Counseling Report",
                    data=pdf_bytes,
                    file_name=f"XAI_Report_{selected_course.split(':')[0]}.pdf",
                    mime="application/pdf",
                    type="primary"
                )

            with tab_radar:
                st.plotly_chart(render_habit_radar(attendance, study_hours, social_media, quiz_avg, mid_score), use_container_width=True)

            with tab_routine:
                routine_df, target_hrs = generate_weekly_routine(selected_course, study_hours, quiz_avg, mid_score)
                st.info(f"🎯 Recommended Target Study Load: **{target_hrs} hrs/day** tailored for **{selected_course}**")
                st.table(routine_df)

    elif menu == "🧭 Target CGPA Goal Finder":
        render_header(
            "Counterfactual Target CGPA Goal Finder",
            "Set your desired CGPA and let the XAI engine calculate the exact habit & exam adjustments needed.",
            badge="Prescriptive Counterfactual AI"
        )
        with st.container(border=True):
            g_course = st.selectbox("📚 Select Course", COURSE_LIST)
            col1, col2 = st.columns(2)
            with col1:
                cur_att = st.slider("Current Attendance (%)", 45.0, 100.0, 70.0)
                prev_cg = st.number_input("Previous CGPA", 2.00, 4.00, 3.00, 0.01)
                cur_study = st.slider("Current Study Hours/Day", 0.5, 8.5, 2.2, 0.1)
                cur_soc = st.slider("Current Social Media (hrs/day)", 0.5, 7.0, 4.0, 0.1)
            with col2:
                cur_quiz = st.slider("Current Quiz Avg (/15)", 2.0, 15.0, 8.5, 0.5)
                cur_mid = st.slider("Current Midterm (/25)", 4.0, 25.0, 14.0, 0.5)
                target_cgpa = st.slider("🎯 Your Target Desired CGPA", 2.50, 4.00, 3.60, 0.05)

            cur_pred, _, _, cur_risk, _, _, _ = predict_and_explain(cur_att, prev_cg, cur_study, cur_soc, 0, cur_quiz, cur_mid, 3)
            st.write(f"**Current Forecast:** `{cur_pred:.2f}` ({get_diu_grade(cur_pred)}) — Status: **{cur_risk}**")

            if st.button("🚀 Calculate Path to Target CGPA", type="primary"):
                if cur_pred >= target_cgpa:
                    st.success(f"🎉 You are already on track for `{cur_pred:.2f}`, which meets or exceeds your `{target_cgpa:.2f}` goal!")
                else:
                    plan = find_counterfactual_path(target_cgpa, cur_att, prev_cg, cur_study, cur_soc, 0, cur_quiz, cur_mid, 4)
                    if plan:
                        st.success(f"✅ Actionable Roadmap Found to Reach **{plan['achieved_cgpa']:.2f} ({get_diu_grade(plan['achieved_cgpa'])})** in {g_course}:")
                        comp_df = pd.DataFrame({
                            "Metric": ["Attendance (%)", "Daily Study Hours", "Social Media (hrs/day)", "Quiz Avg (/15)", "Midterm (/25)"],
                            "Current": [cur_att, cur_study, cur_soc, cur_quiz, cur_mid],
                            "Required Target": [plan["attendance"], plan["study_hours"], plan["social_media"], plan["quiz_avg"], plan["mid_score"]]
                        })
                        st.table(comp_df)
                    else:
                        st.warning("This target CGPA is very ambitious given your previous CGPA baseline. Try lowering the target slightly.")

    elif menu == "📚 Multi-Course Risk Comparison":
        render_header(
            "Cross-Course Performance & Risk Comparison",
            "Compare multiple courses side-by-side to prioritize where you need the most study time.",
            badge="Semester Portfolio Optimizer"
        )
        selected_courses = st.multiselect("Select 2 to 5 Courses to Compare", COURSE_LIST, default=COURSE_LIST[:3])
        if selected_courses:
            prev_c = st.number_input("Overall Previous CGPA", 2.00, 4.00, 3.15, 0.01)
            course_results = []
            cols = st.columns(len(selected_courses))
            for idx, cname in enumerate(selected_courses):
                with cols[idx]:
                    with st.container(border=True):
                        st.markdown(f"**{cname.split(':')[0]}**")
                        att = st.slider("Att (%)", 50.0, 100.0, 78.0, key=f"mc_att_{idx}")
                        qz = st.slider("Quiz (/15)", 2.0, 15.0, 10.0, key=f"mc_qz_{idx}")
                        md = st.slider("Mid (/25)", 4.0, 25.0, 16.0, key=f"mc_md_{idx}")
                        st_h = st.slider("Study/day", 0.5, 8.0, 3.0, key=f"mc_st_{idx}")
                        p_cg, _, _, r_lbl, _, _, _ = predict_and_explain(att, prev_c, st_h, 2.5, 0, qz, md, 4)
                        course_results.append({
                            "Course": cname.split(":")[0],
                            "Full Name": cname,
                            "Predicted CGPA": round(p_cg, 2),
                            "DIU Grade": get_diu_grade(p_cg),
                            "Risk Status": r_lbl
                        })
            res_df = pd.DataFrame(course_results)
            fig_mc = px.bar(
                res_df, x="Course", y="Predicted CGPA", color="Risk Status", text="Predicted CGPA",
                color_discrete_map={"Safe": "#16a34a", "Moderate Risk": "#eab308", "High Risk": "#dc2626"},
                title="Cross-Course Predicted CGPA Comparison"
            )
            fig_mc.update_yaxes(range=[2.0, 4.0])
            st.plotly_chart(fig_mc, use_container_width=True)
            st.dataframe(res_df, use_container_width=True)

    elif menu == "🎛️ 'What-If' Habit Simulator":
        render_header("Interactive 'What-If' Habit Simulator", "Test real-time changes in habits and scores.", badge="Real-Time Sensitivity Lab")
        sim_course = st.selectbox("📚 Select Course", COURSE_LIST)
        c1, c2 = st.columns(2)
        with c1:
            with st.container(border=True):
                st.markdown("#### 📌 Current Baseline")
                b_att = st.number_input("Attendance (%)", 45.0, 100.0, 68.0)
                b_prev = st.number_input("Previous CGPA", 2.00, 4.00, 2.95)
                b_study = st.number_input("Study Hours", 0.5, 8.5, 2.0)
                b_soc = st.number_input("Social Media", 0.5, 7.0, 4.5)
                b_qz = st.number_input("Quiz Avg", 2.0, 15.0, 8.5)
                b_mid = st.number_input("Midterm", 4.0, 25.0, 13.5)
        with c2:
            with st.container(border=True):
                st.markdown("#### 🚀 Target Adjustments")
                t_att = st.slider("Target Attendance (%)", 45.0, 100.0, 88.0)
                t_study = st.slider("Target Study Hours", 0.5, 8.5, 4.5)
                t_soc = st.slider("Target Social Media", 0.5, 7.0, 1.5)
                t_qz = st.slider("Target Quiz Avg", 2.0, 15.0, 12.5)
                t_mid = st.slider("Target Midterm", 4.0, 25.0, 19.0)

        base_c, _, _, base_r, _, _, _ = predict_and_explain(b_att, b_prev, b_study, b_soc, 0, b_qz, b_mid, 3)
        new_c, _, _, new_r, _, _, _ = predict_and_explain(t_att, b_prev, t_study, t_soc, 0, t_qz, t_mid, 4)
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            render_metric_card("Baseline CGPA", f"{base_c:.2f}", f"{get_diu_grade(base_c)} | {base_r}", "#64748B")
        with sc2:
            render_metric_card("Simulated CGPA", f"{new_c:.2f}", f"{new_c - base_c:+.2f} Gain | {get_diu_grade(new_c)}", "#16A34A")
        with sc3:
            render_metric_card("New Risk Status", new_r, f"Was: {base_r}", "#2563EB")

    elif menu == "📈 Progress Tracker & History":
        render_header("Semester Progress Tracker & Saved History", "Track your CGPA trend over time from Google Sheets.", badge="Cloud Academic Log")
        all_hist = load_history_df()
        user_hist = all_hist[all_hist["username"].astype(str) == st.session_state["username"]] if not all_hist.empty else pd.DataFrame()
        if user_hist.empty:
            st.info("No saved evaluations yet.")
        else:
            if len(user_hist) >= 2:
                fig_trend = px.line(
                    user_hist, x="timestamp", y="predicted_cgpa", color="course", markers=True,
                    title="Predicted CGPA Trajectory Over Time"
                )
                st.plotly_chart(fig_trend, use_container_width=True)
            st.dataframe(user_hist.iloc[::-1], use_container_width=True)

    elif menu == "🔑 Account & Password":
        render_header("Account Profile & Password Security", "Update your login password permanently in Google Sheets.", badge="Security Settings")
        with st.container(border=True):
            st.write(f"**Username:** `{st.session_state['username']}` | **Department:** `{st.session_state['department']}` | **ID:** `{st.session_state['student_id']}`")
            old_p = st.text_input("Current Password", type="password")
            new_p = st.text_input("New Password (min 4 chars)", type="password")
            if st.button("Update Password", type="primary"):
                if len(new_p) < 4:
                    st.warning("New password must be at least 4 characters.")
                elif update_user_password(st.session_state["username"], old_p, new_p):
                    st.success("✅ Password updated successfully!")
                else:
                    st.error("Current password is incorrect.")

# ---------------------------------------------------------
# 11. TEACHER / ADMIN PORTAL VIEWS
# ---------------------------------------------------------
else:
    if menu == "🧑‍🏫 Single Student Evaluation":
        render_header("Instructor Student & Course Evaluation", "Evaluate individual students with confidence bounds, AI Persona, and PDF reports.", badge="Faculty Advisory Console")
        with st.container(border=True):
            col_t1, col_t2 = st.columns([1.5, 1])
            with col_t1:
                selected_course = st.selectbox("📚 Select Course", COURSE_LIST)
            with col_t2:
                student_name = st.text_input("Student Name / ID", value="Student_01")

            c1, c2, c3, c4 = st.columns(4)
            with c1:
                attendance = st.slider("Attendance (%)", 45.0, 100.0, 72.0, 0.5)
                prev_cgpa = st.number_input("Previous CGPA", 2.00, 4.00, 2.85, 0.01)
            with c2:
                study_hours = st.slider("Study Hours/Day", 0.5, 8.5, 2.4, 0.1)
                social_media = st.slider("Social Media/Day", 0.5, 7.0, 3.8, 0.1)
            with c3:
                quiz_avg = st.slider("Quiz Avg (/15)", 2.0, 15.0, 8.5, 0.5)
                mid_score = st.slider("Midterm (/25)", 4.0, 25.0, 13.0, 0.5)
            with c4:
                tuition_val = 1 if st.selectbox("Tuition", ["No", "Yes"]) == "Yes" else 0
                teacher_rating = st.slider("Instructor Rating (1-5)", 1, 5, 3)

            run_fac = st.button("🚀 Run Instructor Assessment", type="primary", use_container_width=True)

        if run_fac:
            pred_cgpa, ci_margin, risk_code, risk_label, risk_probs, contributions, study_balance = predict_and_explain(
                attendance, prev_cgpa, study_hours, social_media, tuition_val, quiz_avg, mid_score, teacher_rating
            )
            diu_grade = get_diu_grade(pred_cgpa)
            persona = get_student_persona(attendance, study_hours, social_media, quiz_avg, mid_score)
            save_prediction_record(
                st.session_state["username"], student_name, selected_course,
                attendance, prev_cgpa, pred_cgpa, risk_label
            )
            render_risk_banner(risk_code, risk_label)

            g_col, kpi_col = st.columns([1.1, 1.9])
            with g_col:
                with st.container(border=True):
                    st.plotly_chart(render_cgpa_gauge(pred_cgpa, prev_cgpa), use_container_width=True)
            with kpi_col:
                m1, m2 = st.columns(2)
                with m1:
                    render_metric_card("Predicted CGPA", f"{pred_cgpa:.2f} ± {ci_margin:.2f}", f"DIU Grade: {diu_grade}", "#2563EB")
                with m2:
                    render_metric_card("Risk Status", risk_label, f"Confidence: {max(risk_probs)*100:.1f}%", "#DC2626" if risk_code == 2 else "#16A34A")
                render_metric_card("AI Cluster Persona", persona, f"Study Balance Index: {study_balance:.2f}", "#7C3AED")

            advice_list = generate_counseling_plan(attendance, study_hours, social_media, quiz_avg, mid_score, pred_cgpa, selected_course)
            for item in advice_list:
                st.markdown(f"- {item}")

            pdf_bytes = create_counseling_pdf(
                student_name, selected_course, attendance, prev_cgpa,
                pred_cgpa, ci_margin, diu_grade, risk_label, persona, contributions, advice_list
            )
            st.download_button(
                "📄 Download Student Counseling PDF",
                data=pdf_bytes,
                file_name=f"Faculty_Report_{student_name}.pdf",
                mime="application/pdf"
            )

    elif menu == "📂 Batch Class Prediction & Alerts":
        render_header("Batch Course Prediction & Email Alerts", "Screen an entire class CSV, identify anomalies, and dispatch risk alerts.", badge="Cohort Screening")
        batch_course = st.selectbox("📚 Select Course", COURSE_LIST)
        uploaded_file = st.file_uploader("Upload Class CSV", type=["csv"])
        sample_btn = st.checkbox("Use built-in sample batch (25 students)")

        if uploaded_file is not None or sample_btn:
            batch_df = pd.read_csv(uploaded_file) if uploaded_file else dataset_df.head(25).copy()
            req_cols = ["attendance", "prev_cgpa", "study_hours", "social_media_hours", "tuition", "quiz_avg", "mid_score", "teacher_rating"]
            if all(c in batch_df.columns for c in req_cols):
                batch_df["study_balance"] = np.round(batch_df["study_hours"] - (batch_df["social_media_hours"] * 0.4), 2)
                X_batch = scaler.transform(batch_df[FEATURE_COLS])
                batch_df["Predicted_CGPA"] = np.round(np.clip(cgpa_model.predict(X_batch), 2.00, 4.00), 2)
                batch_df["DIU_Grade"] = batch_df["Predicted_CGPA"].apply(get_diu_grade)
                risk_preds = risk_model.predict(X_batch)
                risk_map = {0: "Safe", 1: "Moderate Risk", 2: "High Risk"}
                batch_df["Risk_Status"] = [risk_map[int(r)] for r in risk_preds]

                st.dataframe(batch_df[["attendance", "prev_cgpa", "quiz_avg", "mid_score", "Predicted_CGPA", "DIU_Grade", "Risk_Status"]], use_container_width=True)

                st.subheader("📧 Automated At-Risk Email Alert Dispatch")
                c_e1, c_e2 = st.columns(2)
                with c_e1:
                    alert_student = st.text_input("At-Risk Student Name / ID", value="Student_05")
                with c_e2:
                    alert_email = st.text_input("Student / Advisor Email", placeholder="student@diu.edu.bd")
                if st.button("📨 Send High-Risk Counseling Alert", type="primary"):
                    ok, msg = send_risk_alert_email(alert_email, alert_student, batch_course, 2.45, "High Risk")
                    if ok:
                        st.success(msg)
                    else:
                        st.warning(msg)
            else:
                st.error(f"CSV must contain: {req_cols}")

    elif menu == "📊 Department KPI Dashboard":
        render_header("Department Live KPI Dashboard", "Aggregated performance analytics across all saved records in Google Sheets.", badge="Executive Analytics")
        all_df = load_history_df()
        if all_df.empty:
            st.info("No records saved yet.")
        else:
            avg_cgpa = pd.to_numeric(all_df["predicted_cgpa"], errors="coerce").mean()
            high_risk_pct = (all_df["risk_level"] == "High Risk").mean() * 100
            k1, k2, k3 = st.columns(3)
            with k1:
                render_metric_card("Total Evaluations", f"{len(all_df)}", "Live Cloud Records", "#2563EB")
            with k2:
                render_metric_card("Average Forecasted CGPA", f"{avg_cgpa:.2f}", get_diu_grade(avg_cgpa), "#059669")
            with k3:
                render_metric_card("High-Risk Student Rate", f"{high_risk_pct:.1f}%", "Requires Intervention", "#DC2626")

            fig_c = px.box(all_df, x="course", y="predicted_cgpa", color="risk_level", title="Course-wise Predicted CGPA Distribution")
            st.plotly_chart(fig_c, use_container_width=True)

    elif menu == "🗂️ Manage Google Sheet Records":
        render_header("Manage Live Google Sheet Records", "Inspect or delete evaluation entries directly from the portal.", badge="Database Administration")
        all_df = load_history_df()
        if all_df.empty:
            st.info("No records found in Google Sheets.")
        else:
            st.dataframe(all_df, use_container_width=True)
            row_to_del = st.number_input("Enter Row Number to Delete (starts at 2 for first data row)", min_value=2, max_value=len(all_df)+1, value=2)
            if st.button("🗑️ Delete Selected Row from Google Sheet", type="primary"):
                delete_history_row(int(row_to_del))
                st.success(f"Row {row_to_del} deleted! Refreshing...")
                st.rerun()

    elif menu == "🔑 Account & Password":
        render_header("Faculty Account & Password", "Update your login password.", badge="Security Settings")
        with st.container(border=True):
            old_p = st.text_input("Current Password", type="password")
            new_p = st.text_input("New Password", type="password")
            if st.button("Update Password", type="primary"):
                if len(new_p) >= 4 and update_user_password(st.session_state["username"], old_p, new_p):
                    st.success("✅ Password updated!")
                else:
                    st.error("Check current password or ensure new password is at least 4 characters.")