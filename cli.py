"""cli.py  -  Tera original terminal menu, ab naye Bank class (bank.py) ke upar."""
from getpass import getpass

from bank import Bank, BankError, init_db

init_db()

MENU = """
   A. Create New Account
   B. Check Details
   C. Deposit Money
   D. Withdraw Money
   E. Exit
"""

while True:
    print(MENU)
    choice = input("Enter Your Choice : ").strip().upper()

    try:
        if choice == "A":
            account = Bank.create_account(
                input("Enter Your Name : "),
                input("Enter Your DOB (YYYY-MM-DD) : "),
                input("Enter Your Mobile (10 digits) : "),
                getpass("Set a 4 digit PIN : "),
                input("Opening balance : "),
            )
            print("Account created for", account.name)

        elif choice in ("B", "C", "D"):
            account = Bank.login(input("Enter Your Mobile Number : "), getpass("PIN : "))
            if choice == "B":
                for key, value in account.display_info().items():
                    print(f"{key} : {value}")
            elif choice == "C":
                account.deposit(input("Enter Amount : "))
                print("Deposit successful. New balance:", account.balance)
            else:
                account.withdraw(input("Enter Amount : "))
                print("Withdraw successful. New balance:", account.balance)

        elif choice == "E":
            break
        else:
            print("Invalid choice")
    except BankError as e:
        print("Error:", e)
