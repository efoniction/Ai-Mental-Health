from flask import Flask, request, jsonify, render_template, session, redirect, url_for, flash
from google import genai
import os
import uuid
import json
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from database import get_db, init_db

load_dotenv()
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-12345')

# Initialize DB
init_db()

# Initialize Gemini
client = genai.Client(api_key=os.environ.get('GEMINI_API_KEY', ''))

# Setup a default user for prototype (Modified for auth)
def get_current_user():
    return session.get('user_id')

def log_audit(action, target_user_id=None):
    user_id = session.get('user_id')
    if user_id:
        with get_db() as conn:
            conn.execute("INSERT INTO audit_logs (id, action, userId, targetUserId) VALUES (?, ?, ?, ?)",
                         (str(uuid.uuid4()), action, user_id, target_user_id))
            conn.commit()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login_page'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(roles):
    if isinstance(roles, str):
        roles = [roles]
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] not in roles:
                flash("You do not have permission to access this page.")
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.context_processor
def inject_user():
    return {'current_user': session.get('user_name'), 'user_role': session.get('role')}

@app.context_processor
def inject_now():
    return {'now': datetime.now}

@app.route('/')
@login_required
def index():
    user_id = get_current_user()
    with get_db() as conn:
        logs = conn.execute("SELECT * FROM mood_logs WHERE userId=? ORDER BY createdAt DESC", (user_id,)).fetchall()
        msgs = conn.execute("SELECT * FROM messages WHERE userId=? ORDER BY createdAt DESC", (user_id,)).fetchall()
        
    avg_mood = 0
    chart_labels = []
    chart_data = []
    
    # Dynamic greeting
    hour = datetime.now().hour
    if hour < 12: greeting = "Good Morning"
    elif hour < 17: greeting = "Good Afternoon"
    else: greeting = "Good Evening"

    # Daily Quote
    quotes = [
        "Your mental health is a priority. Your happiness is an essential. Your self-care is a necessity.",
        "You don't have to be positive all the time. It's okay to feel sad, angry, annoyed, frustrated, scared and anxious.",
        "Self-care is how you take your power back.",
        "Growth is a process. You are doing the best you can with what you have.",
        "Be kind to your mind."
    ]
    import random
    daily_quote = random.choice(quotes)

    if logs:
        avg_mood = sum([log['moodLevel'] for log in logs]) / len(logs)
        avg_mood = round(avg_mood, 1)
        
        # Prepare data for the chart (chronological order)
        for log in reversed(logs):
            chart_labels.append(log['createdAt'][:10])
            chart_data.append(log['moodLevel'])

    # Simplified data for the template
    return render_template('index.html', logs=logs, msgs=msgs, avg_mood=avg_mood, 
                           chart_labels=json.dumps(chart_labels), 
                           chart_data=json.dumps(chart_data),
                           greeting=greeting, daily_quote=daily_quote)

@app.route('/chat', methods=['GET'])
@login_required
def chat_page():
    return render_template('chat.html')

@app.route('/mood')
@login_required
def mood_page():
    return render_template('mood.html')

@app.route('/profile')
@login_required
def profile_page():
    user_id = get_current_user()
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return render_template('profile.html', user=user)

@app.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    user_id = get_current_user()
    name = request.form.get('name')
    email = request.form.get('email')
    contact = request.form.get('contact')
    
    with get_db() as conn:
        # Check if email is already taken by someone else
        existing = conn.execute("SELECT * FROM users WHERE email=? AND id != ?", (email, user_id)).fetchone()
        if existing:
            flash("This email is already in use by another account.")
        else:
            conn.execute("UPDATE users SET name=?, email=?, contact=? WHERE id=?", (name, email, contact, user_id))
            conn.commit()
            flash("Profile updated successfully.")
            log_audit("Updated personal profile information (name/email/contact)")
    return redirect(url_for('profile_page'))

@app.route('/emergency')
def emergency_page():
    return render_template('emergency.html')

