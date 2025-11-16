
# Imperial Studio - Business Management Web App (Flask)

This repository contains a professional, responsive business management web application for *Imperial Studio* (a Media Agency).
It's a starter full-stack app using **Flask (Python)** for the backend, and **HTML/CSS/JS** for the frontend.

## Features included
- Role-based authentication (management/admin, employee, client)
- Management dashboard, Employee dashboard, Client dashboard
- Bookings and booking management
- Client management, Employee management
- Project tracking (between management and employee)
- Payment records (simulated)
- Client feedback on projects
- Portfolio and Blog (simple CMS style)
- SQLite database (zero-config) using SQLAlchemy
- Templates and static assets ready for customization

## Quick start (local)
1. Create and activate a Python virtualenv
```bash
python -m venv venv
source venv/bin/activate   # on Windows use `venv\Scripts\activate`
pip install -r requirements.txt
```
2. Run the app
```bash
export FLASK_APP=app.py
export FLASK_ENV=development
flask run
```
3. Open http://127.0.0.1:5000

## Files
- `app.py` - main Flask application
- `templates/` - HTML templates
- `static/` - CSS and JS
- `instance/imperial.db` - SQLite DB (created on first run)
- `requirements.txt` - Python dependencies

This is a fully-contained starter project ready for GitHub. Customize routes, templates and styles to match Imperial Studio's branding.
