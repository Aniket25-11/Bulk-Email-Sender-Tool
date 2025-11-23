# Bulk Email Sender (Flask + AWS SES + MySQL) - Starter

This repository is a beginner-friendly starter for the Bulk Email Sender project.
It includes a Flask app skeleton, SQL schema, services for SES, tracking, follow-ups, and a basic dashboard.

## Quick start (local)
1. Copy `.env.example` to `.env` and fill with your values.
2. Create and activate a Python virtual environment:
   `python -m venv venv && .\venv\Scripts\activate`
3. Install dependencies:
   `pip install -r requirements.txt`
4. Create MySQL database and run `sql/init_db.sql`
5. Initialize and run migrations:
   `set FLASK_APP=app.py`
   `flask db init`
   `flask db migrate -m "initial"`
   `flask db upgrade`
6. Run:
   `python app.py`
