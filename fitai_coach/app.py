from flask import Flask, render_template, request, redirect, url_for, session, flash
import json
import os
import random

app = Flask(__name__)
app.secret_key = "fitai_secret_key_123"
DATA_FILE = 'fitness_data.json'

# --- DATA HELPERS ---
def load_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'w') as f:
            json.dump({"users": []}, f)
    with open(DATA_FILE, 'r') as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)

def get_user(name):
    data = load_data()
    return next((u for u in data['users'] if u['name'].lower() == name.lower()), None)

def update_user(user_data):
    data = load_data()
    for i, u in enumerate(data['users']):
        if u['name'].lower() == user_data['name'].lower():
            data['users'][i] = user_data
            break
    save_data(data)

def calculate_level(points):
    if points < 100: return "Beginner"
    if points < 200: return "Intermediate"
    if points < 500: return "Pro"
    return "Elite"

# --- ROUTES ---
@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['POST'])
def login():
    name = request.form.get('name').strip()
    if not name:
        flash("Please enter a name", "danger")
        return redirect(url_for('index'))
    
    user = get_user(name)
    if user:
        session['user'] = user['name']
        return redirect(url_for('dashboard'))
    else:
        return render_template('index.html', new_user=name)

@app.route('/register', methods=['POST'])
def register():
    name = request.form.get('name')
    age = int(request.form.get('age'))
    height = float(request.form.get('height'))
    weight = float(request.form.get('weight'))
    goal = request.form.get('goal')

    new_user = {
        "name": name,
        "age": age,
        "height": height,
        "weight": weight,
        "goal": goal,
        "points": 0,
        "level": "Beginner",
        "workouts": []
    }

    data = load_data()
    data['users'].append(new_user)
    save_data(data)
    
    session['user'] = name
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    if 'user' not in session: return redirect(url_for('index'))
    user = get_user(session['user'])
    
    # BMI Calculation
    bmi = round(user['weight'] / (user['height'] ** 2), 2)
    
    # Diet Logic
    goal = user['goal']
    weight = user['weight']
    if goal == "gain": calories = weight * 40
    elif goal == "lose": calories = weight * 25
    else: calories = weight * 30

    protein = round(weight * 1.8, 1)
    fats = round(weight * 0.8, 1)
    carbs = round((calories - (protein * 4) - (fats * 9)) / 4, 1)

    return render_template('dashboard.html', user=user, bmi=bmi, 
                           calories=int(calories), protein=protein, fats=fats, carbs=carbs)

@app.route('/workout', methods=['GET', 'POST'])
def workout():
    if 'user' not in session: return redirect(url_for('index'))
    user = get_user(session['user'])

    if request.method == 'POST':
        ex_name = request.form.get('exercise')
        sets = int(request.form.get('sets'))
        reps = int(request.form.get('reps'))
        weight = float(request.form.get('weight'))
        volume = sets * reps * weight

        workout_entry = {
            "exercise": ex_name,
            "sets": sets,
            "reps": reps,
            "weight": weight,
            "volume": volume
        }
        
        user['workouts'].append(workout_entry)
        user['points'] += 10
        user['level'] = calculate_level(user['points'])
        update_user(user)
        flash(f"Workout logged! +10 Points earned.", "success")
        return redirect(url_for('workout'))

    return render_template('workout.html', user=user)

@app.route('/challenge')
def challenge():
    if 'user' not in session: return redirect(url_for('index'))
    challenges = ["50 Push-ups", "100 Squats", "2km Run", "2 min Plank", "30 Burpees"]
    # Store daily challenge in session so it doesn't change on refresh
    if 'daily_challenge' not in session:
        session['daily_challenge'] = random.choice(challenges)
    return render_template('challenge.html', challenge=session['daily_challenge'])

@app.route('/complete_challenge', methods=['POST'])
def complete_challenge():
    if 'user' not in session: return redirect(url_for('index'))
    user = get_user(session['user'])
    user['points'] += 30
    user['level'] = calculate_level(user['points'])
    update_user(user)
    session.pop('daily_challenge', None) # Clear challenge
    flash("Challenge Completed! +30 Points earned.", "success")
    return redirect(url_for('progress'))

@app.route('/progress')
def progress():
    if 'user' not in session: return redirect(url_for('index'))
    user = get_user(session['user'])
    total_volume = sum(w['volume'] for w in user['workouts'])
    
    # Prepare data for Chart.js
    labels = [w['exercise'] for w in user['workouts'][-10:]] # last 10
    volumes = [w['volume'] for w in user['workouts'][-10:]]
    
    return render_template('progress.html', user=user, total_volume=total_volume, 
                           labels=labels, volumes=volumes)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)