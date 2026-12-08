from datetime import date, timedelta
from flask import Flask, abort, redirect, render_template, request
from flask_login import LoginManager, UserMixin, login_user, login_required
from dotenv import load_dotenv
import os
import sqlite3
import calendar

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

SEZIONI = {
    'colazione':'Colazione',
    'exp_mattina':'Experience mattina',
    'pranzo':'Pranzo',
    'exp_pomeriggio':'Experience / aperitivi pomeriggio',
    'cena':'Cena',
}

SEZIONI_BREVI = {
    'colazione': 'Colazione',
    'exp_mattina': 'Exp mattina',
    'pranzo': 'Pranzo',
    'exp_pomeriggio': 'Exp pomeriggio',
    'cena': 'Cena',
}

GIORNI_SETTIMANA = ['lunedì', 'martedì', 'mercoledì', 'giovedì', 'venerdì', 'sabato', 'domenica']

MESI = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno',
        'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']

def init_db():
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS attivita(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    data TEXT NOT NULL,
    sezione TEXT NOT NULL,
    ora TEXT,
    esperienza TEXT,
    nome_camera TEXT,
    adulti INTEGER,
    bambini INTEGER,
    agenzia TEXT,
    conto TEXT,
    note TEXT
    )''')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS giorni(
    data TEXT PRIMARY KEY,
    evento TEXT,
    pranzo TEXT DEFAULT 'aperto',
    cena TEXT DEFAULT 'aperto'
    )''')
    conn.commit()
    conn.close()

init_db()

