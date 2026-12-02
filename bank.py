"""
bank.py  -  Backend (business logic + database)

Original project ka Bank class yahin hai. Pehle data sirf list mein rehta tha
(program band = data gaya). Ab data SQLite database mein save hota hai.
Is file mein koi input() / print() nahi hai, taaki CLI aur Flask dono isse use kar sakein.
"""
import sqlite3
from contextlib import closing
from datetime import date, datetime

from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = "bank.db"
MAX_ATTEMPTS = 3          # itni galat PIN ke baad account lock
MAX_TRANSACTION = 100000  # ek baar mein max amount


class BankError(Exception):
    """User ko dikhane laayak error (galat PIN, kam balance, wagairah)."""


# ---------------------------------------------------------------- database
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # row["name"] jaise access karne ke liye
    return conn


def init_db():
    with closing(get_connection()) as conn, conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                mob             TEXT PRIMARY KEY,
                name            TEXT NOT NULL,
                dob             TEXT NOT NULL,
                pin_hash        TEXT NOT NULL,
                balance         INTEGER NOT NULL DEFAULT 0 CHECK (balance >= 0),
                failed_attempts INTEGER NOT NULL DEFAULT 0,
                is_locked       INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                mob           TEXT NOT NULL REFERENCES accounts(mob),
                type          TEXT NOT NULL,
                amount        INTEGER NOT NULL,
                balance_after INTEGER NOT NULL,
                created_at    TEXT NOT NULL
            );
            """
        )


# ----------------------------------------------------------------- helpers
def _age(dob_text):
    born = datetime.strptime(dob_text, "%Y-%m-%d").date()
    today = date.today()
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def _to_amount(value, allow_zero=False):
    try:
        amount = int(value)
    except (TypeError, ValueError):
        raise BankError("Enter the amount as a whole number.")
    if amount < 0 or (amount == 0 and not allow_zero):
        raise BankError("Amount must be greater than zero.")
    if amount > MAX_TRANSACTION:
        raise BankError(f"Amount cannot be more than {MAX_TRANSACTION} at a time.")
    return amount


# -------------------------------------------------------------------- Bank
class Bank:
    def __init__(self, name, dob, mob, balance):
        self.name = name
        self.dob = dob
        self.mob = mob
        self.balance = balance

    @property
    def age(self):
        return _age(self.dob)  # age ab dob se khud nikalti hai

    @classmethod
    def _from_row(cls, row):
        return cls(row["name"], row["dob"], row["mob"], row["balance"])

    # --- account banana / dhundhna / login ---
    @classmethod
    def create_account(cls, name, dob, mob, pin, balance):
        name = (name or "").strip()
        if not name:
            raise BankError("Name is required.")
        if not (mob.isdigit() and len(mob) == 10):
            raise BankError("Mobile number must be 10 digits.")
        if not (pin.isdigit() and len(pin) == 4):
            raise BankError("PIN must be exactly 4 digits.")
        try:
            age = _age(dob)
        except (ValueError, TypeError):
            raise BankError("Enter a valid date of birth.")
        if age < 18:
            raise BankError("You must be 18 or older to open an account.")
        balance = _to_amount(balance, allow_zero=True)

        try:
            with closing(get_connection()) as conn, conn:
                conn.execute(
                    "INSERT INTO accounts (mob, name, dob, pin_hash, balance) VALUES (?,?,?,?,?)",
                    (mob, name, dob, generate_password_hash(pin), balance),
                )
                if balance > 0:
                    cls._log(conn, mob, "Opening deposit", balance, balance)
        except sqlite3.IntegrityError:
            raise BankError("An account already exists for this mobile number.")
        return cls.get(mob)

    @classmethod
    def get(cls, mob):
        with closing(get_connection()) as conn:
            row = conn.execute("SELECT * FROM accounts WHERE mob = ?", (mob,)).fetchone()
        return cls._from_row(row) if row else None

    @classmethod
    def login(cls, mob, pin):
        message = None
        with closing(get_connection()) as conn, conn:
            row = conn.execute("SELECT * FROM accounts WHERE mob = ?", (mob,)).fetchone()
            if row is None:
                raise BankError("No account found for this mobile number.")
            if row["is_locked"]:
                raise BankError("This account is locked after too many wrong PINs.")
            if check_password_hash(row["pin_hash"], pin):
                conn.execute("UPDATE accounts SET failed_attempts = 0 WHERE mob = ?", (mob,))
                return cls._from_row(row)

            attempts = row["failed_attempts"] + 1
            locked = 1 if attempts >= MAX_ATTEMPTS else 0
            conn.execute(
                "UPDATE accounts SET failed_attempts = ?, is_locked = ? WHERE mob = ?",
                (attempts, locked, mob),
            )
            if locked:
                message = "Wrong PIN. Your account is now locked."
            else:
                message = f"Wrong PIN. {MAX_ATTEMPTS - attempts} attempt(s) left."
        # raise 'with' ke bahar, warna attempts wala update rollback ho jata
        raise BankError(message)

    # --- paise ka kaam ---
    @staticmethod
    def _log(conn, mob, kind, amount, balance_after):
        conn.execute(
            "INSERT INTO transactions (mob, type, amount, balance_after, created_at) VALUES (?,?,?,?,?)",
            (mob, kind, amount, balance_after, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    def display_info(self):
        return {"Name": self.name, "Age": self.age, "Mobile Number": self.mob,
                "Dob": self.dob, "Balance": self.balance}

    def deposit(self, amount):
        amount = _to_amount(amount)
        with closing(get_connection()) as conn, conn:
            conn.execute("UPDATE accounts SET balance = balance + ? WHERE mob = ?", (amount, self.mob))
            self.balance = conn.execute(
                "SELECT balance FROM accounts WHERE mob = ?", (self.mob,)
            ).fetchone()["balance"]
            self._log(conn, self.mob, "Deposit", amount, self.balance)

    def withdraw(self, amount):
        amount = _to_amount(amount)
        with closing(get_connection()) as conn, conn:
            # balance check aur update ek hi query mein -> beech mein koi gadbad nahi
            cur = conn.execute(
                "UPDATE accounts SET balance = balance - ? WHERE mob = ? AND balance >= ?",
                (amount, self.mob, amount),
            )
            if cur.rowcount == 0:
                raise BankError("Insufficient balance.")
            self.balance = conn.execute(
                "SELECT balance FROM accounts WHERE mob = ?", (self.mob,)
            ).fetchone()["balance"]
            self._log(conn, self.mob, "Withdrawal", amount, self.balance)

    def history(self, limit=50):
        with closing(get_connection()) as conn:
            rows = conn.execute(
                "SELECT type, amount, balance_after, created_at FROM transactions "
                "WHERE mob = ? ORDER BY id DESC LIMIT ?",
                (self.mob, limit),
            ).fetchall()
        return [dict(r) for r in rows]
