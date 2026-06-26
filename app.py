from flask import Flask, render_template, request, redirect, flash, session
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

def get_db():
    return sqlite3.connect("bank.db")

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS account(id INTEGER PRIMARY KEY, name TEXT, account_no INTEGER UNIQUE, balance INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY, account_no INTEGER, type TEXT, amount INTEGER, date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")

    c.execute("INSERT OR IGNORE INTO users(username,password) VALUES('admin','1234')")

    conn.commit()
    conn.close()

init_db()

# ---------- AUTH ----------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (u,p))
        user = c.fetchone()
        conn.close()

        if user:
            session['user'] = u
            flash("Welcome "+u)
            return redirect('/')
        else:
            flash("Invalid login")

    return render_template("login.html")

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

# ---------- HOME ----------
@app.route('/')
def home():
    if 'user' not in session:
        return redirect('/login')

    search = request.args.get('search')

    conn = get_db()
    c = conn.cursor()

    if search:
        c.execute("SELECT * FROM account WHERE name LIKE ? OR account_no LIKE ?", (f'%{search}%', f'%{search}%'))
    else:
        c.execute("SELECT * FROM account")

    accounts = c.fetchall()

    c.execute("SELECT COUNT(*) FROM account")
    total_acc = c.fetchone()[0]

    c.execute("SELECT SUM(balance) FROM account")
    total_bal = c.fetchone()[0] or 0

    c.execute("SELECT * FROM transactions ORDER BY id DESC LIMIT 5")
    recent = c.fetchall()

    conn.close()

    return render_template("index.html", accounts=accounts, total_acc=total_acc, total_bal=total_bal, recent=recent)

# ---------- CREATE ----------
@app.route('/create', methods=['GET','POST'])
def create():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        name = request.form['name']
        acc = request.form['account_no']
        bal = int(request.form['balance'])

        conn = get_db()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO account(name,account_no,balance) VALUES(?,?,?)", (name,acc,bal))
            conn.commit()
            flash("Account created")
        except:
            flash("Account exists")

        conn.close()
        return redirect('/')

    return render_template("create.html")

# ---------- DEPOSIT ----------
@app.route('/deposit', methods=['GET','POST'])
def deposit():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        acc = request.form['account_no']
        amt = int(request.form['amount'])

        if amt <= 0:
            flash("Invalid amount")
            return redirect('/deposit')

        conn = get_db()
        c = conn.cursor()

        c.execute("UPDATE account SET balance=balance+? WHERE account_no=?", (amt,acc))
        c.execute("INSERT INTO transactions(account_no,type,amount) VALUES(?,?,?)", (acc,'Deposit',amt))

        conn.commit()
        conn.close()

        flash("Deposited")
        return redirect('/')

    return render_template("deposit.html")

# ---------- WITHDRAW ----------
@app.route('/withdraw', methods=['GET','POST'])
def withdraw():
    if 'user' not in session:
        return redirect('/login')

    if request.method == 'POST':
        acc = request.form['account_no']
        amt = int(request.form['amount'])

        conn = get_db()
        c = conn.cursor()

        c.execute("SELECT balance FROM account WHERE account_no=?", (acc,))
        data = c.fetchone()

        if not data:
            flash("Account not found")
        elif amt <= 0:
            flash("Invalid amount")
        elif data[0] < amt:
            flash("Insufficient balance")
        else:
            c.execute("UPDATE account SET balance=balance-? WHERE account_no=?", (amt,acc))
            c.execute("INSERT INTO transactions(account_no,type,amount) VALUES(?,?,?)", (acc,'Withdraw',amt))
            conn.commit()
            flash("Withdraw success")

        conn.close()
        return redirect('/')

    return render_template("withdraw.html")

# ---------- HISTORY ----------
@app.route('/history/<acc>')
def history(acc):
    if 'user' not in session:
        return redirect('/login')

    conn = get_db()
    c = conn.cursor()

    c.execute("SELECT * FROM transactions WHERE account_no=?", (acc,))
    data = c.fetchall()

    conn.close()
    return render_template("history.html", data=data, acc=acc)

# ---------- DELETE ----------
@app.route('/delete/<int:id>')
def delete(id):
    conn = get_db()
    c = conn.cursor()
    c.execute("DELETE FROM account WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect('/')

if __name__ == "__main__":
    app.run(debug=True)