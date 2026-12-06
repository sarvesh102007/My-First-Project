from flask import Flask, render_template, request, redirect, url_for, flash, session
from datetime import datetime
import json
import os

app = Flask(__name__)
app.secret_key = 'digital_wallet_secret_key'

DATA_FILE = 'users_db.json'

# Load user storage from JSON file
def load_users():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, 'r') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}

# Save user storage to JSON file
def save_users(users):
    with open(DATA_FILE, 'w') as f:
        json.dump(users, f, indent=4)

@app.route('/')
def index():
    user_id = session.get('user_id')
    users = load_users()
    current_user = users.get(user_id) if user_id else None
    return render_template('index.html', current_user=current_user)

@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name', '').strip()
    user_id = request.form.get('user_id', '').strip()
    password = request.form.get('password', '').strip()
    try:
        initial_balance = float(request.form.get('initial_balance', 0))
    except ValueError:
        initial_balance = 0.0

    if not name or not user_id or not password:
        flash('All fields are required.', 'danger')
        return redirect(url_for('index'))

    users = load_users()
    if user_id in users:
        flash('User ID already exists! Please choose another.', 'danger')
        return redirect(url_for('index'))

    users[user_id] = {
        'id': user_id,
        'name': name,
        'password': password,
        'balance': initial_balance,
        'transactions': [
            {
                'id': f'TX{int(datetime.now().timestamp())}',
                'type': 'CREDIT',
                'description': 'Initial Opening Balance',
                'amount': initial_balance,
                'category': 'Income',
                'date': datetime.now().strftime('%d/%m/%Y, %I:%M %p')
            }
        ]
    }

    save_users(users)
    flash('Registration successful! Please login.', 'success')
    return redirect(url_for('index'))

@app.route('/login', methods=['POST'])
def login():
    user_id = request.form.get('user_id', '').strip()
    password = request.form.get('password', '').strip()

    users = load_users()
    user = users.get(user_id)

    if not user or user['password'] != password:
        flash('Invalid User ID or Password!', 'danger')
        return redirect(url_for('index'))

    session['user_id'] = user_id
    flash(f"Welcome back, {user['name']}!", 'success')
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/add_transaction', methods=['POST'])
def add_transaction():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    tx_type = request.form.get('tx_type')
    description = request.form.get('description', '').strip()
    category = request.form.get('category')
    try:
        amount = float(request.form.get('amount', 0))
    except ValueError:
        amount = 0.0

    if amount <= 0:
        flash('Amount must be greater than zero.', 'danger')
        return redirect(url_for('index'))

    users = load_users()
    user = users.get(user_id)

    if tx_type == 'DEBIT' and amount > user['balance']:
        flash('Insufficient wallet balance!', 'danger')
        return redirect(url_for('index'))

    # Update Balance
    if tx_type == 'CREDIT':
        user['balance'] += amount
    else:
        user['balance'] -= amount

    # Record Transaction
    user['transactions'].append({
        'id': f'TX{int(datetime.now().timestamp())}',
        'type': tx_type,
        'description': description,
        'amount': amount,
        'category': category,
        'date': datetime.now().strftime('%d/%m/%Y, %I:%M %p')
    })

    save_users(users)
    flash('Transaction added successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/add_money', methods=['POST'])
def add_money():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    source = request.form.get('source')
    try:
        amount = float(request.form.get('amount', 0))
    except ValueError:
        amount = 0.0

    if amount <= 0:
        flash('Invalid amount.', 'danger')
        return redirect(url_for('index'))

    users = load_users()
    user = users.get(user_id)

    user['balance'] += amount
    user['transactions'].append({
        'id': f'TX{int(datetime.now().timestamp())}',
        'type': 'CREDIT',
        'description': f'Added via {source}',
        'amount': amount,
        'category': 'Income',
        'date': datetime.now().strftime('%d/%m/%Y, %I:%M %p')
    })

    save_users(users)
    flash(f'Added ₹{amount:.2f} to your wallet!', 'success')
    return redirect(url_for('index'))

@app.route('/clear_history', methods=['POST'])
def clear_history():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('index'))

    users = load_users()
    if user_id in users:
        users[user_id]['transactions'] = []
        save_users(users)
        flash('Transaction history cleared.', 'success')

    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000)