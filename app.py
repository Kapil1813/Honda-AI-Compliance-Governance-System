import streamlit as st
import pandas as pd
import os
from dotenv import load_dotenv
from openai import OpenAI
from datetime import datetime
import uuid

# -----------------------------
# LOAD ENV VARIABLES
# -----------------------------
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

if not api_key:
    st.error("❌ OPENAI_API_KEY not found")
    st.stop()

client = OpenAI(api_key=api_key)

# -----------------------------
# CONFIG
# -----------------------------
st.set_page_config(page_title="Honda Compliance Platform", layout="wide")
MODEL_NAME = "gpt-4o-mini"

# -----------------------------
# SESSION STATE
# -----------------------------
if "role" not in st.session_state:
    st.session_state.role = None
if "username" not in st.session_state:
    st.session_state.username = None
if "audit_log" not in st.session_state:
    st.session_state.audit_log = []
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())[:8]

# -----------------------------
# AUDIT LOGGER
# -----------------------------
def log_audit(action, dataset="N/A", status="SUCCESS"):
    st.session_state.audit_log.append({
        "session_id": st.session_state.session_id,
        "user": st.session_state.username,
        "role": st.session_state.role,
        "action": action,
        "dataset": dataset,
        "status": status,
        "timestamp": str(datetime.now())
    })

# -----------------------------
# AUTH
# -----------------------------
def authenticate(username, password, user_df):
    match = user_df[
        (user_df["username"] == username) &
        (user_df["password"] == password)
    ]
    return match.iloc[0].to_dict() if not match.empty else None

# -----------------------------
# LOGIN
# -----------------------------
if st.session_state.role is None:

    st.title("🔐 Honda Compliance Platform - Login")

    user_file = st.file_uploader("Upload Excel (Users Sheet)", type=["xlsx"])

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if user_file is not None:
        user_df = pd.read_excel(user_file, sheet_name="Users")

        if st.button("Login"):
            user_data = authenticate(username, password, user_df)

            if user_data:
                st.session_state.username = username
                st.session_state.role = user_data["role"]
                log_audit("LOGIN")
                st.success(f"Login successful | Role: {user_data['role']}")
                st.rerun()
            else:
                log_audit("LOGIN_FAILED", status="FAILED")
                st.error("Invalid credentials")

    st.stop()

# -----------------------------
# HEADER
# -----------------------------
st.title("🚗 Honda AI Compliance & Governance System")

st.info(f"""
User: {st.session_state.username}  
Role: {st.session_state.role}  
Session: {st.session_state.session_id}
""")

role = st.session_state.role

# -----------------------------
# FILE LOAD
# -----------------------------
file = st.file_uploader("Upload Compliance Excel File", type=["xlsx"])

if file:

    customers = pd.read_excel(file, sheet_name="Customers")
    requests = pd.read_excel(file, sheet_name="RequestLogs")
    audit_logs = pd.read_excel(file, sheet_name="AuditLogs")

    log_audit("FILE_UPLOAD", dataset=file.name)

    # -----------------------------
    # MASKING
    # -----------------------------
    view_df = customers.copy()

    if role != "admin" and "email" in view_df.columns:
        view_df["email"] = "****@masked.com"

    st.subheader("📊 Customer Data")
    st.dataframe(view_df)

    # -----------------------------
    # REQUEST LOGS
    # -----------------------------
    st.subheader("📜 Request Logs")
    st.dataframe(requests)

    # =========================================================
    # 🚀 ADVANCED PMO RISK ENGINE
    # =========================================================
    st.subheader("🧠 Compliance Risk Engine")

    risk_records = []

    for i, row in requests.iterrows():
        risk = 0
        reasons = []

        # Severity
        if row["request_type"] in ["opt_out", "delete_request"] and row["status"] == "Blocked":
            risk += 3
            reasons.append("Critical: Request blocked")

        # Sensitive Data
        if row["data_field"] in ["vin", "address"]:
            risk += 2
            reasons.append("Sensitive data")

        # Frequency
        freq = len(requests[requests["customer_id"] == row["customer_id"]])
        if freq > 2:
            risk += 2
            reasons.append("Repeated requests")

        # Regulatory
        if row["request_type"] in ["delete_request", "data_access_request"]:
            risk += 2
            reasons.append("Regulatory request")

        # Customer Profile
        cust = customers[customers["customer_id"] == row["customer_id"]]
        if not cust.empty:
            if cust.iloc[0]["account_type"] == "Basic":
                risk += 1
                reasons.append("Low-tier customer")

        risk_records.append({
            "customer_id": row["customer_id"],
            "request_id": row["request_id"],
            "risk_score": risk,
            "reasons": ", ".join(reasons)
        })

    risk_df = pd.DataFrame(risk_records)

    high_risk_df = risk_df.sort_values(by="risk_score", ascending=False).head(8)

    st.subheader("🔥 Top High-Risk Customers")
    st.dataframe(high_risk_df)

    log_audit("RISK_ANALYSIS", dataset=file.name)

    # -----------------------------
    # DASHBOARD
    # -----------------------------
    st.subheader("📊 Dashboard")

    col1, col2, col3 = st.columns(3)
    col1.metric("Customers", len(customers))
    col2.metric("Requests", len(requests))
    col3.metric("High Risk", len(high_risk_df))

    # =========================================================
    # 💬 AI ASSISTANT (PMO INTELLIGENCE)
    # =========================================================
    st.subheader("💬 PMO AI Assistant")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    user_question = st.chat_input("Ask about customers, risks, compliance...")

    if user_question:

        st.session_state.chat_history.append({"role": "user", "content": user_question})

        with st.chat_message("user"):
            st.write(user_question)

        try:
            messages = [
                {
                    "role": "system",
                    "content": """
You are a Senior PMO and Data Governance Leader.

Use REAL dataset values.

Framework:
- Severity (blocked = critical)
- Frequency (repeat requests)
- Sensitive data (vin, address)
- Regulatory (delete/access)
- Customer profile

Respond with:
1. Summary
2. High-Risk Customers (IDs)
3. Key Risks
4. Business Impact
5. Actions
"""
                },
                {
                    "role": "system",
                    "content": f"""
Customers: {customers.head(20).to_dict(orient="records")}

Requests: {requests.head(20).to_dict(orient="records")}

High Risk:
{high_risk_df.to_dict(orient="records")}
"""
                }
            ] + st.session_state.chat_history

            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages
            )

            answer = response.choices[0].message.content

        except Exception as e:
            answer = f"⚠️ AI error: {e}"

        with st.chat_message("assistant"):
            st.write(answer)

        st.session_state.chat_history.append({"role": "assistant", "content": answer})

        log_audit("AI_QUERY", dataset=file.name)

    # -----------------------------
    # AUDIT LOG
    # -----------------------------
    if role == "admin":
        st.subheader("📜 Audit Logs")
        st.dataframe(pd.DataFrame(st.session_state.audit_log))

else:
    st.info("Upload Excel file to begin")