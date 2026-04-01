# backend/train_model.py
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
import joblib
import os
import math

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Create synthetic dataset with enhanced features
DATASET_DIR = os.path.join(BASE_DIR, "dataset")
os.makedirs(DATASET_DIR, exist_ok=True)

csv_path = os.path.join(DATASET_DIR, "profiles.csv")

def calculate_entropy(s):
    """Calculate Shannon entropy of a string"""
    if not s:
        return 0
    prob = [float(s.count(c)) / len(s) for c in set(s)]
    return -sum(p * math.log2(p) for p in prob)

if not os.path.exists(csv_path):
    # Generate enhanced synthetic rows with better fake profile patterns
    rows = []
    for i in range(2000):
        followers = np.random.poisson(50)
        following = np.random.poisson(60)
        posts = np.random.poisson(20)
        age_days = np.random.randint(1, 2000)
        bio_len = np.random.randint(0, 200)
        username = f"user{np.random.randint(100, 999)}" + ("_bot" if np.random.random() < 0.2 else "")
        username_digits = sum(c.isdigit() for c in username)
        username_entropy = calculate_entropy(username)
        
        # Calculate follower/following ratio (handle division by zero)
        follow_ratio = followers / max(following, 1)
        
        # Avatar presence (synthetic)
        has_avatar = np.random.choice([0, 1], p=[0.3, 0.7])
        
        # Enhanced rule-based fake detection with comprehensive patterns
        is_fake = int(
            # Pattern 1: New account with very few followers
            (followers < 10 and age_days < 60) or 
            # Pattern 2: Many digits in username with low followers  
            (username_digits > 3 and followers < 30) or
            # Pattern 3: Very low engagement ratio when new
            (follow_ratio < 0.3 and age_days < 30) or
            # Pattern 4: Low entropy username without avatar (bot-like)
            (username_entropy < 2.5 and has_avatar == 0) or
            # Pattern 5: Suspicious follower/following imbalance
            (following > 50 and followers < 10 and age_days < 100) or
            # Pattern 6: Very few posts for old account (inactive/abandoned)
            (posts < 5 and age_days > 1000) or
            # Pattern 7: High following with low posts (follow-back seeker)
            (following > 40 and posts < 10 and followers < 20) or
            # Pattern 8: Generic username pattern
            (username_digits > 5 and username_entropy < 3.0) or
            # Pattern 9: CRITICAL - Extreme following count (follow bot)
            (following > 5000) or
            # Pattern 10: CRITICAL - Severe follower/following imbalance
            (follow_ratio < 0.01 and following > 100) or
            # Pattern 11: CRITICAL - Follow bot behavior
            (following > 1000 and followers < 100 and age_days < 365) or
            # Pattern 12: CRITICAL - Mass following with minimal posts
            (following > 2000 and posts < 10) or
            # Pattern 13: Empty bio with high following
            (bio_len < 5 and following > 500) or
            # Pattern 14: No avatar with extreme following
            (has_avatar == 0 and following > 1000)
        )
        
        rows.append([
            followers, following, posts, age_days, bio_len, 
            username_digits, username_entropy, follow_ratio, has_avatar, is_fake
        ])
    
    df = pd.DataFrame(rows, columns=[
        "followers", "following", "posts", "age_days", "bio_len",
        "username_digits", "username_entropy", "follow_ratio", "has_avatar", "fake"
    ])
    df.to_csv(csv_path, index=False)
else:
    df = pd.read_csv(csv_path)

# Feature columns
feature_cols = [
    "followers", "following", "posts", "age_days", "bio_len",
    "username_digits", "username_entropy", "follow_ratio", "has_avatar"
]

X = df[feature_cols]
y = df["fake"]

# Split data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train Random Forest
clf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
clf.fit(X_train, y_train)

# Evaluate
train_score = clf.score(X_train, y_train)
test_score = clf.score(X_test, y_test)
print(f"Train score: {train_score:.4f}")
print(f"Test score: {test_score:.4f}")

# Feature importance
importance_df = pd.DataFrame({
    'feature': feature_cols,
    'importance': clf.feature_importances_
}).sort_values('importance', ascending=False)

print("\nFeature Importance:")
print(importance_df)

# Get current file directory (backend/)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Save files safely
joblib.dump(clf, os.path.join(BASE_DIR, "model.pkl"))
joblib.dump(feature_cols, os.path.join(BASE_DIR, "feature_cols.pkl"))
importance_df.to_csv(os.path.join(BASE_DIR, "feature_importance.csv"), index=False)

print("\n✅ Model saved to model.pkl")
print(f"   Features: {feature_cols}")
print(f"   Test Accuracy: {test_score:.2%}")
