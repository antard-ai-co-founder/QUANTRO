# main.py - QUANTRO AI CO-FOUNDER (FINAL WORKING CODE with Database Fix)
from flask import Flask, render_template, request, redirect, url_for, jsonify, session
import os

# Fix for OAuth in development - allows OAuth over HTTP
os.environ['OAUTHLIB_INSECURE_TRANSPORT'] = '1'

import json 
import sqlite3
import uuid 
import time 
from requests_oauthlib import OAuth2Session 
import requests

from google import genai
from google.genai.errors import APIError

# --- 1. CONFIGURATION AND SECRETS ---
SETTINGS_FILE = 'quantro_settings.json'
DB_FILE = 'quantro.db'

# Google OAuth Setup - Fetched from Replit Secrets
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", None)
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", None)
GOOGLE_DISCOVERY_URL = "https://accounts.google.com/.well-known/openid-configuration"
# **CRITICAL FIX: YOUR EXACT REDIRECT URI SET HERE**
# NOTE: This MUST MATCH the URL in your Google Cloud Console
REDIRECT_URI = "https://832431c3-6411-44e9-bf0a-ae9200191de5-00-2p3opjx16n7zg.sisko.replit.dev/auth/google/callback" 

# Default settings
app_settings = {
    "app_title": "QUANTRO AI - Vishwa Guru",
    "primary_color": "#FF6B6B", 
    "ai_model_name": "gemini-2.5-flash",
    "ai_system_prompt": "You are Vishwa Guru, the Chief AI Co-founder for QUANTRO PVT LTD. Your tone must be strategic, supportive, and highly personalized based on the user's profile and their explicitly stated business aim. Focus only on actionable business strategy and operational excellence.",
    "quantro_logo_path": "static/RVLOGO.png", 
    "default_profile_pic": "https://i.imgur.com/8N4N5E7.png" 
}

def load_settings():
    global app_settings
    try:
        with open(SETTINGS_FILE, 'r') as f:
            loaded_settings = json.load(f)
            app_settings.update(loaded_settings)
    except FileNotFoundError:
        pass 

def get_google_auth_info():
    """Fetches Google's OAuth configuration dynamically."""
    if not hasattr(get_google_auth_info, '_config'):
        try:
            response = requests.get(GOOGLE_DISCOVERY_URL)
            response.raise_for_status()
            get_google_auth_info._config = response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error fetching Google Discovery Document: {e}")
            return None
    return get_google_auth_info._config

