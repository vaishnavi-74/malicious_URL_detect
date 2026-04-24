import pandas as pd
import re
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
import joblib
import re
from urllib.parse import urlparse

# ---- URL Cleaning Function ----
def clean_url(url):
    url = url.strip().lower()

    #  Ensure scheme exists (http or https)
    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    #  Parse URL safely
    parsed = urlparse(url)

    # Remove scheme & www for ML model, keep domain + path only
    cleaned = parsed.netloc + parsed.path

    #  Further clean: remove "www.", numbers, etc.
    cleaned = re.sub(r"^www\.", "", cleaned)   # remove starting www
    cleaned = re.sub(r"\d+", "", cleaned)      # remove numbers

    return cleaned
    


#  Load Data 
def load_data(path=r'F:\malicious-url\backend\malicious_phish.csv'):
    df = pd.read_csv(path)
    df = df.rename(columns={'type': 'label'})  # ensure column name consistency
    df['url'] = df['url'].apply(clean_url)     # clean URLs
    print("Columns in CSV:", df.columns.tolist())  # Debugging
    return df['url'], df['label']

# Train Model 
def train_model():
    X, y = load_data()
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(analyzer='char', ngram_range=(3,6), max_features=20000)),
        ('clf', LogisticRegression(max_iter=2000, n_jobs=-1, solver='lbfgs'))
    ])

    pipeline.fit(X_train, y_train)
    print(f"Model accuracy: {pipeline.score(X_test, y_test):.4f}")

    joblib.dump(pipeline, r'F:\malicious-url\backend\malicious_url_model.pkl')
    print(" Model saved as malicious_url_model.pkl")

if __name__ == '__main__':
    train_model()
