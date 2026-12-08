# Importa nel database dell'app le attività e gli eventi di Planning_2027.xlsx.
#
# Uso, dalla cartella del progetto con la venv attiva:
#   python importa_planning.py Planning_2027.xlsx --prova   (legge e conta, non scrive niente)
#   python importa_planning.py Planning_2027.xlsx           (importa davvero)
#
# Prima di scrivere fa una copia del database. Se lo rilanci, prima cancella
# le attività delle date presenti nel file, così non si creano doppioni.

import datetime
import shutil
import sqlite3
import sys

import openpyxl

from app import SEZIONI, db

# Le cinque sezioni del foglio, nello stesso ordine del dizionario SEZIONI dell'app.
# Per ogni sezione: quale lettera di colonna va in quale campo della tabella attivita.
COLONNE = [
    {'nome_camera': 'B', 'adulti': 'C', 'bambini': 'D', 'conto': 'E', 'note': 'F'},
    {'ora': 'G', 'esperienza': 'H', 'adulti': 'K', 'bambini': 'L',
     'nome_camera': 'M', 'agenzia': 'N', 'conto': 'O', 'note': 'P'},
    {'ora': 'Q', 'nome_camera': 'R', 'adulti': 'S', 'bambini': 'T',
     'agenzia': 'U', 'conto': 'V', 'note': 'W'},
    {'ora': 'X', 'esperienza': 'Y', 'adulti': 'AB', 'bambini': 'AC',
     'nome_camera': 'AD', 'agenzia': 'AE', 'conto': 'AF', 'note': 'AG'},
    {'ora': 'AH', 'nome_camera': 'AI', 'adulti': 'AJ', 'bambini': 'AK',
     'agenzia': 'AL', 'conto': 'AM', 'note': 'AN'},
]
TITOLI_FOGLIO = ['COLAZIONE', 'EXPERIENCE MATTINA', 'PRANZO',
                 'EXPERIENCE / APERITIVI POMERIGGIO', 'CENA']
CAMPI = ['ora', 'esperienza', 'nome_camera', 'adulti', 'bambini', 'agenzia', 'conto', 'note']


def pulisci(valore):
    """Toglie formule e spazi vuoti: restituisce None se non c'è niente da importare."""
    if valore is None:
        return None
    if isinstance(valore, str):
        valore = valore.strip()
        if valore == '' or valore.startswith('='):
            return None
    return valore


def converti_ora(valore):
    """Trasforma l'ora del foglio in 'HH:MM'. Se non ci riesce, restituisce None e il testo originale."""
    if isinstance(valore, datetime.time):
        return valore.strftime('%H:%M'), None
    if isinstance(valore, datetime.datetime):
        return valore.strftime('%H:%M'), None
    if isinstance(valore, (int, float)):
        if 0 < valore < 1:                 # frazione di giorno, come la salva Excel
            minuti = round(valore * 24 * 60)
        elif 0 <= valore < 24:             # numero di ore, per esempio 12 o 19
            minuti = round(valore * 60)
        else:
            return None, str(valore)
        return f'{minuti // 60:02d}:{minuti % 60:02d}', None
    testo = str(valore).replace('.', ':')
    try:
        return datetime.datetime.strptime(testo, '%H:%M').strftime('%H:%M'), None
    except ValueError:
        return None, str(valore)           # per esempio '14:30/15'


def converti_numero(valore):
    """Restituisce un intero per adulti e bambini. Se c'è testo, come '90 circa', restituisce anche il testo."""
    if isinstance(valore, (int, float)):
        return int(valore), None
    testo = str(valore)
    cifre = ''
    for carattere in testo:
        if not carattere.isdigit():
            break
        cifre += carattere
    return (int(cifre) if cifre else None), testo


