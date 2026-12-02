"""app.py  -  Flask frontend (routes). Saara paise ka logic bank.py mein hai."""
import os
from functools import wraps

from flask import Flask, flash, g, redirect, render_template, request, session, url_for

import bank
from bank import Bank, BankError

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")
bank.init_db()


@app.template_filter("inr")
def inr(n):
    """40000 -> ₹40,000 aur 1234567 -> ₹12,34,567 (Indian grouping)."""
    s = str(abs(int(n)))
    if len(s) > 3:
        head, tail, parts = s[:-3], s[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        s = ",".join(parts + [tail])
    return "₹" + s


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        mob = session.get("mob")
        account = Bank.get(mob) if mob else None
        if account is None:
            session.clear()
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        g.account = account
        return view(*args, **kwargs)
    return wrapper


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            account = Bank.login(request.form.get("mob", "").strip(), request.form.get("pin", ""))
        except BankError as e:
            flash(str(e), "error")
        else:
            session.clear()
            session["mob"] = account.mob
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/create", methods=["GET", "POST"])
def create():
    if request.method == "POST":
        f = request.form
        try:
            account = Bank.create_account(
                f.get("name"), f.get("dob"), f.get("mob", "").strip(),
                f.get("pin", ""), f.get("balance") or 0,
            )
        except BankError as e:
            flash(str(e), "error")
        else:
            flash("Account created. You can log in now.", "success")
            return redirect(url_for("login"))
    return render_template("create.html")


@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", account=g.account, recent=g.account.history(limit=5))


def _transaction(kind):
    account = g.account
    if request.method == "POST":
        try:
            getattr(account, kind)(request.form.get("amount"))
        except BankError as e:
            flash(str(e), "error")
        else:
            done = "deposited" if kind == "deposit" else "withdrawn"
            flash(f"Money {done}. New balance is available below.", "success")
            return redirect(url_for("dashboard"))
    return render_template("transaction.html", account=account, kind=kind)


@app.route("/deposit", methods=["GET", "POST"])
@login_required
def deposit():
    return _transaction("deposit")


@app.route("/withdraw", methods=["GET", "POST"])
@login_required
def withdraw():
    return _transaction("withdraw")


@app.route("/history")
@login_required
def history():
    return render_template("history.html", account=g.account, rows=g.account.history())


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=False)
