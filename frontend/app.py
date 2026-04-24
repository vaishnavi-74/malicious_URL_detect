from flask import Flask, render_template, request, flash, redirect, url_for, session
from backend.predict import predict_url
import sqlite3
from functools import wraps
import urllib.parse
from datetime import datetime
from pymongo import MongoClient

app = Flask(__name__)
app.secret_key = 'f2d7c6e1b4a8d5e3f1c7e9b8d3f2a7c5'
# Connect to MongoDB (adjust connection string as needed)
client = MongoClient('mongodb://localhost:27017/')
db = client['url_prediction_db']

users = {
    'admin': 'password'

}
login_history = []
url_prediction_history = [] 

# Initialize SQLite database
def init_db():
    with sqlite3.connect('history.db') as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS url_history
                        (id INTEGER PRIMARY KEY AUTOINCREMENT,
                         username TEXT NOT NULL,
                         url TEXT NOT NULL,
                         prediction TEXT,
                         timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
        conn.commit()

# Dummy prediction function
#def predict_url(url):
    #if "malware" in url or "phishing" in url or "defacement" in url:
      #  return "Malicious"
    #return "Safe"

# Login required decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            flash('Please log in first.', 'danger')
            return redirect(url_for('login'))  # Fixed: use function name
        return f(*args, **kwargs)
    return decorated_function

# Admin required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session['user'] != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))  # Fixed: use function name
        return f(*args, **kwargs)
    return decorated_function

@app.before_request
def setup():
    init_db()

# Home route - shows front page
@app.route('/')
def home():
    return render_template('front.html')

# Front page route - handles button clicks
@app.route('/front', methods=['GET', 'POST'])
def front():
    if request.method == 'POST':
        if 'start_trial' in request.form:
            return redirect(url_for('login'))  # redirect to login route

        elif 'login' in request.form:
            username = request.form.get('username')  # for admin
            email = request.form.get('email')        # for normal users
            password = request.form.get('password')

            # Admin login
            if username == 'admin' and users.get('admin') == password:
                session['user'] = 'admin'
                session['role'] = 'admin'
                flash('Admin login successful!', 'success')
                return redirect(url_for('index'))

            # User login (any email + password)
            elif email and password:
                session['user'] = email
                session['role'] = 'user'
                flash('User login successful!', 'success')

                # Log login history in MongoDB
                db.login_history.insert_one({
                    'email': email,
                    'role': 'user',
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                return redirect(url_for('index'))

            else:
                flash('Invalid credentials.', 'error')
                return redirect(url_for('login'))

    return render_template('front.html')
# Fixed: render front.html on GET

# Login route - handles login form
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')   # for admin
        email = request.form.get('email')         # for users
        password = request.form.get('password')

           # 🔹 Admin login
        if username == 'admin' and users.get('admin') == password:
            session['user'] = 'admin'
            session['role'] = 'admin'
            return redirect(url_for('index'))

        # 🔹 User login (any email + password accepted)
        elif email and password:
                session['user'] = email
                session['role'] = 'user'

            # Log login history in MongoDB
        db.login_history.insert_one({
                'email': email,
                'role': 'user',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        
        return redirect(url_for('index'))
    else:
            flash("Invalid user credentials or not a user account.", "danger")

    return render_template('login.html')


@app.route('/testadmin', methods=['GET', 'POST'],)
def testadmin():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        print(f"Admin login attempt: {username} / {password}")
        if username == 'admin' and users.get(username) == password:
            session['user'] = username
            session['role'] = 'admin'
            # Log login history
            db.login_history.insert_one({
                'username': username,
                'role': 'admin',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            return redirect(url_for('admin_dashboard'))
        else:
            flash("Invalid admin credentials.")
    return render_template('testadmin.html')

@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user' not in session or session.get('role') != 'admin':
        flash("Admin access required.")
        return redirect(url_for('testadmin'))

    # Fetch login and URL prediction history from MongoDB
    login_history = list(db.login_history.find().sort('timestamp', -1))
    url_prediction_history = list(db.url_prediction_history.find().sort('timestamp', -1))

    return render_template(
        'admin_dashboard.html',
        login_history=login_history,
        url_prediction_history=url_prediction_history
    )


@app.route('/index', methods=['GET', 'POST'])
@login_required
def index():
    prediction = None
    url = ''

    if request.method == 'POST':
        url = request.form.get('url', '').strip()

        if url:
            try:
                # Ensure URL is valid
                parsed = urllib.parse.urlparse(url)
                if not parsed.netloc:
                    # If no netloc, add http:// and parse again
                    url = 'http://' + url
                    parsed = urllib.parse.urlparse(url)
                if not parsed.netloc:
                    raise ValueError("Invalid URL format")
            except Exception as e:
                prediction = f"Error parsing URL: {e}"
            else:
                # Get prediction
                prediction = predict_url(url)

                # Save prediction history
                db.url_prediction_history.insert_one({
                    'username': session.get('user'),
                    'url': url,
                    'prediction': prediction,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

    return render_template('index.html', user=session.get('user'), prediction=prediction, url=url)

    
    return render_template('index.html', user=session.get('user'), prediction=prediction, url=url)

# Admin route
#@app.route('/testadmin')
#@admin_required
#def testadmin():
   # with sqlite3.connect('history.db') as conn:
    #    cursor = conn.cursor()
     #   cursor.execute("SELECT id, username, url, prediction, timestamp FROM url_history ORDER BY timestamp DESC")
      #  history = cursor.fetchall()
    
    #return render_template('testadmin.html', user=session.get('user'), history=history)
    # Logout route
@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('You have been logged out.', 'info')
    return redirect(url_for('front'))  # Fixed: use function name

if __name__ == '__main__':
    try:
        print("Starting Flask app...")
        app.run(debug=True)
    except Exception as e:
        print("Error starting app:", e)
