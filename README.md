# 🧬 LifeMetric 360: Autonomous Personal Analytics Engine

**LifeMetric 360** is a full-stack personal data warehouse that aggregates Finance, Health, Biometrics, and Mental Wellness data into a centralized dashboard. It replaces isolated tracking apps with a unified *Single Source of Truth* (SSOT) to find hidden correlations in lifestyle data.

## 🚀 Features

### 1. 💰 Financial Command Center
- **Budget Enforcer:** Set monthly limits and visualize "Burn Rate" via Gauge charts.
- **Trend Analysis:** Compare Weekly vs. Monthly spending habits.
- **Transaction Logging:** Categorize expenses for granular reporting.

### 2. 🏃 Bio-Tracker (Health)
- **Activity Logging:** Track Cardio vs. Weight Training hours separately.
- **Dietary Analytics:** Monitor "Junk Food" frequency and Calorie burn.
- **Dual-View Analytics:** Toggle between Weekly performance and Monthly consistency.

### 3. 🧖‍♀️ Dermatological Lab (Computer Vision)
- **AI Skin Insight:** Stores daily skin inflammation scores and generates automated text insights (e.g., "High inflammation detected").
- **Product Correlation:** Links skin health trends to product usage over time.

### 4. 🌱 Growth Engine (NLP)
- **Sentiment Analysis:** Uses Natural Language Processing (TextBlob) to score daily journals (-1.0 to +1.0).
- **Mood Trends:** Visualizes dominant moods (Happy, Anxious, Neutral) via Pie & Bar charts.

---

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.9+
- VS Code (Recommended)

### Step 1: Clone & Environment
```bash
# Clone repository
git clone [https://github.com/yourusername/LifeMetric360.git](https://github.com/yourusername/LifeMetric360.git)
cd LifeMetric360

# Create Virtual Environment
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate