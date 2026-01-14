import streamlit as st
import pandas as pd
from datetime import date
import os
import shutil
import re 
import io 
from PIL import Image
from src.database import LifeMetricDB
from src.analytics import *

# --- 1. INITIAL SETUP ---
db = LifeMetricDB()
st.set_page_config(page_title="LifeMetric 360", layout="wide", page_icon="🧬")

if not os.path.exists("uploads"): os.makedirs("uploads")

# OCR Setup
try:
    import easyocr
    reader = easyocr.Reader(['en'], gpu=False) 
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

# --- 2. SIDEBAR ---
st.sidebar.title("🧬 LifeMetric 360")
mode = st.sidebar.radio("Select Module", ["💰 Finance", "🏃 Health AI", "🧖‍♀️ Skin Lab", "🌱 Growth"])
st.sidebar.markdown("---")
period = st.sidebar.select_slider("Analytics View", ["Weekly", "Monthly", "Yearly"], value="Monthly")

# ==========================================
# MODULE 1: FINANCE (UNCHANGED)
# ==========================================
if mode == "💰 Finance":
    st.title("Financial Manager")
    
    col1, col2 = st.columns([1,2])
    with col1:
        st.subheader("1. New Entry")
        f_date = st.date_input("Date", value=date.today())
        cats = db.get_categories() 
        f_cat = st.selectbox("Category", cats, key="f_cat_entry")
        
        bill_file = st.file_uploader("Upload Receipt", type=['png','jpg','jpeg'])
        default_amt = 0.0
        default_desc = ""
        
        if bill_file and OCR_AVAILABLE:
            with st.spinner("Scanning..."):
                try:
                    res = reader.readtext(bill_file.getvalue(), detail=0)
                    prices = re.findall(r'[\d,]+\.\d{2}', " ".join(res))
                    clean = [float(p.replace(',','')) for p in prices]
                    if clean: default_amt = max(clean)
                    default_desc = f"Bill: {bill_file.name}"
                except: pass
        
        f_amt = st.number_input("Amount (₹)", min_value=0.0, value=default_amt)
        f_desc = st.text_input("Description", value=default_desc)
        
        if st.button("💾 Save Transaction", type="primary"):
            path = None
            if bill_file:
                path = f"uploads/{date.today()}_{bill_file.name}".replace(" ", "_")
                with open(path, "wb") as f: f.write(bill_file.getbuffer())
            
            db.add_finance(f_date, f_cat, f_amt, f_desc, path)
            st.success("Saved!")
            st.rerun()

        st.markdown("---")
        st.subheader("2. Budget")
        curr = db.get_budgets()
        b_cat = st.selectbox("Budget For:", cats, key="b_sel")
        b_val = st.number_input("Limit (₹)", value=curr.get(b_cat, 0.0))
        if st.button("Update Budget"):
            db.set_budget(b_cat, b_val)
            st.success("Updated!")

    with col2:
        df = db.get_data("finance")
        if not df.empty:
            this_month = df[df['date'].dt.month == date.today().month]['amount'].sum()
            st.metric("💸 Spent This Month", f"₹{this_month:,.2f}")
            
            cat_group = df.groupby('category')['amount'].sum().reset_index()
            fig = px.bar(cat_group, x='category', y='amount', color='category', 
                         title="Expenses by Category", text_auto='.2s', template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)
            
            st.subheader("Budget Pulse")
            targets = db.get_budgets()
            curr_month = df[df['date'].dt.month == date.today().month]
            for c, limit in targets.items():
                if limit > 0:
                    spent = curr_month[curr_month['category'] == c]['amount'].sum()
                    st.write(f"**{c}**: ₹{spent:,.2f} / ₹{limit:,.2f}")
                    st.progress(min(spent/limit, 1.0))

    st.markdown("---")
    st.subheader("📝 Transaction Manager")
    view_mode = st.radio("View Mode", ["Detailed Editor", "Monthly Summary"], horizontal=True)
    edit_df = db.get_finance_editor_data()
    
    if not edit_df.empty:
        if view_mode == "Detailed Editor":
            edited_data = st.data_editor(
                edit_df,
                column_config={ "id": None, "date": st.column_config.DateColumn("Date"), "amount": st.column_config.NumberColumn("Amount (₹)", format="₹%.2f")},
                num_rows="dynamic", use_container_width=True, key="finance_editor", hide_index=True
            )
            c1, c2 = st.columns([1,4])
            if c1.button("💾 Save Changes"):
                current_ids = set(edited_data['id'].dropna())
                original_ids = set(edit_df['id'])
                for d_id in (original_ids - current_ids): db.delete_transaction(d_id)
                for index, row in edited_data.iterrows():
                    if pd.notna(row['id']): db.update_transaction(row['id'], row['date'], row['category'], row['amount'], row['description'])
                st.success("Updated!"); st.rerun()
        else:
            df_view = df.copy()
            df_view['Month'] = df_view['date'].dt.strftime('%Y-%m')
            monthly_summary = df_view.groupby('Month')['amount'].sum().reset_index().sort_values('Month', ascending=False)
            st.dataframe(monthly_summary, use_container_width=True)

    st.markdown("---")
    with st.expander("⚙️ Manage Categories"):
        c1, c2, c3 = st.columns(3)
        cats = db.get_categories()
        with c1:
            new_cat = st.text_input("New Category")
            if st.button("➕ Add"): db.add_category(new_cat); st.rerun()
        with c2:
            ren_target = st.selectbox("Rename", cats); ren_new = st.text_input("To:")
            if st.button("✏️ Rename"): db.rename_category(ren_target, ren_new); st.rerun()
        with c3:
            del_target = st.selectbox("Delete", cats)
            if st.button("🗑️ Delete"): db.delete_category(del_target); st.rerun()

    st.subheader("📂 Old Bill Vault")
    if not df.empty and 'image_path' in df.columns:
        bills_df = df[df['image_path'].notna()].sort_values('date', ascending=False)
        if not bills_df.empty:
            with st.expander("View Receipts"):
                b_cols = st.columns(3)
                for idx, row in bills_df.iterrows():
                    if os.path.exists(row['image_path']):
                        b_cols[idx%3].image(row['image_path'], caption=f"{row['date']} (₹{row['amount']})")

