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
# @login_required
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

@app.route('/nuova', methods = ['POST', 'GET'])
def nuova():
    if request.method == 'POST':
        partecipanti = request.form['partecipanti'] or None
        data = request.form['data']
        ora = request.form['ora']
        agenzia = request.form['agenzia']
        categoria = request.form['categoria']
        titolo = request.form['titolo']
        operatore = request.form['operatore']
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO attivita(
        partecipanti, data, ora, agenzia, categoria, titolo, operatore)
        values(
        ?, ?, ?, ?, ?, ?, ?)''', (partecipanti, data, ora, agenzia, categoria, 
                                  titolo, operatore))
        conn.commit()
        conn.close()
        return redirect('/calendario')
    return render_template("nuova.html")

@app.route('/calendario')
def calendario():
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    cursor.execute('SELECT * from attivita')
    nuova = cursor.fetchall()
    conn.close()
    return render_template('calendario.html', attivita = nuova)
                    


if __name__ == '__main__':
    app.run(debug=True)