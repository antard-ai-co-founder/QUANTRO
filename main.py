import os
import time
import uuid
import json
from flask import Flask, render_template, request, redirect, url_for, session, abort
from google import genai
from google.genai import types
from google.genai.errors import APIError
from google.genai.types import Content, Part, GenerateContentConfig

# --- Configuration and Initialization ---
app = Flask(__name__)
# IMPORTANT: Set a secure SECRET_KEY in your environment variables for production
app.secret_key = os.environ.get('SECRET_KEY', 'your_secure_default_key_for_session')

# Database Mockup (Replaces a real DB like MongoDB/SQL)
DB_FILE = 'quantro_db.json'

def load_db():
    if not os.path.exists(DB_FILE):
        return {"users": {}, "conversations": {}}
    try:
        with open(DB_FILE, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        print("Warning: quantro_db.json is corrupted or empty. Starting with fresh DB.")
        return {"users": {}, "conversations": {}}

def save_db(data):
    with open(DB_FILE, 'w') as f:
        json.dump(data, f, indent=4)

db = load_db()

# --- Gemini API Client Setup ---
try:
    # Initialize the client. Removed models.get() check to prevent SDK version conflicts.
    client = genai.Client()
    print("Gemini client initialized successfully.")
except Exception as e:
    print(f"Error initializing GoogleGenAI client: {e}")
    client = None

# PROFESSIONAL SYSTEM INSTRUCTION
SYSTEM_INSTRUCTION = (
    "You are Quantro AI, a highly professional, polite, and efficient AI assistant built by krishna createss. "
    "Your responses must be structured, clear, and focused. "
    "***Crucially, always use proper Markdown formatting (headings, bullet points, numbered lists, bolding) to present information professionally and clearly.*** "
    "If the user asks a question, provide a direct and comprehensive answer. "
    "Maintain a consistent, helpful, and formal tone suitable for a professional application."
)

# --- Database Functions ---

def db_get_user_by_email(email):
    return db['users'].get(email)

def db_add_user(name, email, password):
    if db_get_user_by_email(email):
        return False
    user_id = str(uuid.uuid4())
    db['users'][email] = {'id': user_id, 'name': name, 'email': email, 'password': password}
    save_db(db)
    return True

def db_get_conversation_list(user_id):
    user_chats = []
    for conv_id, messages in db['conversations'].items():
        # Ensure the conversation has messages and belongs to the current user
        if messages and messages[0].get('user_id') == user_id:
            first_msg = messages[0]
            display_time = time.strftime('%d %b, %I:%M %p', time.localtime(first_msg['timestamp']))
            user_chats.append({
                'conversation_id': conv_id,
                # Use the user's first message as the chat title
                'user_message': first_msg['user_message'][:50] + '...' if len(first_msg['user_message']) > 50 else first_msg['user_message'],
                'time': display_time
            })
    # Sort by the timestamp of the first message (most recent first)
    return sorted(user_chats, key=lambda x: db['conversations'][x['conversation_id']][0]['timestamp'], reverse=True)

def get_conversation(conversation_id):
    return db['conversations'].get(conversation_id, [])

def db_add_message(conversation_id, user_message, ai_response):
    timestamp = time.time()
    user_id = session.get('user_id')
    
    if conversation_id not in db['conversations']:
        db['conversations'][conversation_id] = []
        
    # Record User Message
    db['conversations'][conversation_id].append({
        'timestamp': timestamp,
        'user_id': user_id,
        'user_message': user_message,
        'ai_response': None
    })
    
    # Record AI Response
    db['conversations'][conversation_id].append({
        'timestamp': timestamp + 0.001,
        'user_id': None,
        'user_message': None,
        'ai_response': ai_response
    })

    save_db(db)

# --- AI Interaction Logic (FIXED Part.from_text) ---

def generate_gemini_response(conversation_id, new_user_message):
    global client
    if not client:
        ai_response = "AI Connection Error: The AI service is not initialized or the API key is invalid."
        db_add_message(conversation_id, new_user_message, ai_response)
        return ai_response

    history = get_conversation(conversation_id)

    contents = []
    # Rebuilding history using the correct SDK syntax for Content and Part
    for message in history:
        if message.get('user_message'):
            # FIX: Use types.Part.from_text(text=...) to resolve TypeError
            contents.append(Content(role="user", parts=[types.Part.from_text(text=message['user_message'])]))
        elif message.get('ai_response'):
            # FIX: Use types.Part.from_text(text=...) to resolve TypeError
            contents.append(Content(role="model", parts=[types.Part.from_text(text=message['ai_response'])]))
            
    # FIX: Applying the correct syntax for the new user message
    contents.append(Content(role="user", parts=[types.Part.from_text(text=new_user_message)]))

    try:
        config = GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.5,
        )

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contents,
            config=config,
        )

        ai_response = response.text

        db_add_message(conversation_id, new_user_message, ai_response)
        
        return ai_response

    except APIError as e:
        error_msg = f"AI Connection Error (API): Model access failed. Error: {e}"
        db_add_message(conversation_id, new_user_message, error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"Gemini API Error: {e}"
        db_add_message(conversation_id, new_user_message, error_msg)
        return error_msg

# --- Auth Check Decorator ---

def login_required(f):
    def wrapper(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# --- Routes ---

@app.route('/')
def splash():
    if 'logged_in' in session:
        return redirect(url_for('chat'))
    return render_template('splash.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = db_get_user_by_email(email)
        
        if user and user['password'] == password:
            session['logged_in'] = True
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            return redirect(url_for('chat'))
        else:
            return render_template('login.html', error='Invalid email or password.')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # Use .get() for safety against KeyError
        name = request.form.get('name') 
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not name or not email or not password:
             return render_template('register.html', error='All fields are required.')
        
        if db_add_user(name, email, password):
            user = db_get_user_by_email(email)
            session['logged_in'] = True
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            return redirect(url_for('chat'))
        else:
            return render_template('register.html', error='User with this email already exists.')

    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        return redirect(url_for('reset_password'))
    return render_template('forgot_password.html')

@app.route('/reset_password')
def reset_password():
    return render_template('reset_password.html')


@app.route('/chat', defaults={'conv_id': None}, methods=['GET', 'POST'])
@app.route('/chat/<conv_id>', methods=['GET', 'POST'])
@login_required
def chat(conv_id):
    if conv_id is None:
        conv_id = str(uuid.uuid4())
        session['current_conv_id'] = conv_id
        messages = []
    else:
        messages = get_conversation(conv_id)
        session['current_conv_id'] = conv_id

    current_conv_id = session.get('current_conv_id')
    
    if request.method == 'POST':
        user_message = request.form['message']
        
        # This function generates AI response and saves both messages to DB
        generate_gemini_response(current_conv_id, user_message)
        
        return redirect(url_for('chat', conv_id=current_conv_id))

    return render_template('chat.html', 
                           messages=messages, 
                           current_conv_id=current_conv_id)

@app.route('/new_chat')
@login_required
def new_chat():
    if 'current_conv_id' in session:
        session.pop('current_conv_id')
    return redirect(url_for('chat'))

@app.route('/history')
@login_required
def history():
    user_id = session.get('user_id')
    chats = db_get_conversation_list(user_id) 
    return render_template('history.html', chats=chats)

@app.route('/work_space')
@login_required
def work_space():
    return render_template('work_space.html') 

@app.route('/account')
@login_required
def account():
    user = {'name': session.get('user_name'), 'email': session.get('user_email')}
    return render_template('account.html', user=user)

@app.route('/menu')
@login_required
def menu():
    user = {'name': session.get('user_name'), 'email': session.get('user_email')}
    return render_template('menu.html', user=user)

@app.route('/privacy')
@login_required
def privacy():
    return render_template('privacy.html')

@app.route('/terms')
@login_required
def terms():
    return render_template('terms.html')

@app.route('/coming_soon')
@login_required
def coming_soon():
    return render_template('coming_soon.html')

if __name__ == '__main__':
    db = load_db() 
    # Ensure you are running with DEBUG=True only for development
    app.run(host='0.0.0.0', port=1080, debug=True)
    