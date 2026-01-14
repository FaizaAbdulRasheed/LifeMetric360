import pandas as pd
import plotly.express as px
import random
import ast
import os
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# --- SAFE MODE IMPORT ---
try:
    import tensorflow as tf
    from tensorflow.keras.preprocessing import image
    import numpy as np
    TF_AVAILABLE = True
except ImportError:
    TF_AVAILABLE = False

# Global Model Variables
model = None
skin_model = None
skin_classes = None
analyzer = SentimentIntensityAnalyzer() # Initialize VADER

# --- LOADER FUNCTIONS ---
def load_model():
    global model
    if not TF_AVAILABLE: return None
    if model is None:
        try: model = tf.keras.models.load_model("models/food_classifier.h5")
        except: return None
    return model

def load_skin_model():
    global skin_model, skin_classes
    if not TF_AVAILABLE: return None, None
    if skin_model is None:
        try:
            skin_model = tf.keras.models.load_model("models/skin_classifier.h5")
            if os.path.exists("models/skin_classes.txt"):
                with open("models/skin_classes.txt", "r") as f:
                    skin_classes = ast.literal_eval(f.read())
                    skin_classes = {v: k for k, v in skin_classes.items()}
            else:
                skin_classes = {0: "Acne", 1: "Healthy", 2: "Eczema"} 
        except: return None, None
    return skin_model, skin_classes

# --- PREDICTION FUNCTIONS ---
def predict_food(img_path):
    if TF_AVAILABLE:
        cnn = load_model()
        if cnn is not None:
            try:
                img = image.load_img(img_path, target_size=(224, 224))
                arr = image.img_to_array(img)
                arr = np.expand_dims(arr, axis=0) / 255.0
                pred = cnn.predict(arr)[0][0]
                if pred < 0.5: return True, float(1-pred), "Healthy"
                else: return False, float(pred), "Unhealthy"
            except: pass
    
    # Mock Fallback
    is_healthy = random.choice([True, False])
    return is_healthy, 0.85, "Simulated"

def predict_skin_condition(img_path):
    if TF_AVAILABLE:
        model, classes = load_skin_model()
        if model is not None:
            try:
                img = image.load_img(img_path, target_size=(224, 224))
                arr = image.img_to_array(img)
                arr = np.expand_dims(arr, axis=0) / 255.0
                preds = model.predict(arr)[0]
                best_idx = np.argmax(preds)
                confidence = float(preds[best_idx])
                label = classes.get(best_idx, "Unknown")
                return label, confidence
            except: pass

    # Mock Fallback
    return "Acne (Simulated)", 0.88

# --- NEW: VADER SENTIMENT ANALYSIS ---
def analyze_sentiment(text):
    """
    Uses VADER to get a precise compound score (-1.0 to +1.0)
    """
    scores = analyzer.polarity_scores(text)
    compound = scores['compound']
    
    if compound >= 0.05: return compound, "Positive"
    elif compound <= -0.05: return compound, "Negative"
    else: return compound, "Neutral"

# --- NEW: SKIN IMPROVEMENT CALCULATOR ---
def calculate_skin_improvement(df):
    """
    Calculates percentage improvement for each product.
    Formula: (Start Severity - Current Severity) / Start Severity
    """
    results = []
    
    # Group by product
    products = df['product_used'].unique()
    
    for prod in products:
        if prod == "None": continue
        
        # Get data for this product sorted by date
        prod_data = df[df['product_used'] == prod].sort_values('date')
        
        if len(prod_data) < 2: continue # Need at least 2 points to compare
        
        start_score = prod_data.iloc[0]['inflammation_index']
        current_score = prod_data.iloc[-1]['inflammation_index']
        
        # Avoid division by zero
        if start_score == 0: start_score = 0.1
        
        # Calculate Improvement (Positive % means skin got better)
        improvement = ((start_score - current_score) / start_score) * 100
        
        results.append({
            'Product': prod,
            'Improvement %': improvement,
            'Start Score': start_score,
            'Current Score': current_score
        })
        
    return pd.DataFrame(results)

def plot_bar(df, date_col, val_col, title, period):
    if df.empty: return None
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.set_index(date_col)
    rule_map = {'Weekly': 'W', 'Monthly': 'M', 'Yearly': 'Y'}
    rule = rule_map.get(period, 'M')
    agg = df.resample(rule)[val_col].sum().reset_index()
    return px.bar(agg, x=date_col, y=val_col, title=f"{period} {title}", template="plotly_dark")