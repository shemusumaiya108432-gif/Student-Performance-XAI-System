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

# ---------------------------------------------------------
# 1. Page Configuration & Custom Styling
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
        .main-header {
            background: linear-gradient(135deg, #1E3A5F 0%, #2C5282 100%);
            padding: 1.5rem 2rem;
            border-radius: 12px;
            color: white;
            margin-bottom: 1.5rem;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
        }
        .main-header h1 { margin: 0; font-size: 1.8rem; font-weight: 700; color: #FFFFFF; }
        .main-header p { margin: 0.3rem 0 0 0; font-size: 0.95rem; color: #E2E8F0; }
        .metric-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 5px solid #1E3A5F;
            border-radius: 10px;
            padding: 1rem 1.2rem;
            box-shadow: 0 2px 6px rgba(0,0,0,0.04);
            margin-bottom: 0.8rem;
        }
        .metric-title { font-size: 0.82rem; color: #64748B; font-weight: 600; text-transform: uppercase; }
        .metric-value { font-size: 1.5rem; font-weight: 700; color: #0F172A; margin: 0.2rem 0; }
        .metric-sub { font-size: 0.82rem; color: #475569; }
        </style>
    """, unsafe_allow_html=True)

def render_header(title, subtitle):
    st.markdown(f"""
        <div class="main-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
    """, unsafe_allow_html=True)

def render_metric_card(title, value, subtitle=""):
    st.markdown(f"""
        <div class="metric-card">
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

apply_custom_css()

# ---------------------------------------------------------
# 2. Google Sheets Persistent Database Engine
# ---------------------------------------------------------
SHEET_ID =  "1nFshtS81ABik4ub6c8LN10DeSUvZ_7qZonoSOrPaKaQ"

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
        users_ws.append_row(["username", "password", "role", "department", "student_id"])

    if "history" in existing_sheets:
        history_ws = existing_sheets["history"]
    else:
        history_ws = sh.add_worksheet(title="history", rows=2000, cols=10)
        history_ws.append_row([
            "username", "student_name", "course", "attendance",
            "prev_cgpa", "predicted_cgpa", "risk_level", "timestamp"
        ])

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
    records = users_ws.get_all_records()
    hashed_pw = hash_password(password)
    for row in records:
        if str(row.get("username", "")).strip() == username and str(row.get("password", "")).strip() == hashed_pw:
            return True, str(row.get("role", "Student")).strip(), str(row.get("department", "CSE")).strip(), str(row.get("student_id", "N/A")).strip()
    return False, None, None, None

def update_user_password(username, old_password, new_password):
    users_ws, _ = get_worksheets()
    records = users_ws.get_all_records()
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
    records = history_ws.get_all_records()
    if not records:
        return pd.DataFrame(columns=[
            "username", "student_name", "course", "attendance",
            "prev_cgpa", "predicted_cgpa", "risk_level", "timestamp"
        ])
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
# 4. DIU Grading Scale, XAI, Counterfactual & PDF Engines
# ---------------------------------------------------------
def get_diu_grade(cgpa):
    if cgpa >= 4.00:
        return "A+ (Outstanding)"
    elif cgpa >= 3.75:
        return "A (Excellent)"
    elif cgpa >= 3.50:
        return "A- (Very Good)"
    elif cgpa >= 3.25:
        return "B+ (Good)"
    elif cgpa >= 3.00:
        return "B (Satisfactory)"
    elif cgpa >= 2.75:
        return "B- (Above Average)"
    elif cgpa >= 2.50:
        return "C+ (Average)"
    elif cgpa >= 2.25:
        return "C (Below Average)"
    elif cgpa >= 2.00:
        return "D (Pass)"
    else:
        return "F (Fail)"

def predict_and_explain(attendance, prev_cgpa, study_hours, social_media_hours, tuition, quiz_avg, mid_score, teacher_rating):
    study_balance = round(study_hours - (social_media_hours * 0.4), 2)
    input_dict = {
        "attendance": attendance,
        "prev_cgpa": prev_cgpa,
        "study_hours": study_hours,
        "social_media_hours": social_media_hours,
        "tuition": tuition,
        "quiz_avg": quiz_avg,
        "mid_score": mid_score,
        "teacher_rating": teacher_rating,
        "study_balance": study_balance
    }
    input_df = pd.DataFrame([input_dict])[FEATURE_COLS]
    scaled_input = scaler.transform(input_df)

    pred_cgpa = float(np.clip(cgpa_model.predict(scaled_input)[0], 2.00, 4.00))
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

    return pred_cgpa, risk_code, risk_label, risk_probs, contributions, study_balance

def find_counterfactual_path(target_cgpa, cur_att, prev_cgpa, cur_study, cur_social, tuition, cur_quiz, cur_mid, rating):
    """Finds minimal actionable habit/score improvements to reach target_cgpa."""
    best_plan = None
    for step in range(1, 21):
        frac = step / 20.0
        cand_att = min(100.0, round(cur_att + (95.0 - cur_att) * frac, 1)) if cur_att < 95 else cur_att
        cand_study = min(7.5, round(cur_study + (5.5 - cur_study) * frac, 1)) if cur_study < 5.5 else cur_study
        cand_social = max(1.0, round(cur_social - (cur_social - 1.5) * frac, 1)) if cur_social > 1.5 else cur_social
        cand_quiz = min(14.5, round(cur_quiz + (13.5 - cur_quiz) * frac, 1)) if cur_quiz < 13.5 else cur_quiz
        cand_mid = min(24.0, round(cur_mid + (22.0 - cur_mid) * frac, 1)) if cur_mid < 22.0 else cur_mid

        sim_cgpa, _, sim_risk, _, _, _ = predict_and_explain(
            cand_att, prev_cgpa, cand_study, cand_social, tuition, cand_quiz, cand_mid, rating
        )
        if sim_cgpa >= target_cgpa:
            best_plan = {
                "achieved_cgpa": sim_cgpa,
                "risk": sim_risk,
                "attendance": cand_att,
                "study_hours": cand_study,
                "social_media": cand_social,
                "quiz_avg": cand_quiz,
                "mid_score": cand_mid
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

def generate_weekly_routine(course, study_hours, quiz_avg, mid_score, social_media):
    target_hrs = max(3.5, round(study_hours + 1.0, 1))
    focus_area = "Quiz & Concept Revision" if quiz_avg < mid_score else "Midterm & Problem Solving"
    routine = [
        {"Day": "Saturday", "Morning / Class": "Attend Lectures + Active Note Taking", "Evening Study Block": f"1.5 hrs {course} Core Theory", "Night Review": "30 min Flashcards (No Social Media)"},
        {"Day": "Sunday", "Morning / Class": "Lab / Tutorial Practice", "Evening Study Block": f"2.0 hrs {focus_area}", "Night Review": "45 min Past CT Questions"},
        {"Day": "Monday", "Morning / Class": "Faculty Office Hour Consultation", "Evening Study Block": f"1.5 hrs {course} Coding/Math Drills", "Night Review": "30 min Summary Notes"},
        {"Day": "Tuesday", "Morning / Class": "Attend Lectures + Peer Group Study", "Evening Study Block": f"2.0 hrs Weak Topic Recovery", "Night Review": "30 min Quiz Self-Test"},
        {"Day": "Wednesday", "Morning / Class": "Assignment & Lab Report Completion", "Evening Study Block": f"1.5 hrs {course} Practice Set", "Night Review": "Limit Screen Time < 1.5 hrs"},
        {"Day": "Thursday", "Morning / Class": "Weekly Mock Assessment (Timed)", "Evening Study Block": "2.0 hrs Mistake Analysis & Review", "Night Review": "Plan Next Week Targets"},
        {"Day": "Friday", "Morning / Class": "Light Revision (1.0 hr)", "Evening Study Block": "Rest & Mental Recharge", "Night Review": "Prepare Monday Lecture Notes"}
    ]
    return pd.DataFrame(routine), target_hrs

def create_counseling_pdf(student_name, course, attendance, prev_cgpa, pred_cgpa, diu_grade, risk_label, contributions, advice_list):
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
    pdf.cell(0, 7, f"Predicted CGPA: {pred_cgpa:.2f} / 4.00  |  DIU Grade: {diu_grade}", ln=True)
    pdf.cell(0, 7, f"Risk Classification: {risk_label}", ln=True)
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
            f"Please schedule a counseling session with your course instructor this week to review your attendance, "
            f"study routine, and upcoming assessments.\n\n"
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
# 5. Session State & Authentication Portal
# ---------------------------------------------------------
for key, default in [("logged_in", False), ("username", ""), ("role", ""), ("department", "CSE"), ("student_id", "N/A")]:
    if key not in st.session_state:
        st.session_state[key] = default

if not st.session_state["logged_in"]:
    render_header(
        "🎓 Academic AI & Explainable AI (XAI) Portal",
        "Early Risk Identification, CGPA Forecasting, Counterfactual XAI & Student Counseling"
    )
    col_l, col_c, col_r = st.columns([1, 1.5, 1])
    with col_c:
        tab1, tab2 = st.tabs(["🔐 Login to Portal", "📝 Create New Account"])
        with tab1:
            u_in = st.text_input("Username", key="l_user")
            p_in = st.text_input("Password", type="password", key="l_pass")
            if st.button("Login", type="primary", use_container_width=True):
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
            if st.button("Create Account", use_container_width=True):
                if len(r_user.strip()) < 3 or len(r_pass) < 4:
                    st.warning("Username >= 3 chars and password >= 4 chars required.")
                else:
                    if register_user(r_user.strip(), r_pass, r_role, r_dept, r_sid.strip() or "N/A"):
                        st.success("✅ Account saved permanently! Switch to Login tab.")
                    else:
                        st.error("Username already exists.")
        with st.expander("ℹ️ Demo Login Credentials"):
            st.markdown("- **Teacher:** `teacher` / `password123`\n- **Student:** `student` / `password123`")
    st.stop()

# ---------------------------------------------------------
# 6. Sidebar Navigation & Account Settings
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(f"### 👤 {st.session_state['username']}")
    st.caption(f"Role: **{st.session_state['role']}** | Dept: **{st.session_state['department']}**")
    st.caption(f"ID: `{st.session_state['student_id']}`")
    st.divider()

    if st.session_state["role"] == "Student":
        menu = st.radio(
            "Student Navigation",
            [
                "🎯 Course Performance & XAI",
                "🧭 Target CGPA Goal Finder",
                "📚 Multi-Course Risk Comparison",
                "🎛️ 'What-If' Habit Simulator",
                "📈 Progress Tracker & History",
                "🔑 Account & Password"
            ]
        )
    else:
        menu = st.radio(
            "Teacher Navigation",
            [
                "🧑‍🏫 Single Student Evaluation",
                "📂 Batch Class Prediction & Alerts",
                "📊 Department & Model Analytics",
                "🗂️ Manage Google Sheet Records",
                "🔑 Account & Password"
            ]
        )

    st.divider()
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state["logged_in"] = False
        st.rerun()

# ---------------------------------------------------------
# 7. STUDENT PORTAL VIEWS
# ---------------------------------------------------------
if st.session_state["role"] == "Student":
    if menu == "🎯 Course Performance & XAI":
        render_header(
            "🎯 Course Performance, XAI & PDF Counseling",
            "Forecast your DIU grade, inspect XAI drivers, generate a study routine, and download a PDF report."
        )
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

        if st.button("🔍 Predict & Generate Full XAI Report", type="primary", use_container_width=True):
            pred_cgpa, risk_code, risk_label, risk_probs, contributions, study_balance = predict_and_explain(
                attendance, prev_cgpa, study_hours, social_media, tuition_val, quiz_avg, mid_score, teacher_rating
            )
            diu_grade = get_diu_grade(pred_cgpa)
            save_prediction_record(
                st.session_state["username"], student_display_name, selected_course,
                attendance, prev_cgpa, pred_cgpa, risk_label
            )

            render_risk_banner(risk_code, risk_label)
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                render_metric_card("Predicted CGPA", f"{pred_cgpa:.2f} / 4.00", f"DIU Grade: {diu_grade}")
            with m2:
                render_metric_card("Risk Status", risk_label, f"Confidence: {max(risk_probs)*100:.1f}%")
            with m3:
                render_metric_card("Study Balance", f"{study_balance:.2f}", "Study - 0.4×Social")
            with m4:
                render_metric_card("Attendance", f"{attendance:.1f}%", "Min Req: 75.0%")

            tab_xai, tab_routine = st.tabs(["🧠 Explainable AI (XAI) & Counseling", "📅 AI Weekly Study Routine"])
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
                    pred_cgpa, diu_grade, risk_label, contributions, advice_list
                )
                st.download_button(
                    "📄 Download Official PDF Counseling Report",
                    data=pdf_bytes,
                    file_name=f"XAI_Report_{selected_course.split(':')[0]}.pdf",
                    mime="application/pdf",
                    type="primary"
                )

            with tab_routine:
                routine_df, target_hrs = generate_weekly_routine(selected_course, study_hours, quiz_avg, mid_score, social_media)
                st.info(f"🎯 Recommended Target Study Load: **{target_hrs} hrs/day** tailored for **{selected_course}**")
                st.table(routine_df)

    elif menu == "🧭 Target CGPA Goal Finder":
        render_header(
            "🧭 Counterfactual Target CGPA Goal Finder",
            "Set your desired CGPA and let the XAI engine calculate the exact habit & exam adjustments needed."
        )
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

        cur_pred, _, cur_risk, _, _, _ = predict_and_explain(cur_att, prev_cg, cur_study, cur_soc, 0, cur_quiz, cur_mid, 3)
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
                    st.warning("This target CGPA is very ambitious given your previous CGPA baseline. Try lowering the target slightly (e.g., +0.35 above current forecast).")

    elif menu == "📚 Multi-Course Risk Comparison":
        render_header(
            "📚 Cross-Course Performance & Risk Comparison",
            "Compare multiple courses side-by-side to prioritize where you need the most study time."
        )
        selected_courses = st.multiselect("Select 2 to 5 Courses to Compare", COURSE_LIST, default=COURSE_LIST[:3])
        if selected_courses:
            prev_c = st.number_input("Overall Previous CGPA", 2.00, 4.00, 3.15, 0.01)
            course_results = []
            cols = st.columns(len(selected_courses))
            for idx, cname in enumerate(selected_courses):
                with cols[idx]:
                    st.markdown(f"**{cname.split(':')[0]}**")
                    att = st.slider("Att (%)", 50.0, 100.0, 78.0, key=f"mc_att_{idx}")
                    qz = st.slider("Quiz (/15)", 2.0, 15.0, 10.0, key=f"mc_qz_{idx}")
                    md = st.slider("Mid (/25)", 4.0, 25.0, 16.0, key=f"mc_md_{idx}")
                    st_h = st.slider("Study/day", 0.5, 8.0, 3.0, key=f"mc_st_{idx}")
                    p_cg, _, r_lbl, _, _, _ = predict_and_explain(att, prev_c, st_h, 2.5, 0, qz, md, 4)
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
        render_header("🎛️ Interactive 'What-If' Habit Simulator", "Test real-time changes in habits and scores.")
        sim_course = st.selectbox("📚 Select Course", COURSE_LIST)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("#### 📌 Baseline")
            b_att = st.number_input("Attendance (%)", 45.0, 100.0, 68.0)
            b_prev = st.number_input("Previous CGPA", 2.00, 4.00, 2.95)
            b_study = st.number_input("Study Hours", 0.5, 8.5, 2.0)
            b_soc = st.number_input("Social Media", 0.5, 7.0, 4.5)
            b_qz = st.number_input("Quiz Avg", 2.0, 15.0, 8.5)
            b_mid = st.number_input("Midterm", 4.0, 25.0, 13.5)
        with c2:
            st.markdown("#### 🚀 Target Adjustments")
            t_att = st.slider("Target Attendance (%)", 45.0, 100.0, 88.0)
            t_study = st.slider("Target Study Hours", 0.5, 8.5, 4.5)
            t_soc = st.slider("Target Social Media", 0.5, 7.0, 1.5)
            t_qz = st.slider("Target Quiz Avg", 2.0, 15.0, 12.5)
            t_mid = st.slider("Target Midterm", 4.0, 25.0, 19.0)

        base_c, _, base_r, _, _, _ = predict_and_explain(b_att, b_prev, b_study, b_soc, 0, b_qz, b_mid, 3)
        new_c, _, new_r, _, _, _ = predict_and_explain(t_att, b_prev, t_study, t_soc, 0, t_qz, t_mid, 4)
        sc1, sc2, sc3 = st.columns(3)
        with sc1:
            render_metric_card("Baseline CGPA", f"{base_c:.2f}", f"{get_diu_grade(base_c)} | {base_r}")
        with sc2:
            render_metric_card("Simulated CGPA", f"{new_c:.2f}", f"{new_c - base_c:+.2f} Gain | {get_diu_grade(new_c)}")
        with sc3:
            render_metric_card("New Risk Status", new_r, f"Was: {base_r}")

    elif menu == "📈 Progress Tracker & History":
        render_header("📈 Semester Progress Tracker & Saved History", "Track your CGPA trend over time from Google Sheets.")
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
        render_header("🔑 Account Profile & Password Security", "Update your login password permanently in Google Sheets.")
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
# 8. TEACHER / ADMIN PORTAL VIEWS
# ---------------------------------------------------------
else:
    if menu == "🧑‍🏫 Single Student Evaluation":
        render_header("🧑‍🏫 Instructor Student & Course Evaluation", "Evaluate individual students and export PDF counseling reports.")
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

        if st.button("🚀 Run Instructor Assessment", type="primary", use_container_width=True):
            pred_cgpa, risk_code, risk_label, risk_probs, contributions, study_balance = predict_and_explain(
                attendance, prev_cgpa, study_hours, social_media, tuition_val, quiz_avg, mid_score, teacher_rating
            )
            diu_grade = get_diu_grade(pred_cgpa)
            save_prediction_record(
                st.session_state["username"], student_name, selected_course,
                attendance, prev_cgpa, pred_cgpa, risk_label
            )
            render_risk_banner(risk_code, risk_label)
            m1, m2, m3 = st.columns(3)
            with m1:
                render_metric_card("Predicted CGPA", f"{pred_cgpa:.2f}", f"DIU Grade: {diu_grade}")
            with m2:
                render_metric_card("Risk Status", risk_label, f"Confidence: {max(risk_probs)*100:.1f}%")
            with m3:
                render_metric_card("Instructor Rating", f"{teacher_rating} / 5", f"Balance: {study_balance:.2f}")

            advice_list = generate_counseling_plan(attendance, study_hours, social_media, quiz_avg, mid_score, pred_cgpa, selected_course)
            for item in advice_list:
                st.markdown(f"- {item}")

            pdf_bytes = create_counseling_pdf(
                student_name, selected_course, attendance, prev_cgpa,
                pred_cgpa, diu_grade, risk_label, contributions, advice_list
            )
            st.download_button(
                "📄 Download Student Counseling PDF",
                data=pdf_bytes,
                file_name=f"Faculty_Report_{student_name}.pdf",
                mime="application/pdf"
            )

    elif menu == "📂 Batch Class Prediction & Alerts":
        render_header("📂 Batch Course Prediction & Email Alerts", "Screen an entire class CSV and dispatch automated risk alerts.")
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
                if st.button("📨 Send High-Risk Counseling Alert"):
                    ok, msg = send_risk_alert_email(alert_email, alert_student, batch_course, 2.45, "High Risk")
                    if ok:
                        st.success(msg)
                    else:
                        st.warning(msg)
            else:
                st.error(f"CSV must contain: {req_cols}")

    elif menu == "📊 Department & Model Analytics":
        render_header("📊 Department KPI Dashboard & ML Benchmark", "Aggregated performance analytics across all saved records and ML models.")
        all_df = load_history_df()
        if not all_df.empty:
            avg_cgpa = pd.to_numeric(all_df["predicted_cgpa"], errors="coerce").mean()
            high_risk_pct = (all_df["risk_level"] == "High Risk").mean() * 100
            k1, k2, k3 = st.columns(3)
            with k1:
                render_metric_card("Total Evaluations", f"{len(all_df)}", "Live Cloud Records")
            with k2:
                render_metric_card("Average Forecasted CGPA", f"{avg_cgpa:.2f}", get_diu_grade(avg_cgpa))
            with k3:
                render_metric_card("High-Risk Student Rate", f"{high_risk_pct:.1f}%", "Requires Intervention")

            fig_c = px.box(all_df, x="course", y="predicted_cgpa", color="risk_level", title="Course-wise Predicted CGPA Distribution")
            st.plotly_chart(fig_c, use_container_width=True)

        st.subheader("🤖 ML Model Evaluation Metrics")
        st.json(model_metrics)

    elif menu == "🗂️ Manage Google Sheet Records":
        render_header("🗂️ Manage Live Google Sheet Records", "Inspect or delete evaluation entries directly from the portal.")
        all_df = load_history_df()
        if all_df.empty:
            st.info("No records found in Google Sheets.")
        else:
            st.dataframe(all_df, use_container_width=True)
            row_to_del = st.number_input("Enter Row Number to Delete (starts at 2 for first data row)", min_value=2, max_value=len(all_df)+1, value=2)
            if st.button("🗑️ Delete Selected Row from Google Sheet"):
                delete_history_row(int(row_to_del))
                st.success(f"Row {row_to_del} deleted! Refreshing...")
                st.rerun()

    elif menu == "🔑 Account & Password":
        render_header("🔑 Faculty Account & Password", "Update your login password.")
        old_p = st.text_input("Current Password", type="password")
        new_p = st.text_input("New Password", type="password")
        if st.button("Update Password", type="primary"):
            if len(new_p) >= 4 and update_user_password(st.session_state["username"], old_p, new_p):
                st.success("✅ Password updated!")
            else:
                st.error("Check current password or ensure new password is at least 4 characters.")