# ==========================================
# MODULE 2: HEALTH AI (UNCHANGED)
# ==========================================
elif mode == "🏃 Health AI":
    st.title("Daily Health & Nutrition Log")
    col1, col2 = st.columns([1,2])
    
    with col1:
        st.subheader("📝 Daily Entry Form")
        h_date = st.date_input("Date of Entry", value=date.today())
        c1, c2 = st.columns(2)
        c_min = c1.number_input("Cardio (Mins)", min_value=0, step=5)
        w_min = c2.number_input("Weights (Mins)", min_value=0, step=5)
        uploaded_files = st.file_uploader("Upload Meal Photos", type=['jpg','png'], accept_multiple_files=True)
        
        if st.button("💾 Save Complete Log", type="primary"):
            saved_paths = []; insights_list = []; total_cals = 0; healthy_count = 0; unhealthy_count = 0
            if uploaded_files:
                for i, img in enumerate(uploaded_files):
                    path = f"uploads/{h_date}_{img.name}"
                    with open(path, "wb") as f: f.write(img.getbuffer())
                    saved_paths.append(path)
                    is_h, conf, label = predict_food(path)
                    if is_h: healthy_count+=1; total_cals+=400; insights_list.append(f"Healthy ({label})")
                    else: unhealthy_count+=1; total_cals+=850; insights_list.append(f"Unhealthy ({label})")
            
            final_path_str = ";".join(saved_paths) if saved_paths else "No Image"
            final_insight_str = f"{healthy_count} Healthy | {unhealthy_count} Unhealthy" if uploaded_files else "Workout Only"
            day_is_healthy = True if healthy_count >= unhealthy_count else False
            db.add_health(h_date, c_min, w_min, total_cals, final_path_str, final_insight_str, day_is_healthy)
            st.success("Saved!"); st.rerun()

    with col2:
        df = db.get_data("health")
        if not df.empty:
            df_melt = df.melt(id_vars=['date'], value_vars=['cardio_mins', 'weights_mins'], var_name='Activity', value_name='Minutes')
            fig_activity = px.bar(df_melt, x='date', y='Minutes', color='Activity', title="Workout Minutes", barmode='group', template="plotly_dark")
            st.plotly_chart(fig_activity, use_container_width=True)

