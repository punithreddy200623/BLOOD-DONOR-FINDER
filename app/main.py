from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import pandas as pd
import joblib
from datetime import datetime
from app.database import get_connection
import smtplib
from email.message import EmailMessage
import os

# ===============================
# APP
# ===============================

app = FastAPI(title="Blood Donor Finder API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===============================
# PATHS
# ===============================

MODEL_PATH = "ml/models/donor_eligibility_rf.joblib"
CSV_PATH = "ml/data/donor_dataset.csv"

# ===============================
# LOAD MODEL (KEPT AS IS)
# ===============================

model_data = joblib.load(MODEL_PATH)
model = model_data["model"]
model_columns = model_data["columns"]

# ===============================
# BLOOD COMPATIBILITY
# ===============================

BLOOD_COMPATIBILITY = {
    "O-": ["O-"],
    "O+": ["O+", "O-"],
    "A-": ["A-", "O-"],
    "A+": ["A+", "A-", "O+", "O-"],
    "B-": ["B-", "O-"],
    "B+": ["B+", "B-", "O+", "O-"],
    "AB-": ["AB-", "A-", "B-", "O-"],
    "AB+": ["AB+", "AB-", "A+", "A-", "B+", "B-", "O+", "O-"]
}

# ===============================
# SCHEMAS
# ===============================

class DonorRegister(BaseModel):
    name: str
    email: str
    phone_number: str
    blood_type: str
    age: int
    state: str
    district: str
    health_status: str
    smoker: str
    last_donate_date: str
    contact_visibility: str


class RecommendationInput(BaseModel):
    blood_type: str
    state: str
    district: str
    top_n: Optional[int] = 10


class DonationRequest(BaseModel):
    donor_id: int
    requester_name: str
    requester_contact: str


class EligibilityInput(BaseModel):
    age: int
    health_status: str
    smoker: str
    last_donate_date: str

# ===============================
# HELPERS
# ===============================

def normalize_df(df: pd.DataFrame) -> pd.DataFrame:
    df["state"] = df["state"].astype(str).str.lower().str.replace(" ", "").str.strip()
    df["district"] = df["district"].astype(str).str.lower().str.replace(" ", "").str.strip()
    df["blood_type"] = df["blood_type"].astype(str).str.upper().str.replace(" ", "").str.strip()
    df["health_status"] = df["health_status"].astype(str).str.lower().str.strip()
    df["smoker"] = df["smoker"].astype(str).str.lower().str.strip()
    return df


def calculate_score(row):
    score = 0

    if pd.notna(row["days_since_last_donation"]):
        score += min(row["days_since_last_donation"] / 10, 30)

    if row["health_status"] == "good":
        score += 20
    elif row["health_status"] == "average":
        score += 10

    if row["smoker"] == "yes":
        score -= 10

    return round(score, 2)


def send_email(to_email, subject, body):
    EMAIL_ADDRESS = "blooddonorfindersystem@gmail.com"
    EMAIL_PASSWORD = "your app password"

    msg = EmailMessage()
    msg["From"] = EMAIL_ADDRESS
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)

# ===============================
# ML ENCODING MAPS (ADDED)
# ===============================

HEALTH_MAP = {
    "good": 2,
    "average": 1,
    "poor": 0
}

SMOKER_MAP = {
    "no": 0,
    "yes": 1
}

# ===============================
# ROUTES
# ===============================

@app.get("/")
def root():
    return {"message": "Blood Donor Finder Backend Running"}

# -------------------------------
# REGISTER DONOR
# -------------------------------

@app.post("/register-donor")
def register_donor(donor: DonorRegister):
    try:
        conn = get_connection()
        cur = conn.cursor()

        sql = """
            INSERT INTO donors
            (name,email,phone_number,blood_type,age,
             state,district,health_status,smoker,
             last_donate_date,contact_visibility)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """

        values = (
            donor.name,
            donor.email,
            donor.phone_number,
            donor.blood_type,
            donor.age,
            donor.state,
            donor.district,
            donor.health_status,
            donor.smoker,
            donor.last_donate_date,
            donor.contact_visibility
        )

        cur.execute(sql, values)
        conn.commit()

        return {"message": "Donor registered", "id": cur.lastrowid}

    except Exception as e:
        return {"error": str(e)}

    finally:
        try:
            cur.close()
            conn.close()
        except:
            pass