# --- 2. DATABASE SETUP ---
def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            business_name TEXT,
            user_type TEXT, 
            business_aim TEXT, 
            profile_pic TEXT, 
            last_login TEXT
        );
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        );
    ''')
    conn.commit()
    conn.close()

def get_user_by_id(user_id):
    conn = get_db_connection()
    try:
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    except sqlite3.OperationalError:
        cursor = conn.cursor()
        # Add profile_pic column if it doesn't exist (DB migration safety)
        if 'profile_pic' not in [col[1] for col in cursor.execute('PRAGMA table_info(users)')]:
             conn.execute('ALTER TABLE users ADD COLUMN profile_pic TEXT')
             conn.commit()
        user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()

    conn.close()
    return user

def get_chat_history(user_id):
    conn = get_db_connection()
    history = conn.execute(
        'SELECT role, message FROM chats WHERE user_id = ? ORDER BY timestamp DESC LIMIT 20', (user_id,)
    ).fetchall()
    conn.close()
    return history[::-1] 

def save_message(user_id, role, message):
    conn = get_db_connection()
    conn.execute('INSERT INTO chats (user_id, role, message) VALUES (?, ?, ?)', (user_id, role, message))
    conn.commit()
    conn.close()


# --- 3. FLASK APP & GEMINI CLIENT INIT ---
app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', str(uuid.uuid4())) 

# Initialize Gemini Client
try:
    client = genai.Client()
    print("Gemini Client Initialized.")
except Exception as e:
    print(f"Error initializing Gemini Client: {e}")


def get_or_create_chat_session(user_id):
    global client 

    if 'client' not in globals() or not client: 
        try:
             client = genai.Client() 
        except:
             return None 

    try:
        history_db = get_chat_history(user_id)
        user = get_user_by_id(user_id)

        # System Instruction is personalized based on user's onboarding data
        user_info = (
            f"User Profile: Name={user['name']}, Business Name='{user['business_name']}', "
            f"Type='{user['user_type']}'. Business Aim: '{user['business_aim']}'. "
            f"Always tailor your advice considering these specifics, focusing on optimizing their day if they are a Student, or maximizing rapid growth if they are a Full-Time Founder."
        )

        system_instruction = app_settings.get('ai_system_prompt') + " " + user_info

        gemini_history = [
            {'role': row['role'], 'parts': [{'text': row['message']}]}
            for row in history_db
        ]

        model_name = app_settings.get('ai_model_name', 'gemini-2.5-flash')
        config = {"system_instruction": system_instruction}

        chat_session = client.chats.create(
            model=model_name,
            history=gemini_history,
            config=config 
        )
        return chat_session

    except Exception as e:
        print(f"Failed to create Gemini chat session: {e}")
        return None


# --- 4. GOOGLE OAUTH ROUTES (Real Implementation) ---

@app.before_request
def check_user_status():
    """Checks user login status before every request, redirecting if needed."""
    # Allow access to login/auth/static files without session check
    if request.path in ['/login', '/auth/google', '/auth/google/callback'] or request.path.startswith('/static/'):
        return

    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = get_user_by_id(session['user_id'])

    # Redirect to onboarding if profile is incomplete
    if user and (not user['business_aim'] or not user['user_type']) and request.path not in ['/onboarding', '/save_onboarding']:
        return redirect(url_for('onboarding'))

@app.route('/login')
def login():
    return render_template('login.html', app_settings=app_settings)

@app.route('/auth/google')
def google_auth():
    """Step 1: Redirect user to Google for login."""
    google_config = get_google_auth_info()
    if not google_config or not GOOGLE_CLIENT_ID:
        return jsonify({'error': 'Google authentication not configured. Check Secrets.'}), 500

    google = OAuth2Session(GOOGLE_CLIENT_ID, scope=[
        'openid', 'email', 'profile'
    ], redirect_uri=REDIRECT_URI)

    authorization_url, state = google.authorization_url(
        google_config["authorization_endpoint"]
    )

    session['oauth_state'] = state
    return redirect(authorization_url)


@app.route('/auth/google/callback')
def google_callback():
    """Step 2: Handle response from Google and get user info."""
    if 'error' in request.args:
        return f"Login failed: {request.args['error']}", 400

    if 'oauth_state' not in session or session['oauth_state'] != request.args.get('state'):
        return "Invalid state parameter", 401

    google_config = get_google_auth_info()
    if not google_config or not GOOGLE_CLIENT_SECRET:
        return "Google authentication secrets missing.", 500

    google = OAuth2Session(GOOGLE_CLIENT_ID, state=session['oauth_state'], redirect_uri=REDIRECT_URI)

    try:
        # Fetch token
        token = google.fetch_token(
            google_config["token_endpoint"],
            client_secret=GOOGLE_CLIENT_SECRET,
            authorization_response=request.url
        )

        # Fetch user info (OpenID Connect)
        user_info_response = google.get(google_config["userinfo_endpoint"])
        user_info_response.raise_for_status()
        user_info = user_info_response.json()

    except requests.exceptions.RequestException as e:
        print(f"Token or User Info Fetch Failed: {e}")
        return "Internal Server Error: Failed to retrieve user data.", 500
    finally:
        session.pop('oauth_state', None) # Clear state

    # User data extraction
    user_id = user_info['sub']
    user_email = user_info['email']
    user_name = user_info.get('name', 'User')
    user_pic = user_info.get('picture', app_settings['default_profile_pic'])

    # DB Logic
    conn = get_db_connection()

    # Corrected SELECT statement
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()

    if user is None:
        # New User: Insert and redirect to onboarding
        conn.execute('INSERT INTO users (id, name, email, profile_pic) VALUES (?, ?, ?, ?)', 
                     (user_id, user_name, user_email, user_pic))
        conn.commit()
        session['user_id'] = user_id
        conn.close()
        return redirect(url_for('onboarding')) 
    else:
        # Existing User: Update name/pic/login time
        conn.execute('UPDATE users SET name = ?, profile_pic = ?, last_login = CURRENT_TIMESTAMP WHERE id = ?', 
                     (user_name, user_pic, user_id))
        conn.commit()
        session['user_id'] = user_id
        conn.close()

        # Check if onboarding is complete
        user = get_user_by_id(user_id) 
        if not user['business_aim'] or not user['user_type']:
             return redirect(url_for('onboarding'))
        return redirect(url_for('user_app')) 

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))

@app.route('/onboarding')
def onboarding():
    user = get_user_by_id(session['user_id'])
    return render_template('onboarding.html', app_settings=app_settings, user=user)

@app.route('/save_onboarding', methods=['POST'])
def save_onboarding():
    user_id = session.get('user_id')
    user_name = request.form.get('name')
    business_name = request.form.get('business_name')
    user_type = request.form.get('user_type')
    business_aim = request.form.get('business_aim')

    if not user_id or not user_name or not business_name or not user_type or not business_aim:
        return redirect(url_for('onboarding'))

    conn = get_db_connection()
    conn.execute('UPDATE users SET name = ?, business_name = ?, user_type = ?, business_aim = ? WHERE id = ?', 
                 (user_name, business_name, user_type, business_aim, user_id))
    conn.commit()
    conn.close()

    return redirect(url_for('user_app'))


# --- 5. APPLICATION ROUTES ---
@app.route('/') 
@app.route('/app')
def user_app():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = get_user_by_id(user_id)
    if not user or not user['business_aim'] or not user['user_type']:
        return redirect(url_for('onboarding'))

    chat_history = get_chat_history(user_id) if user else []

    return render_template('user_app.html', app_settings=app_settings, user=user, chat_history=chat_history) 

@app.route('/menu')
def menu_page():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('login'))

    user = get_user_by_id(user_id)
    return render_template('menu.html', app_settings=app_settings, user=user)

@app.route('/page/<name>')
def static_page(name):
    if name in ['history', 'privacy', 'terms']:
        user_id = session.get('user_id')
        if not user_id:
            return redirect(url_for('login'))
        user = get_user_by_id(user_id)
        return render_template(f'{name}.html', app_settings=app_settings, user=user)
    return "Page Not Found", 404

@app.route('/chat_api', methods=['POST'])
def chat_api():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Authentication required'}), 401

    # Simulate typing delay for better UX (1 second)
    time.sleep(1) 

    try:
        data = request.get_json()
        user_message = data.get('message')

        if not user_message:
            return jsonify({'error': 'No message provided'}), 400

        chat = get_or_create_chat_session(user_id)
        if chat is None:
             return jsonify({'error': 'AI client initialization failed. Check API key/backend logs.'}), 503

        save_message(user_id, 'user', user_message)
        response = chat.send_message(user_message)
        save_message(user_id, 'model', response.text)

        return jsonify({'response': response.text}), 200

    except APIError as e:
        print(f"Gemini API Error: {e}")
        return jsonify({'error': 'Gemini API Error: Please check your API key and usage limits.'}), 500
    except Exception as e:
        print(f"Internal Server Error in chat_api: {e}")
        return jsonify({'error': 'An unexpected server error occurred.'}), 500


# --- 6. Application Run Karna ---
if __name__ == '__main__':
    load_settings()
    init_db() 

    host = os.environ.get('HOST', '0.0.0.0')
    port = int(os.environ.get('PORT', 5000))

    print("QUANTRO Server started. Starting Flask...")
    app.run(host=host, port=port)
    