@app.route('/nuova', methods = ['POST', 'GET'])
@login_required
def nuova():
    if request.method == 'POST':
        data = request.form['data']
        sezione = request.form['sezione']
        ora = request.form['ora'] or None
        esperienza = request.form['esperienza'] or None
        nome_camera = request.form ['nome_camera'] or None
        adulti = request.form ['adulti'] or None
        bambini = request.form ['bambini'] or None
        agenzia = request.form['agenzia'] or None
        conto = request.form ['conto'] or None
        note = request.form ['note'] or None
        conn = sqlite3.connect(db)
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO attivita(
        data, sezione, ora, esperienza, nome_camera, adulti, bambini, agenzia, conto, note)
        values(
        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''', (data, sezione, ora, esperienza, nome_camera, adulti, bambini, agenzia, conto, note))
        conn.commit()
        conn.close()
        return redirect(f'/vista/{data}')
    return render_template("nuova.html")

@app.route('/calendario')
@login_required
def calendario():
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * from attivita ORDER BY data, ora')
    nuova = cursor.fetchall()
    conn.close()
    return render_template('calendario.html', attivita = nuova, sezioni = SEZIONI_BREVI)

@app.route('/planning')
@login_required
def planning_oggi():
    oggi = date.today()
    return redirect(f'/planning/{oggi.year}/{oggi.month}')


@app.route('/planning/<int:anno>/<int:mese>')
@login_required
def planning(anno, mese):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        'SELECT * FROM attivita WHERE data LIKE ? ORDER BY data, ora',
        (f'{anno}-{mese:02d}-%',),
    )
    righe = cursor.fetchall()

    cursor.execute(
        'SELECT * FROM giorni WHERE data LIKE ?',
        (f'{anno}-{mese:02d}-%',)
    )
    info_giorni = {}
    for riga in cursor.fetchall():
        info_giorni[int(riga['data'][-2:])] = riga
    conn.close()

    giorni_del_mese = calendar.monthrange(anno, mese)[1]
    giorni = {}
    for g in range(1, giorni_del_mese + 1):
        giorni[g] = {}
        for sezione in SEZIONI:
            giorni[g][sezione] = []

    nomi_giorni = {}
    for g in range(1, giorni_del_mese + 1):
        nomi_giorni[g] = GIORNI_SETTIMANA[calendar.weekday(anno, mese, g)]

    for riga in righe:
        giorno = int(riga['data'][-2:])
        giorni[giorno][riga['sezione']].append(riga)

    if mese == 1:
        precedente = (anno - 1, 12)
    else:
        precedente = (anno, mese -1)
    if mese == 12:
        successivo = (anno + 1, 1)
    else:
        successivo = (anno, mese +1)

    return render_template(
        'planning.html',
        anno=anno, mese=mese, giorni=giorni, sezioni=SEZIONI, info_giorni=info_giorni, 
        nomi_giorni=nomi_giorni, nome_mese=MESI[mese -1], precedente=precedente, successivo=successivo,
    )

@app.route('/giorno/<data>', methods=['GET', 'POST'])
@login_required
def giorno(data):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == 'POST':
        evento = request.form['evento'] or None
        pranzo = request.form['pranzo']
        cena = request.form['cena']
        cursor.execute('''
        INSERT INTO giorni(data, evento, pranzo, cena)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(data) DO UPDATE SET
        evento = excluded.evento,
        pranzo = excluded.pranzo,
        cena = excluded.cena
        ''', (data, evento, pranzo, cena))
        conn.commit()
        conn.close()
        return redirect(f'/planning/{data[:4]}/{int(data[5:7])}')
    cursor.execute('SELECT * FROM giorni WHERE data = ?', (data,)),
    info = cursor.fetchone()
    conn.close()
    return render_template('giorno.html', data=data, info=info)    


@app.route('/oggi')
@login_required
def oggi():
    return redirect(f'/vista/{date.today().isoformat()}')

@app.route('/vista/<data>')
@login_required
def vista(data):
    giorno = date.fromisoformat(data)
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM attivita WHERE data = ? ORDER BY ora', (data,))
    righe = cursor.fetchall()
    cursor.execute('SELECT * FROM giorni WHERE data = ?', (data,))
    info = cursor.fetchone()
    conn.close()
    sezioni_del_giorno = {}
    for sezione in SEZIONI:
        sezioni_del_giorno[sezione] = []
    for riga in righe:
        sezioni_del_giorno[riga['sezione']].append(riga)
    ieri = giorno - timedelta(days=1)
    domani = giorno + timedelta(days=1)
    titolo = f'{GIORNI_SETTIMANA[giorno.weekday()]} {giorno.day} {MESI[giorno.month -1]} {giorno.year}'    
    return render_template(
        'vista.html',
        data=data, giorno=giorno, titolo=titolo, info=info,
        sezioni=SEZIONI, sezioni_del_giorno=sezioni_del_giorno,
        ieri=ieri.isoformat(), domani=domani.isoformat(),
    )

@app.route('/elimina/<int:id>', methods=['POST'])
@login_required
def elimina(id):
    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    cursor.execute('SELECT data FROM attivita WHERE id = ?', (id,))
    riga = cursor.fetchone()
    if riga is None:
        conn.close()
        abort(404)
    cursor.execute('DELETE FROM attivita WHERE id =?', (id,))
    conn.commit()
    conn.close()
    return redirect(f'/vista/{riga[0]}')

@app.route('/modifica/<int:id>', methods=['GET','POST'])
@login_required
def modifica(id):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    if request.method == 'POST':
        data = request.form['data']
        sezione = request.form['sezione']
        ora = request.form['ora'] or None
        esperienza = request.form['esperienza'] or None
        nome_camera = request.form['nome_camera'] or None
        adulti = request.form['adulti'] or None
        bambini = request.form['bambini'] or None
        agenzia = request.form['agenzia'] or None
        conto = request.form['conto'] or None
        note = request.form['note'] or None
        cursor.execute('''
        UPDATE attivita SET
        data = ?, sezione = ?, ora = ?, esperienza = ?, nome_camera = ?,
        adulti = ?, bambini = ?, agenzia = ?, conto = ?, note = ?
        WHERE id = ?''',
        (data, sezione, ora, esperienza, nome_camera, adulti, bambini, agenzia,
        conto, note, id))
        conn.commit()
        conn.close()
        return redirect(f'/vista/{data}')
    cursor.execute('SELECT * FROM attivita WHERE id = ?', (id,))
    a = cursor.fetchone()
    conn.close()
    if a is None:
        abort(404)
    return render_template('modifica.html', a=a, sezioni=SEZIONI)


if __name__ == '__main__':
    app.run(debug=True)