@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
            if user and check_password_hash(user['password_hash'], password):
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                session['role'] = user['role']
                return redirect(url_for('index'))
        flash("Invalid username or password.")
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register_page():
    if request.method == 'POST':
        name = request.form.get('name')
        username = request.form.get('username')
        email = request.form.get('email')
        contact = request.form.get('contact')
        password = request.form.get('password')
        role = request.form.get('role', 'user')
        
        with get_db() as conn:
            existing = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (username, email)).fetchone()
            if existing:
                flash("Username or email already registered.")
            else:
                user_id = str(uuid.uuid4())
                pw_hash = generate_password_hash(password)
                conn.execute("INSERT INTO users (id, name, username, email, contact, password_hash, role) VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (user_id, name, username, email, contact, pw_hash, role))
                conn.commit()
                flash("Registration successful. Please login.")
                return redirect(url_for('login_page'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login_page'))

@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        new_password = request.form.get('password')
        with get_db() as conn:
            user = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if user:
                pw_hash = generate_password_hash(new_password)
                conn.execute("UPDATE users SET password_hash=? WHERE email=?", (pw_hash, email))
                conn.commit()
                flash("Password updated successfully. Please login.")
                return redirect(url_for('login_page'))
            else:
                flash("Email not found.")
    return render_template('forgot_password.html')

@app.route('/admin')
@login_required
@role_required('admin')
def admin_dashboard():
    with get_db() as conn:
        users = conn.execute("SELECT * FROM users").fetchall()
        stats = {
            'total_users': len(users),
            'total_messages': conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
            'total_logs': conn.execute("SELECT COUNT(*) FROM mood_logs").fetchone()[0]
        }
    return render_template('admin_dashboard.html', users=users, stats=stats)

@app.route('/admin/user/add', methods=['POST'])
@login_required
@role_required('admin')
def admin_add_user():
    name = request.form.get('name')
    username = request.form.get('username')
    email = request.form.get('email')
    contact = request.form.get('contact')
    password = request.form.get('password')
    role = request.form.get('role', 'user')
    
    with get_db() as conn:
        existing = conn.execute("SELECT * FROM users WHERE username=? OR email=?", (username, email)).fetchone()
        if existing:
            flash("Username or email already exists.")
        else:
            user_id = str(uuid.uuid4())
            pw_hash = generate_password_hash(password)
            conn.execute("INSERT INTO users (id, name, username, email, contact, password_hash, role) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (user_id, name, username, email, contact, pw_hash, role))
            conn.commit()
            flash(f"User {name} added successfully.")
            log_audit(f"Admin added new user: {username}")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user/delete/<user_id>', methods=['POST'])
@login_required
@role_required('admin')
def admin_delete_user(user_id):
    if user_id == session.get('user_id'):
        flash("You cannot delete your own admin account.")
        return redirect(url_for('admin_dashboard'))
        
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if user:
            conn.execute("DELETE FROM users WHERE id=?", (user_id,))
            conn.execute("DELETE FROM messages WHERE userId=?", (user_id,))
            conn.execute("DELETE FROM mood_logs WHERE userId=?", (user_id,))
            conn.commit()
            flash(f"User {user['username']} deleted.")
            log_audit(f"Admin deleted user: {user['username']}")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user/reset-password', methods=['POST'])
@login_required
@role_required('admin')
def admin_reset_password():
    user_id = request.form.get('user_id')
    new_password = request.form.get('new_password')
    
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        if user:
            pw_hash = generate_password_hash(new_password)
            conn.execute("UPDATE users SET password_hash=? WHERE id=?", (pw_hash, user_id))
            conn.commit()
            flash(f"Password reset for {user['username']}.")
            log_audit(f"Admin reset password for user: {user['username']}")
        else:
            flash("User not found.")
            
    return redirect(url_for('admin_dashboard'))

@app.route('/professional')
@login_required
@role_required(['pro', 'admin'])
def pro_dashboard():
    with get_db() as conn:
        # Get all users, their latest mood, and count of crisis messages
        user_moods = conn.execute("""
            SELECT u.id, u.name, u.email, m.moodLevel, m.createdAt,
            (SELECT COUNT(*) FROM messages WHERE userId = u.id AND isCrisis = 1) as crisisCount
            FROM users u 
            LEFT JOIN mood_logs m ON u.id = m.userId 
            WHERE u.role = 'user'
            GROUP BY u.id 
            ORDER BY crisisCount DESC, m.createdAt DESC
        """).fetchall()
    return render_template('pro_reports.html', user_moods=user_moods)

@app.route('/professional/user/<user_id>')
@login_required
@role_required(['pro', 'admin'])
def pro_user_detail(user_id):
    with get_db() as conn:
        user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        logs = conn.execute("SELECT * FROM mood_logs WHERE userId=? ORDER BY createdAt DESC", (user_id,)).fetchall()
        msgs = conn.execute("SELECT * FROM messages WHERE userId=? ORDER BY createdAt DESC LIMIT 20", (user_id,)).fetchall()
        
    if not user:
        flash("User not found.")
        return redirect(url_for('pro_dashboard'))
    
    log_audit(f"Viewed detailed reports for {user['name']}", user_id)
    
    # Chart data
    chart_labels = []
    chart_data = []
    for log in reversed(logs[:10]):
        chart_labels.append(log['createdAt'][:10])
        chart_data.append(log['moodLevel'])
        
    return render_template('pro_user_detail.html', 
                           target_user=user, 
                           logs=logs, 
                           msgs=msgs,
                           chart_labels=json.dumps(chart_labels),
                           chart_data=json.dumps(chart_data))

@app.route('/history')
@login_required
def history_page():
    user_id = get_current_user()
    with get_db() as conn:
        logs = conn.execute("SELECT * FROM mood_logs WHERE userId=? ORDER BY createdAt DESC", (user_id,)).fetchall()
        msgs = conn.execute("SELECT * FROM messages WHERE userId=? ORDER BY createdAt DESC LIMIT 50", (user_id,)).fetchall()
        
    msgs_formatted = []
    for m in msgs:
        md = dict(m)
        try:
            dt = datetime.strptime(md['createdAt'], '%Y-%m-%d %H:%M:%S')
            md['formatted_date'] = dt.strftime('%A, %b %d, %Y at %I:%M %p')
        except:
            md['formatted_date'] = md['createdAt']
        msgs_formatted.append(md)
        
    return render_template('history.html', logs=logs, msgs=msgs_formatted)

@app.route('/suggestions')
@login_required
def suggestions_page():
    user_id = get_current_user()
    with get_db() as conn:
        logs = conn.execute("SELECT moodLevel FROM mood_logs WHERE userId=?", (user_id,)).fetchall()
    
    avg_mood = 4.0
    if logs:
        avg_mood = round(sum([log['moodLevel'] for log in logs]) / len(logs), 1)
        
    prompt = f"""The user's average mood level is {avg_mood} out of 6 (where 1 is Angry/Sad, 4 is Neutral, and 6 is Happy). 
    Provide 3 short, highly personalized and empathetic mental health suggestions tailored to this specific mood level. 
    Each suggestion should include a small checklist of 2-3 tiny, actionable steps.
    Return ONLY a valid JSON array of objects with 'title', 'text', 'icon' (Lucide icon name), and 'checklist' (array of strings).
    Example: [{{"title": "Morning Walk", "text": "...", "icon": "sun", "checklist": ["Put on walking shoes", "Step outside for 5 mins"]}}]"""
    
    try:
        result = client.models.generate_content(model='gemini-2.5-flash', contents=prompt)
        text = result.text.replace("```json", "").replace("```", "").strip()
        suggestions = json.loads(text)
    except Exception as e:
        print(f"Suggestion error: {e}")
        suggestions = [
            {"title": "Mindful Breathing", "text": "Take 5 deep breaths to center yourself.", "icon": "wind"},
            {"title": "Hydration", "text": "Drink a glass of water to refresh your body.", "icon": "droplets"},
            {"title": "Short Walk", "text": "A 10-minute walk can boost your mood.", "icon": "map"}
        ]
        
    return render_template('suggestions.html', suggestions=suggestions, avg_mood=avg_mood)

@app.route('/api/chat', methods=['POST'])
@login_required
def chat_api():
    user_id = get_current_user()
    data = request.json
    message = data.get('message')
    if not message:
        return jsonify({'error': 'Message required'}), 400

    prompt = f"""You are "Healthcare", a highly empathetic, supportive, and intelligent mental health companion.
The user says: "{message}"

Task:
1. Provide a thoughtful, conversational response as Healthcare. It should be empathetic and helpful. Do not sound robotic. If the user asks for suggestions, advice, or tips, always format your response point-wise using bullet points (e.g. - Point 1\n- Point 2).
2. Analyze the user's message for sentiment score (-1.0 to 1.0, where -1 is very negative and 1 is very positive).
3. Determine the sentiment label ("positive", "negative", "neutral").
4. Determine the primary emotion ("happy", "sad", "angry", "anxious", "neutral").
4. Determine if this message indicates an acute mental health crisis (suicidal intent, self-harm, or immediate danger). Return true or false.

Return ONLY a valid JSON object without markdown formatting in the exact following structure:
{{
  "reply": "Your conversational response here",
  "sentimentScore": 0.0,
  "sentimentLabel": "neutral",
  "emotion": "neutral",
  "isCrisis": false
}}"""

    try:
        result = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt
        )
        text = result.text.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(text)
        
        reply = parsed.get("reply", "I'm here for you.")
        score = parsed.get("sentimentScore", 0.0)
        label = parsed.get("sentimentLabel", "neutral")
        emotion = parsed.get("emotion", "neutral")
        is_crisis = 1 if parsed.get("isCrisis", False) else 0
        
        # Save to DB
        with get_db() as conn:
            conn.execute(
                "INSERT INTO messages (id, content, sender, sentimentScore, sentimentLabel, emotion, userId, isCrisis) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), message, 'user', score, label, emotion, user_id, is_crisis)
            )
            conn.execute(
                "INSERT INTO messages (id, content, sender, userId) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), reply, 'ai', user_id)
            )
            conn.commit()

        return jsonify({
            'reply': reply,
            'emotion': emotion
        })
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        return jsonify({'error': 'Internal Server Error'}), 500

@app.route('/api/chat', methods=['DELETE'])
@login_required
def clear_chat():
    user_id = get_current_user()
    with get_db() as conn:
        conn.execute("DELETE FROM messages WHERE userId=?", (user_id,))
        conn.commit()
    return jsonify({'success': True})

@app.route('/api/mood', methods=['POST'])
@login_required
def mood_api():
    user_id = get_current_user()
    data = request.json
    level = data.get('level')
    if not level: 
        return jsonify({'error': 'Level required'}), 400
    
    with get_db() as conn:
        conn.execute(
            "INSERT INTO mood_logs (id, moodLevel, note, userId) VALUES (?, ?, ?, ?)",
            (str(uuid.uuid4()), level, data.get('note', ''), user_id)
        )
        conn.commit()
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