# ==========================================
# MODULE 3: SKIN LAB (REDONE - IMPROVEMENT ANALYSIS)
# ==========================================
elif mode == "🧖‍♀️ Skin Lab":
    st.title("Dermatology AI & Efficacy Lab")
    
    # Tabs for Workflow
    tab1, tab2 = st.tabs(["🔬 Log & Scan", "📊 Improvement Analytics"])
    
    with tab1:
        col1, col2 = st.columns([1,1])
        with col1:
            st.subheader("Daily Skin Log")
            s_date = st.date_input("Date", value=date.today())
            s_concern = st.text_input("Target Concern", placeholder="e.g. Acne, Dark Spots")
            s_prod = st.selectbox("Product Routine", ["None", "Salicylic Acid", "Retinol", "Benzoyl Peroxide", "Vitamin C", "Moisturizer"])
            
            s_img = st.file_uploader("Upload Face Photo (Analyze Disease)", type=['jpg', 'png'])
            
            if s_img:
                st.image(s_img, width=200)
                if st.button("🧪 Analyze & Save Log"):
                    path = f"uploads/{s_date}_{s_img.name}"
                    with open(path, "wb") as f: f.write(s_img.getbuffer())
                    
                    # 1. Analyze Disease
                    condition, conf = predict_skin_condition(path)
                    
                    # 2. Calculate Severity (0 = Best, 100 = Worst)
                    if condition == "Healthy": severity = (1.0 - conf) * 10
                    else: severity = conf * 100
                    
                    insight = f"Detected {condition} ({conf:.1%})"
                    
                    # 3. Save to DB
                    db.add_skin(s_date, severity, s_prod, path, insight, condition, s_concern)
                    
                    if condition == "Healthy": st.success(f"✅ Skin Clear! Severity: {severity:.1f}")
                    else: st.warning(f"⚠️ {condition} Detected. Severity: {severity:.1f}")
                    st.rerun()

    with tab2:
        st.subheader("Product Efficacy (4-Week Analysis)")
        df = db.get_data("skin_health")
        
        if not df.empty:
            # 1. Calculate Percentage Improvement
            # Formula: How much did severity DROP since the first time I used this product?
            improvement_df = calculate_skin_improvement(df)
            
            if not improvement_df.empty:
                # X-Axis: Products, Y-Axis: % Improvement
                st.caption("Positive % means skin got BETTER. Negative means it got WORSE.")
                
                
                fig_imp = px.bar(improvement_df, x='Product', y='Improvement %',
                                 color='Improvement %',
                                 title="Skin Improvement by Product (Start vs Now)",
                                 text_auto='.1f',
                                 color_continuous_scale="RdYlGn", # Red = Worse, Green = Better
                                 range_y=[-20, 100], # Standardize scale
                                 template="plotly_dark")
                st.plotly_chart(fig_imp, use_container_width=True)
                
                # Show raw data for transparency
                with st.expander("View Calculation Data"):
                    st.dataframe(improvement_df)
            else:
                st.info("Not enough data to calculate improvement. Log at least 2 days for a product.")
            
            # 2. Disease Timeline
            st.markdown("---")
            st.subheader("Disease & Severity Timeline")
            
            # Filter by Slider Period
            filtered_df = df.copy()
            if period == "Weekly": 
                filtered_df = df[df['date'] >= pd.to_datetime(date.today()) - pd.Timedelta(days=7)]
            elif period == "Monthly":
                filtered_df = df[df['date'] >= pd.to_datetime(date.today()) - pd.Timedelta(days=30)]
                
            if not filtered_df.empty:
                
                fig_trend = px.line(filtered_df, x='date', y='inflammation_index', 
                                    color='condition_label', markers=True,
                                    title="Severity Trend (Lower is Better)",
                                    template="plotly_dark")
                st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("Start logging to see Analytics.")

# ==========================================
# MODULE 4: GROWTH (REDONE - SENTIMENT VADER)
# ==========================================
elif mode == "🌱 Growth":
    st.title("Mood & Journal (Advanced NLP)")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.subheader("Daily Journal")
        g_date = st.date_input("Date", value=date.today())
        entry = st.text_area("How was your day?", height=150, placeholder="I felt productive today but a bit tired...")
        
        if st.button("💾 Analyze Mood"):
            # Uses VADER (More accurate)
            score, label = analyze_sentiment(entry)
            db.add_growth(g_date, entry, score, label)
            
            # Visual Feedback
            if label == "Positive": st.balloons()
            st.success(f"Mood Logged: {label} (Score: {score:.2f})")
            st.rerun()

    with col2:
        st.subheader("Mood Trends")
        df = db.get_data("growth")
        
        if not df.empty:
            # 1. Timeline Chart (Line Graph)
            # Filter by Period
            filtered_df = df.copy()
            if period == "Weekly":
                filtered_df = df[df['date'] >= pd.to_datetime(date.today()) - pd.Timedelta(days=7)]
            elif period == "Monthly":
                filtered_df = df[df['date'] >= pd.to_datetime(date.today()) - pd.Timedelta(days=30)]
            
            if not filtered_df.empty:
                st.caption("Mood Score: +1.0 (Very Happy) to -1.0 (Very Sad)")
                
                # Dynamic Line Color
                
                fig_mood = px.line(filtered_df, x='date', y='mood_score',
                                   markers=True, text='sentiment_label',
                                   title=f"Mood Fluctuations ({period})",
                                   range_y=[-1.1, 1.1], # Lock scale
                                   template="plotly_dark")
                
                # Add a zero line (Neutral)
                fig_mood.add_hline(y=0, line_dash="dot", line_color="gray", annotation_text="Neutral")
                st.plotly_chart(fig_mood, use_container_width=True)
                
            # 2. Distribution Pie Chart
            cnt = df['sentiment_label'].value_counts().reset_index()
            cnt.columns = ['Mood', 'Count']
            fig_pie = px.pie(cnt, values='Count', names='Mood', 
                             title="Overall Mood Distribution",
                             color_discrete_map={"Positive":"#00CC96", "Negative":"#EF553B", "Neutral":"#AB63FA"})
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("Write your first journal entry to see mood trends.")