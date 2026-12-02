# Shubham Bank - ATM Banking App

A web-based ATM / banking app built with **Python, Flask and SQLite**.
It started as a terminal project (list + class) and was rebuilt with a database,
PIN security and a web interface.

## Features
- Open an account (name, date of birth, mobile number, 4 digit PIN, opening balance)
- Log in with mobile number + PIN (PINs are stored **hashed**, never as plain text)
- Account locks after **3 wrong PIN attempts**
- Deposit and withdraw money, with validation (no negative amounts, no overdraft)
- Transaction history with date, type, amount and balance after each transaction
- Data is saved in SQLite, so it stays after the program is closed
- Original terminal version still available (`cli.py`)
- Unit tests for the banking logic

## Tech stack
Python 3, Flask, SQLite, Jinja2, HTML, CSS

## Project structure
```
bank.py          # Backend: Bank class + database (no input/print)
app.py           # Flask routes (web frontend)
cli.py           # Terminal version using the same Bank class
templates/       # HTML pages (Jinja2)
static/style.css # Styling
test_bank.py     # Unit tests
```
The banking logic is kept separate from the interface, so the same `Bank` class
powers both the terminal app and the web app.

## How to run
```bash
git clone <your-repo-url>
cd atm-banking-app
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000 in your browser.

Terminal version: `python cli.py`
Run tests: `python -m unittest -v`

## Screenshots
Add screenshots of the login page, dashboard and statement here.

## Possible improvements
- Transfer money between accounts
- Admin panel to unlock accounts
- Deploy online (Render / PythonAnywhere)
