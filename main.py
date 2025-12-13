# main.py - QUANTRO Backend Server (Flask)

from flask import Flask, render_template, request, redirect, url_for
import os
import json # Settings ko save/load karne ke liye simple JSON use karenge

# --- Initialization ---
# Flask app ko 'app' naam diya gaya hai
app = Flask(__name__) 
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantro_vishwa_guru_secret')

# Settings file ka naam (jismein Admin ki changes save honge)
SETTINGS_FILE = 'quantro_settings.json'

# Global settings jisko Admin Panel se manage kiya jaega
# Default values
app_settings = {
    'primary_color': '#1E90FF', # Default Blue (Figma style ke liye)
    'chat_background_image': 'default_sleek_pattern.png',
    'ads_enabled': False,
    'notification_text': 'Welcome to Quantro: Your AI Co-founder is ready!'
}

# --- 1. Settings Load Karna ---
def load_settings():
    global app_settings
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, 'r') as f:
            try:
                loaded_settings = json.load(f)
                app_settings.update(loaded_settings)
            except json.JSONDecodeError:
                print("Settings file error. Using default settings.")

# --- 2. Settings Save Karna ---
def save_settings():
    with open(SETTINGS_FILE, 'w') as f:
        json.dump(app_settings, f, indent=4)
        print("Settings successfully saved to JSON.")


# --- 3. ADMIN PANEL ROUTE ---
@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    global app_settings

    if request.method == 'POST':
        app_settings['primary_color'] = request.form.get('primary_color', app_settings['primary_color'])
        app_settings['chat_background_image'] = request.form.get('chat_background', app_settings['chat_background_image'])
        app_settings['ads_enabled'] = 'ads_enabled' in request.form 
        app_settings['notification_text'] = request.form.get('notification_text', app_settings['notification_text'])

        save_settings()

        return redirect(url_for('admin_panel'))

    return render_template('admin.html', app_settings=app_settings)

# --- 4. DEFAULT HOME ROUTE ---
@app.route('/')
def index():
    # Yeh route baad mein Personalized Intro Screen banega
    user_name = "Krishna"

    return f"""
    <h1>QUANTRO AI Backend Status</h1>
    <p>Server Chal Raha Hai.</p>
    <p>Admin Panel Check Karein: <a href="/admin">/admin</a></p>
    <p>Current Primary Color: {app_settings['primary_color']}</p>
    <p>Ads Enabled: {app_settings['ads_enabled']}</p>
    """


# --- 5. Application Run Karna ---
if __name__ == '__main__':
    load_settings()

    # Flask ko Replit mein run karna (Zaroori hosts/ports)
    print(f"QUANTRO Server started. Theme: {app_settings['primary_color']}")
    app.run(host='0.0.0.0', port=5000)
    