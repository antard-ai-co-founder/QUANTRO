# main.py - QUANTRO Vishwa Guru Complete Backend Server (Flask)

from flask import Flask, render_template, request, redirect, url_for
import os
import json 
# from google import genai # Humne kaha tha ki API key last mein daalenge, isliye abhi yeh line hata di hai.

# --- Initialization ---
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantro_vishwa_guru_secret')

SETTINGS_FILE = 'quantro_settings.json'

# Global settings with professional default values
app_settings = {
    'primary_color': '#4CAF50', # Default Professional Green
    'chat_background_image': 'quantro-corporate-pattern.png',
    'ads_enabled': False,
    'ad_code': '', # New field for Ad code
    'notification_text': 'Welcome to Quantro: AI Platform is optimized for strategy.',
    # --- CORE AI SETTINGS ---
    'ai_system_prompt': 'You are Vishwa Guru, the Chief AI Co-founder for QUANTRO PVT LTD. Your tone must be strategic, concise, and executive-level professional. Use data-driven insights and structured bullet points in responses.', 
    'ai_model_name': 'gemini-2.5-flash' # Default Model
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


# --- 3. ADMIN PANEL ROUTE (Saves all settings from all tabs) ---
@app.route('/admin', methods=['GET', 'POST'])
def admin_panel():
    global app_settings

    if request.method == 'POST':
        # UI Customization
        app_settings['primary_color'] = request.form.get('primary_color', app_settings['primary_color'])
        app_settings['chat_background_image'] = request.form.get('chat_background', app_settings['chat_background_image'])

        # Core AI Configuration
        app_settings['ai_system_prompt'] = request.form.get('ai_system_prompt', app_settings['ai_system_prompt'])
        app_settings['ai_model_name'] = request.form.get('ai_model_name', app_settings['ai_model_name'])

        # Monetization & Ads
        app_settings['ads_enabled'] = 'ads_enabled' in request.form 
        app_settings['ad_code'] = request.form.get('ad_code', app_settings['ad_code'])

        # Announcements
        app_settings['notification_text'] = request.form.get('notification_text', app_settings['notification_text'])

        save_settings()

        # Redirect to the same page, preserving the hash (tab) if present
        return redirect(url_for('admin_panel') + request.url_rule.arguments.get('hash', '')) 
        # Note: We are redirecting without hash here to simplify, JS will handle view.
        return redirect(url_for('admin_panel'))


# --- 4. USER APP ROUTE (Isse Humari User App Connect Hogi) ---
@app.route('/app')
def user_app():
    # Yeh route baad mein puri chat interface banega.
    # Abhi ke liye, yeh check karta hai ki settings load hui hain ya nahi.

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Quantro User App</title>
        <style>
            body {{ background-color: #f0f0f0; font-family: sans-serif; }}
            .header {{ background-color: {app_settings['primary_color']}; color: white; padding: 20px; text-align: center; }}
            .settings-info {{ margin: 20px; padding: 15px; border: 1px solid #ccc; background-color: white; }}
        </style>
    </head>
    <body>
        <div class="header">QUANTRO AI - User Interface (Vishwa Guru is Here!)</div>
        <div class="settings-info">
            <h2>Current App Configuration (From Admin Panel)</h2>
            <p><strong>Primary Theme Color:</strong> {app_settings['primary_color']}</p>
            <p><strong>AI Personality:</strong> {app_settings['ai_system_prompt'][:100]}...</p>
            <p><strong>Ads Enabled:</strong> {app_settings['ads_enabled']}</p>
            <p><strong>Latest Announcement:</strong> {app_settings['notification_text']}</p>
            <p style="margin-top: 20px;">*Yeh data Admin Panel se dynamic load ho raha hai.</p>
        </div>
        <p style="text-align: center;"><a href="/admin">Go to Admin Panel</a></p>
    </body>
    </html>
    """
    return html_content


# --- 5. DEFAULT HOME ROUTE ---
@app.route('/')
def index():
    return f"""
    <h1>QUANTRO AI Backend Status</h1>
    <p>Server Chal Raha Hai.</p>
    <p>Admin Panel Check Karein: <a href="/admin">/admin</a></p>
    <p>User App Check Karein: <a href="/app">/app</a></p>
    <p>Current Theme Color: {app_settings['primary_color']}</p>
    """


# --- 6. Application Run Karna ---
if __name__ == '__main__':
    load_settings()

    print(f"QUANTRO Server started. Theme: {app_settings['primary_color']}")
    app.run(host='0.0.0.0', port=5000)
    