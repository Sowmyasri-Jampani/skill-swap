# SkillSwap (Streamlit Edition – SQLite / PostgreSQL / Cloud MySQL)

Full-stack **SkillSwap – Student Skill Exchange Platform** built with **Streamlit**.
Automatically supports **3 database backends**:
1. **SQLite (`skillswap.db`)** — Zero-config default when running locally with no database installed.
2. **PostgreSQL** — For **Render PostgreSQL**, **Neon**, or **Supabase** (`database_url = "postgresql://..."`).
3. **Cloud MySQL** — For **TiDB Cloud**, **Aiven for MySQL**, or **Railway MySQL**.

## Run Locally (Zero Database Setup!)

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy to Streamlit Community Cloud (Public URL)

1. Create a free cloud database on **Neon** (`neon.tech`, PostgreSQL) or **TiDB Cloud** (`tidbcloud.com`, MySQL) or **Render Postgres**.
2. Push this folder to GitHub.
3. Deploy `streamlit_app.py` on [share.streamlit.io](https://share.streamlit.io).
4. Paste your database connection in **App Settings -> Secrets** (see `.streamlit/secrets.toml.example`).
