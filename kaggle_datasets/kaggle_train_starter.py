"""
=============================================================================
Kaggle Starter Notebook: Train Machine Learning Models for Nexus AI HR System
=============================================================================
Instructions:
1. Upload the 'kaggle_datasets' folder to Kaggle as a new Dataset.
2. In your Kaggle Notebook, run this code to train:
   - Model 1: Project-to-Employee Suitability Classifier (Random Forest / XGBoost)
   - Model 2: Resume Screening & Job Category Classifier (TF-IDF + Naive Bayes)
=============================================================================
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

print("================================================================")
print(" 1. TRAINING PROJECT-EMPLOYEE SUITABILITY CLASSIFIER")
print("================================================================")

# 1. Load the pre-engineered matching dataset
# (On Kaggle, path is typically: '/kaggle/input/<dataset-name>/train_project_employee_matching.csv')
df_match = pd.read_csv("train_project_employee_matching.csv")
print(f"Loaded {len(df_match)} matching pairs.")
print(df_match.head())

# Features for predicting suitability (is_suitable_label)
features = [
    "employee_years_exp",
    "employee_performance",
    "matched_skills_count",
    "skill_coverage_ratio",
    "cosine_skill_similarity"
]

X = df_match[features]
y = df_match["is_suitable_label"]

# Train/Test Split
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)

# Train Random Forest Classifier
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
print(f"\nModel Accuracy: {accuracy_score(y_test, y_pred) * 100:.2f}%")
print("\nClassification Report:")
print(classification_report(y_test, y_pred))

# Feature Importances
importances = pd.Series(clf.feature_importances_, index=features).sort_values(ascending=False)
print("\nKey Feature Importances:")
print(importances)


print("\n================================================================")
print(" 2. TRAINING RESUME SCREENING NLP TEXT CLASSIFIER")
print("================================================================")

df_nlp = pd.read_csv("train_resume_screening_nlp.csv")
print(f"Loaded {len(df_nlp)} resumes.")

# Text Classification: Predict Target Discipline based on Resume Text
X_text = df_nlp["resume_text"]
y_label = df_nlp["target_discipline"]

# Build NLP Pipeline: TF-IDF Vectorizer + Multinomial Naive Bayes
nlp_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(stop_words="english", max_features=1000)),
    ("classifier", MultinomialNB())
])

nlp_pipeline.fit(X_text, y_label)
print("\nNLP Pipeline trained successfully!")

# Test on a new unseen snippet
sample_cv = "Experienced in deep learning, neural networks, PyTorch, computer vision, and transformers."
predicted_track = nlp_pipeline.predict([sample_cv])[0]
print(f"\nTest CV: '{sample_cv}'")
print(f"Predicted Engineering Track: {predicted_track}")
