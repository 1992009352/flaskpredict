#!/bin/bash
pip install --no-cache-dir flask flask-sqlalchemy flask-jwt-extended flask-cors flask-socketio flask-login psycopg2-binary redis apscheduler werkzeug python-dotenv flask-migrate
cd /app
python run.py
