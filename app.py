from flask import Flask, redirect, render_template, request
from flask_login import LoginManager, UserMixin, login_user, login_required
from dotenv import load_dotenv
import os
import sqlite3

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY')

login_manager = LoginManager(app)

class User(UserMixin):
    def __init__(self, id, username):
        self.id = id
        self.username = username

@login_manager.user_loader
def load_user(user_id):
    return User(user_id, 'admin')

@app.route('/', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == 'admin' and password == '1111':
            user = User('1', username)
            login_user(user)
            return redirect('/home')
        else:
            return 'Credenziali sbagliate. <a href="/">Riprova</a>.'

    return render_template('login.html')

@app.route('/home')
@login_required
def home():
    return render_template('home.html')

db = 'mensanello.db'
def init_db():
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS attivita(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    ora TEXT NOT NULL,
    agenzia TEXT,
    categoria TEXT NOT NULL,
    titolo TEXT NOT NULL,
    partecipanti INTEGER,
    operatore TEXT
    )''')
    conn.commit()
    conn.close()

init_db()




if __name__ == '__main__':
    app.run(debug=True)