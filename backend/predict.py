import joblib
import re

# Load trained model
model = joblib.load(r'F:\malicious-url\backend\malicious_url_model.pkl')


# ---- Same cleaning function used in train.py ----
def clean_url(url):
    url = url.lower()
    url = re.sub(r"http[s]?://", "", url)  # remove http/https
    url = re.sub(r"www\.", "", url)        # remove www
    url = re.sub(r"\d+", "", url)          # remove numbers
    return url

def predict_url(url: str) -> str:
    cleaned_url = clean_url(url)
    prediction = model.predict([cleaned_url])[0]
    return prediction
