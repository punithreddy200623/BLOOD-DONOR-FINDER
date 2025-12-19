import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import joblib
from datetime import datetime

# Load dataset
df = pd.read_csv("ml/data/donor_dataset.csv")

# -------------------------------
# FEATURE ENGINEERING
# -------------------------------

# Encode health status
health_map = {
    "poor": 0,
    "average": 1,
    "good": 2
}
df["health_status"] = df["health_status"].str.lower().map(health_map)

# Encode smoker
df["smoker"] = df["smoker"].str.lower().map({"no": 0, "yes": 1})

# Convert last donation date to days since last donation
df["last_donate_date"] = pd.to_datetime(
    df["last_donate_date"], errors="coerce", dayfirst=True
)

df["days_since_last_donation"] = (
    datetime.today() - df["last_donate_date"]
).dt.days

df["days_since_last_donation"] = df["days_since_last_donation"].fillna(180)

# -------------------------------
# TARGET VARIABLE (REALISTIC)
# -------------------------------

df["eligible"] = (
    (df["health_status"] >= 1) &           # average or good
    (df["smoker"] == 0) &                  # non-smoker
    (df["days_since_last_donation"] >= 90) # at least 3 months
).astype(int)

# -------------------------------
# FINAL FEATURES
# -------------------------------

X = df[[
    "age",
    "health_status",
    "smoker",
    "days_since_last_donation"
]]

y = df["eligible"]

# -------------------------------
# TRAIN TEST SPLIT
# -------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# -------------------------------
# MODEL TRAINING
# -------------------------------

model = RandomForestClassifier(
    n_estimators=200,
    random_state=42
)

model.fit(X_train, y_train)

# -------------------------------
# EVALUATION
# -------------------------------

accuracy = accuracy_score(y_test, model.predict(X_test))
print("Model Accuracy:", accuracy)

# -------------------------------
# SAVE MODEL
# -------------------------------

joblib.dump(
    {
        "model": model,
        "columns": X.columns.tolist()
    },
    "ml/models/donor_eligibility_rf.joblib"
)

print("✅ Model retrained and saved successfully")