# -------------------------------
# RECOMMEND DONORS
# -------------------------------

@app.post("/recommend-donors")
def recommend_donors(request: RecommendationInput):

    conn = get_connection()
    db_df = pd.read_sql("SELECT * FROM donors", conn)
    conn.close()

    db_df["source"] = "db"

    if os.path.exists(CSV_PATH):
        csv_df = pd.read_csv(CSV_PATH)
        csv_df["id"] = -1
        csv_df["phone_number"] = None
        csv_df["email"] = None
        csv_df["contact_visibility"] = "private"
        csv_df["source"] = "csv"
    else:
        csv_df = pd.DataFrame()

    df = pd.concat([db_df, csv_df], ignore_index=True)
    if df.empty:
        return []

    df = normalize_df(df)

    df["last_donate_date"] = pd.to_datetime(df["last_donate_date"], errors="coerce", dayfirst=True)
    df["days_since_last_donation"] = (
        datetime.today() - df["last_donate_date"]
    ).dt.days.fillna(180)

    req_state = request.state.lower().replace(" ", "")
    req_district = request.district.lower().replace(" ", "")

    df = df[
        (df["state"] == req_state) &
        (df["district"] == req_district)
    ]

    if df.empty:
        return []

    compatible = BLOOD_COMPATIBILITY.get(request.blood_type.upper(), [])
    df = df[df["blood_type"].isin(compatible)]

    if df.empty:
        return []

    df["score"] = df.apply(calculate_score, axis=1)
    df = df.sort_values("score", ascending=False).head(request.top_n)

    results = []
    for _, row in df.iterrows():
        results.append({
            "id": int(row["id"]) if row["source"] == "db" else None,
            "name": row["name"],
            "blood_type": row["blood_type"],
            "health_status": row["health_status"],
            "score": row["score"],
            "source": row["source"],
            "contact_visibility": row["contact_visibility"],
            "phone_number": row["phone_number"] if row["contact_visibility"] == "public" else None
        })

    return results

# -------------------------------
# REQUEST DONATION
# -------------------------------

@app.post("/request-donation")
def request_donation(req: DonationRequest):

    conn = get_connection()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT name,email,blood_type FROM donors WHERE id=%s", (req.donor_id,))
    donor = cur.fetchone()

    cur.close()
    conn.close()

    if not donor:
        return {"error": "Donor not found"}

    subject = "Urgent Blood Donation Request"

    body = f"""
Hello {donor['name']},

A blood donation request has been made.

Blood Group Needed: {donor['blood_type']}

Requester Name: {req.requester_name}
Requester Contact: {req.requester_contact}

Thank you for saving lives ❤️
"""

    send_email(donor["email"], subject, body)

    return {"message": "Donation request email sent"}

# ===============================
# ML PREDICTION ROUTE (FIXED)
# ===============================

@app.post("/predict-eligibility")
def predict_eligibility(data: EligibilityInput):

    health_encoded = HEALTH_MAP.get(data.health_status.lower(), 1)
    smoker_encoded = SMOKER_MAP.get(data.smoker.lower(), 0)

    last_date = pd.to_datetime(
        data.last_donate_date, errors="coerce", dayfirst=True
    )

    days_since = (
        datetime.today() - last_date
    ).days if pd.notna(last_date) else 180

    input_df = pd.DataFrame([{
        "age": data.age,
        "health_status": health_encoded,
        "smoker": smoker_encoded,
        "days_since_last_donation": days_since
    }])

    # 🔑 FIX: add missing one-hot columns as 0
    for col in model_columns:
        if col not in input_df.columns:
            input_df[col] = 0

    input_df = input_df[model_columns]

    prediction = model.predict(input_df)[0]
    probability = model.predict_proba(input_df)[0][1]

    return {
        "eligible": bool(prediction),
        "confidence": round(probability * 100, 2),
        "message": (
            "Eligible for blood donation"
            if prediction == 1
            else "Not eligible for blood donation"
        )
    }