def leggi_file(percorso):
    """Percorre i fogli dei mesi e restituisce le attività e gli eventi trovati."""
    wb = openpyxl.load_workbook(percorso)
    codici = list(SEZIONI.keys())
    attivita = []
    eventi = {}
    date = set()

    for ws in wb.worksheets:
        if not ws.title.endswith(' 27'):   # solo i fogli dei mesi, non FABRICE e LEGENDA
            continue
        riga = 1
        while riga <= ws.max_row:
            if ws.cell(riga, 2).value != 'COLAZIONE':
                riga += 1
                continue

            # Trovata la riga delle sezioni: la data sta nella colonna A, l'evento in G della riga sopra.
            giorno = ws.cell(riga, 1).value.date().isoformat()
            date.add(giorno)
            # Nel titolo del giorno, dopo il trattino, c'è la festività, per esempio Capodanno.
            titolo = str(ws.cell(riga - 1, 2).value or '')
            festa = titolo.split('–', 1)[1].strip() if '–' in titolo else None
            evento = pulisci(ws.cell(riga - 1, 7).value)
            if evento:
                evento = evento.strip(' /')
            testo = ' · '.join(x for x in (festa, evento) if x)
            if testo:
                eventi[giorno] = testo

            # Le righe dei dati partono due righe sotto e finiscono prima di TOTALE.
            r = riga + 2
            while ws.cell(r, 2).value != 'TOTALE':
                for numero, colonne in enumerate(COLONNE):
                    valori = {campo: pulisci(ws[f'{lettera}{r}'].value)
                              for campo, lettera in colonne.items()}
                    if not any(v is not None for v in valori.values()):
                        continue

                    extra = []
                    a = dict.fromkeys(CAMPI)
                    a.update(valori)
                    if a['ora'] is not None:
                        a['ora'], testo = converti_ora(a['ora'])
                        if testo:
                            extra.append(f'Ora: {testo}')
                    for campo in ('adulti', 'bambini'):
                        if a[campo] is not None:
                            a[campo], testo = converti_numero(a[campo])
                            if testo:
                                extra.append(f'{campo.capitalize()}: {testo}')
                    if extra:
                        a['note'] = ' | '.join(extra + ([str(a['note'])] if a['note'] else []))
                    for campo in ('esperienza', 'nome_camera', 'agenzia', 'conto', 'note'):
                        if a[campo] is not None:
                            a[campo] = str(a[campo]).strip()

                    a['data'] = giorno
                    a['sezione'] = codici[numero]
                    attivita.append(a)
                r += 1
            riga = r + 1

    return attivita, eventi, date


def scrivi(attivita, eventi, date):
    """Fa la copia di sicurezza, poi scrive attività ed eventi nel database."""
    copia = f'{db}.prima_import'
    shutil.copyfile(db, copia)
    print(f'Copia di sicurezza: {copia}')

    conn = sqlite3.connect(db)
    cursor = conn.cursor()
    prima, ultima = min(date), max(date)

    cursor.execute('DELETE FROM attivita WHERE data BETWEEN ? AND ?', (prima, ultima))
    print(f'Attività già presenti dal {prima} al {ultima}, cancellate: {cursor.rowcount}')

    for a in attivita:
        cursor.execute('''
        INSERT INTO attivita (data, sezione, ora, esperienza, nome_camera,
        adulti, bambini, agenzia, conto, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (a['data'], a['sezione'], a['ora'], a['esperienza'], a['nome_camera'],
         a['adulti'], a['bambini'], a['agenzia'], a['conto'], a['note']))

    for giorno, evento in eventi.items():
        cursor.execute('SELECT data FROM giorni WHERE data = ?', (giorno,))
        if cursor.fetchone():
            cursor.execute('UPDATE giorni SET evento = ? WHERE data = ?', (evento, giorno))
        else:
            cursor.execute("INSERT INTO giorni (data, evento, pranzo, cena) VALUES (?, ?, 'aperto', 'aperto')",
                           (giorno, evento))

    conn.commit()
    conn.close()


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Uso: python importa_planning.py Planning_2027.xlsx [--prova]')
        sys.exit(1)
    if len(SEZIONI) != 5:
        print(f'SEZIONI in app.py ha {len(SEZIONI)} voci invece di 5: mi fermo.')
        sys.exit(1)

    print('Sezioni del foglio e sezioni dell\'app:')
    for titolo, codice in zip(TITOLI_FOGLIO, SEZIONI):
        print(f'  {titolo}  ->  {codice}')

    attivita, eventi, date = leggi_file(sys.argv[1])
    print(f'Giorni letti: {len(date)}, attività trovate: {len(attivita)}, eventi trovati: {len(eventi)}')

    if '--prova' in sys.argv:
        for a in attivita[:5]:
            print(' ', a)
        print('Prova finita: non ho scritto niente nel database.')
    else:
        scrivi(attivita, eventi, date)
        print('Importazione finita.')
