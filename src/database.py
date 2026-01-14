import sqlite3
import pandas as pd

class LifeMetricDB:
    def __init__(self, db_name="data/lifemetric.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.create_tables()

    def create_tables(self):
        c = self.conn.cursor()
        
        # 1. Finance
        c.execute('''CREATE TABLE IF NOT EXISTS finance
                     (date DATE, category TEXT, amount REAL, description TEXT, image_path TEXT)''')
        c.execute('''CREATE TABLE IF NOT EXISTS budget_targets
                     (category TEXT PRIMARY KEY, amount REAL)''')
        c.execute('''CREATE TABLE IF NOT EXISTS expense_categories
                     (category_name TEXT PRIMARY KEY)''')
        
        # 2. Health
        c.execute('''CREATE TABLE IF NOT EXISTS health
                     (date DATE, cardio_mins INTEGER, weights_mins INTEGER, 
                      calories_burned REAL, food_image_path TEXT, 
                      food_insight TEXT, is_healthy BOOLEAN)''')
        
        # 3. Skin Health (UPDATED: Added 'concern')
        c.execute('''CREATE TABLE IF NOT EXISTS skin_health
                     (date DATE, inflammation_index REAL, product_used TEXT, 
                      image_path TEXT, ai_insight TEXT, condition_label TEXT, concern TEXT)''')
        
        # 4. Personal Growth
        c.execute('''CREATE TABLE IF NOT EXISTS growth
                     (date DATE, entry TEXT, mood_score REAL, sentiment_label TEXT)''')
        
        self.conn.commit()
        self.init_default_categories()

    def init_default_categories(self):
        defaults = ["Groceries", "Bills", "Transport", "Rent", "Shopping", "Entertainment"]
        existing = pd.read_sql("SELECT category_name FROM expense_categories", self.conn)
        if existing.empty:
            for d in defaults:
                self.add_category(d)

    # --- Methods ---
    def add_category(self, cat_name):
        try:
            self.conn.execute("INSERT INTO expense_categories (category_name) VALUES (?)", (cat_name,))
            self.conn.commit()
            return True, "Success"
        except sqlite3.IntegrityError: return False, "Duplicate"

    def delete_category(self, cat_name):
        self.conn.execute("DELETE FROM expense_categories WHERE category_name = ?", (cat_name,))
        self.conn.commit()

    def rename_category(self, old_name, new_name):
        try:
            c = self.conn.cursor()
            c.execute("UPDATE expense_categories SET category_name = ? WHERE category_name = ?", (new_name, old_name))
            c.execute("UPDATE finance SET category = ? WHERE category = ?", (new_name, old_name))
            c.execute("UPDATE budget_targets SET category = ? WHERE category = ?", (new_name, old_name))
            self.conn.commit()
            return True
        except: return False

    def get_categories(self):
        df = pd.read_sql("SELECT category_name FROM expense_categories", self.conn)
        if df.empty: return ["Groceries", "Bills"]
        return df['category_name'].tolist()

    def get_finance_editor_data(self):
        try:
            df = pd.read_sql("SELECT rowid as id, date, category, amount, description FROM finance", self.conn)
            df['date'] = pd.to_datetime(df['date']).dt.date 
            return df
        except: return pd.DataFrame()

    def update_transaction(self, t_id, date, cat, amt, desc):
        self.conn.execute("UPDATE finance SET date=?, category=?, amount=?, description=? WHERE rowid=?", (date, cat, amt, desc, t_id))
        self.conn.commit()

    def delete_transaction(self, t_id):
        self.conn.execute("DELETE FROM finance WHERE rowid=?", (t_id,))
        self.conn.commit()

    def set_budget(self, category, amount):
        self.conn.execute("INSERT OR REPLACE INTO budget_targets (category, amount) VALUES (?,?)", (category, amount))
        self.conn.commit()

    def get_budgets(self):
        df = pd.read_sql("SELECT * FROM budget_targets", self.conn)
        if df.empty: return {}
        return dict(zip(df.category, df.amount))

    def add_finance(self, date, category, amount, desc, img_path=None):
        self.conn.execute("INSERT INTO finance VALUES (?,?,?,?,?)", (date, category, amount, desc, img_path))
        self.conn.commit()

    def add_health(self, date, cardio, weights, cal_burned, img_path, insight, is_healthy):
        self.conn.execute("INSERT INTO health VALUES (?,?,?,?,?,?,?)", (date, cardio, weights, cal_burned, img_path, insight, is_healthy))
        self.conn.commit()

    # --- UPDATED SKIN METHOD (The fix is here) ---
    def add_skin(self, date, index, product, path, insight, cond, concern):
        # Now accepts 'concern'
        self.conn.execute("INSERT INTO skin_health VALUES (?,?,?,?,?,?,?)", (date, index, product, path, insight, cond, concern))
        self.conn.commit()

    def add_growth(self, date, entry, score, label):
        self.conn.execute("INSERT INTO growth VALUES (?,?,?,?)", (date, entry, score, label))
        self.conn.commit()

    def get_data(self, table_name):
        try:
            df = pd.read_sql(f"SELECT * FROM {table_name}", self.conn)
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'])
            return df
        except: return pd.DataFrame()