from flask import Flask, request, jsonify
from flask_cors import CORS
import bcrypt
import jwt
import datetime
from db import execute_query

import os

app = Flask(__name__, static_folder='../frontend', static_url_path='/')
CORS(app)
app.config['SECRET_KEY'] = 'your_secret_key_here'

@app.route('/')
def home():
    return app.send_static_file('index.html')

# --- JWT Token Helper ---
def create_token(user_id, role):
    payload = {
        'user_id': user_id,
        'role': role,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }
    return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

# --- Middleware: Auth Decorator ---
def token_required(f):
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        try:
            data = jwt.decode(token.split(" ")[1], app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = data
        except Exception:
            return jsonify({'message': 'Token is invalid!'}), 401
        return f(current_user, *args, **kwargs)
    decorated.__name__ = f.__name__
    return decorated

# --- User Auth Route ---
@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json
    user = execute_query("SELECT * FROM users WHERE email = %s", (data['email'],))
    
    if user and bcrypt.checkpw(data['password'].encode('utf-8'), user['password_hash'].encode('utf-8')):
        token = create_token(user['id'], user['role'])
        return jsonify({'token': token, 'role': user['role'], 'user_id': user['id']})
    
    return jsonify({'message': 'Invalid credentials'}), 401

# --- Batch Management ---
@app.route('/api/batches', methods=['GET', 'POST'])
def manage_batches():
    if request.method == 'POST':
        data = request.json
        execute_query("INSERT INTO batches (name, start_date, end_date) VALUES (%s, %s, %s)", 
                      (data['name'], data['start_date'], data['end_date']), commit=True)
        return jsonify({'message': 'Batch created successfully'}), 201
    
    batches = execute_query("SELECT * FROM batches", fetch=True)
    return jsonify(batches or [])

# --- Technology Management ---
@app.route('/api/technologies', methods=['GET', 'POST'])
def manage_technologies():
    if request.method == 'POST':
        data = request.json
        execute_query("INSERT INTO technologies (name) VALUES (%s)", (data['name'],), commit=True)
        return jsonify({'message': 'Technology created successfully'}), 201
    
    techs = execute_query("SELECT * FROM technologies", fetch=True)
    return jsonify(techs or [])

# --- Round Configuration ---
@app.route('/api/rounds', methods=['POST'])
def configure_rounds():
    data = request.json
    # Insert or Update (MySQL specific syntax avoided for broad compatibility)
    existing = execute_query("SELECT id FROM eval_rounds WHERE batch_id = %s AND technology_id = %s", 
                             (data['batch_id'], data['technology_id']))
    if existing:
        execute_query("UPDATE eval_rounds SET num_rounds = %s WHERE id = %s", 
                      (data['num_rounds'], existing['id']), commit=True)
    else:
        execute_query("INSERT INTO eval_rounds (batch_id, technology_id, num_rounds) VALUES (%s, %s, %s)", 
                      (data['batch_id'], data['technology_id'], data['num_rounds']), commit=True)
    return jsonify({'message': 'Rounds configured successfully'})

# --- User Management (Add Admin/Evaluator) ---
@app.route('/api/users', methods=['GET', 'POST'])
def manage_users():
    if request.method == 'POST':
        data = request.json
        hashed_pw = bcrypt.hashpw(data['password'].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        result = execute_query("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)", 
                      (data['name'], data['email'], hashed_pw, data['role']), commit=True)
        if result is None:
            return jsonify({'message': 'Registration failed. User may already exist or DB is unavailable.'}), 400
        return jsonify({'message': 'User created successfully'}), 201
    
    users = execute_query("SELECT id, name, email, role FROM users", fetch=True)
    return jsonify(users or [])

# --- Participant Management ---
@app.route('/api/participants', methods=['GET', 'POST'])
def manage_participants():
    if request.method == 'POST':
        data = request.json
        execute_query("INSERT INTO participants (name, email, batch_id, technology_id) VALUES (%s, %s, %s, %s)", 
                      (data['name'], data['email'], data['batch_id'], data['technology_id']), commit=True)
        return jsonify({'message': 'Participant added successfully'}), 201
    
    participants = execute_query("""
        SELECT p.*, b.name as batch_name, t.name as tech_name 
        FROM participants p 
        LEFT JOIN batches b ON p.batch_id = b.id 
        LEFT JOIN technologies t ON p.technology_id = t.id
    """, fetch=True)
    return jsonify(participants or [])

# --- Assignments ---
@app.route('/api/assignments', methods=['GET', 'POST'])
def manage_assignments():
    if request.method == 'POST':
        data = request.json
        execute_query("INSERT INTO assignments (evaluator_id, participant_id, round_number, technology_id) VALUES (%s, %s, %s, %s)", 
                      (data['evaluator_id'], data['participant_id'], data['round_number'], data['technology_id']), commit=True)
        return jsonify({'message': 'Assignment created successfully'}), 201
    
    # GET Filtered by Evaluator (if provided)
    eval_id = request.args.get('evaluator_id')
    query = """
        SELECT a.*, p.name as participant_name, p.email as participant_email, 
               t.name as tech_name, u.name as evaluator_name
        FROM assignments a
        JOIN participants p ON a.participant_id = p.id
        JOIN technologies t ON a.technology_id = t.id
        JOIN users u ON a.evaluator_id = u.id
    """
    params = ()
    if eval_id:
        query += " WHERE a.evaluator_id = %s AND a.status = 'Pending'"
        params = (eval_id,)
    
    assignments = execute_query(query, params, fetch=True)
    return jsonify(assignments or [])

# --- Evaluations Submissions ---
@app.route('/api/evaluations', methods=['POST'])
def submit_evaluation():
    data = request.json
    execute_query("INSERT INTO evaluations (assignment_id, score, comments) VALUES (%s, %s, %s)", 
                  (data['assignment_id'], data['score'], data['comments']), commit=True)
    execute_query("UPDATE assignments SET status = 'Completed' WHERE id = %s", (data['assignment_id'],), commit=True)
    return jsonify({'message': 'Evaluation submitted successfully'}), 201

# --- Reports ---
@app.route('/api/reports/batch/<int:batch_id>', methods=['GET'])
def batch_report(batch_id):
    results = execute_query("""
        SELECT p.name as participant, t.name as technology, a.round_number, e.score, e.comments
        FROM evaluations e
        JOIN assignments a ON e.assignment_id = a.id
        JOIN participants p ON a.participant_id = p.id
        JOIN technologies t ON a.technology_id = t.id
        WHERE p.batch_id = %s
    """, (batch_id,), fetch=True)
    return jsonify(results or [])

@app.route('/api/reports/tech-avg', methods=['GET'])
def tech_avg_report():
    results = execute_query("""
        SELECT t.name as technology, a.round_number, AVG(e.score) as avg_score
        FROM evaluations e
        JOIN assignments a ON e.assignment_id = a.id
        JOIN technologies t ON a.technology_id = t.id
        GROUP BY t.name, a.round_number
    """, fetch=True)
    return jsonify(results or [])

if __name__ == '__main__':
    app.run(debug=True, port=5000)
