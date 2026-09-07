# Ilitha Cove Digital Inspection System

## Stack
- Frontend: HTML/CSS
- Backend: Python Flask
- Database: MySQL
- Photo evidence: local uploads

## Setup
1. Install Python 3.11+ and MySQL.
2. Create the database:
   `mysql -u root -p < schema.sql`
3. Copy `.env.example` to `.env` and set your MySQL password.
4. Install packages:
   `pip install -r requirements.txt`
5. Set environment variables from `.env` in your terminal, or use your IDE's environment settings.
6. Run:
   `python app.py`
7. Open:
   `http://127.0.0.1:5000`

## Important
This is a development starter. Before putting it on the public internet, add real authentication, CSRF protection, secure secret keys, stronger upload validation, HTTPS, backups, and an authenticated owner dashboard.
