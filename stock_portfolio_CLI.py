# Zhimin Wang
# 11/19/2025
# --------------------------------------------------------------
# Filename: stock_portfolio_cli.py
# Purpose:
#   This script provides a full Command-Line Interface (CLI)
#   for interacting with the stock_portfolio PostgreSQL database.
#
#   It allows users to perform CRUD operations on:
#       • Users
#       • Stocks
#       • Portfolios
#       • Portfolio Holdings
#       • Daily Prices
#       • Analytical queries (latest prices, portfolio exposure, returns)
#
# Requirements:
#       pip install psycopg2-binary
#
# IMPORTANT:
#   Before running this script, update the database connection
#   information (host, database, user, password) in connect_db()
#   to match your own PostgreSQL setup.
# --------------------------------------------------------------

import psycopg2
from psycopg2 import sql

# --------------------------
# 1. Database connection
# --------------------------
def connect_db():
    """
    Establish connection to PostgreSQL database.
    *** MODIFY user and password to match your PostgreSQL setup. ***
    """
    try:
        conn = psycopg2.connect(
            host="localhost",
            database="final_project",          # <-- CHANGE THIS
            user="postgres",                  
            password="password"                # <-- CHANGE THIS
        )
        return conn
    except Exception as e:
        print("Error connecting to database:", e)
        return None

# Initialize connection
conn = connect_db()
if conn is None:
    exit(1)

cursor = conn.cursor()

# --------------------------
# 2. USERS TABLE — CRUD OPERATIONS
# --------------------------
def create_user(username, email, full_name):
    """Insert a new user into users table."""
    try:
        cursor.execute("""
            INSERT INTO stock_portfolio.users (username, email, full_name)
            VALUES (%s, %s, %s)
        """, (username, email, full_name))
        conn.commit()
        print("User created successfully.")
    except Exception as e:
        conn.rollback()
        print("Error creating user:", e)

def read_users():
    """Retrieve all users."""
    try:
        cursor.execute("""
            SELECT user_id, username, email, full_name, created_at
            FROM stock_portfolio.users
        """)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error reading users:", e)

def update_user_fullname(username, new_fullname):
    """Update full name for a given username."""
    try:
        cursor.execute("""
            UPDATE stock_portfolio.users
            SET full_name = %s
            WHERE username = %s
        """, (new_fullname, username))
        conn.commit()
        print("User updated successfully.")
    except Exception as e:
        conn.rollback()
        print("Error updating user:", e)

def delete_user(username):
    """Delete a user by username."""
    try:
        cursor.execute("DELETE FROM stock_portfolio.users WHERE username = %s", (username,))
        conn.commit()
        print("User deleted successfully.")
    except Exception as e:
        conn.rollback()
        print("Error deleting user:", e)

# --------------------------
# 3. STOCKS TABLE — CRUD OPERATIONS
# --------------------------
def create_stock(ticker, name, industry, exchange, market_cap):
    """Insert a new stock into stocks."""
    try:
        cursor.execute("""
            INSERT INTO stock_portfolio.stocks (ticker, stock_name, industry, exchange, market_cap)
            VALUES (%s, %s, %s, %s, %s)
        """, (ticker, name, industry, exchange, market_cap))
        conn.commit()
        print("Stock created successfully.")
    except Exception as e:
        conn.rollback()
        print("Error creating stock:", e)

def read_stocks():
    """Retrieve all stocks."""
    try:
        cursor.execute("SELECT stock_id, ticker, stock_name, industry, exchange, market_cap FROM stock_portfolio.stocks")
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error reading stocks:", e)

def update_stock_name(ticker, new_name):
    """Rename a stock based on ticker."""
    try:
        cursor.execute("""
            UPDATE stock_portfolio.stocks
            SET stock_name = %s
            WHERE ticker = %s
        """, (new_name, ticker))
        conn.commit()
        print("Stock updated successfully.")
    except Exception as e:
        conn.rollback()
        print("Error updating stock:", e)

def delete_stock(ticker):
    """Delete a stock by ticker."""
    try:
        cursor.execute("DELETE FROM stock_portfolio.stocks WHERE ticker = %s", (ticker,))
        conn.commit()
        print("Stock deleted successfully.")
    except Exception as e:
        conn.rollback()
        print("Error deleting stock:", e)

# --------------------------
# 4. PORTFOLIOS TABLE — CRUD OPERATIONS
# --------------------------
def create_portfolio(user_id, name, description):
    """Create a new portfolio."""
    try:
        cursor.execute("""
            INSERT INTO stock_portfolio.portfolios (user_id, name, description)
            VALUES (%s, %s, %s)
        """, (user_id, name, description))
        conn.commit()
        print("Portfolio created successfully.")
    except Exception as e:
        conn.rollback()
        print("Error creating portfolio:", e)

def read_portfolios():
    try:
        cursor.execute("SELECT portfolio_id, user_id, name, description FROM stock_portfolio.portfolios")
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error reading portfolios:", e)

def update_portfolio_name(portfolio_id, new_name):
    """Update the name of a portfolio."""
    try:
        cursor.execute("""
            UPDATE stock_portfolio.portfolios
            SET name = %s
            WHERE portfolio_id = %s
        """, (new_name, portfolio_id))
        conn.commit()
        print("Portfolio updated successfully.")
    except Exception as e:
        conn.rollback()
        print("Error updating portfolio:", e)

def delete_portfolio(portfolio_id):
    try:
        cursor.execute("DELETE FROM stock_portfolio.portfolios WHERE portfolio_id = %s", (portfolio_id,))
        conn.commit()
        print("Portfolio deleted successfully.")
    except Exception as e:
        conn.rollback()
        print("Error deleting portfolio:", e)

# --------------------------
# 5. PORTFOLIO_HOLDINGS table CRUD
# --------------------------
def create_holding(portfolio_id, stock_id, weight):
    """Add a holding to a portfolio."""
    try:
        cursor.execute("""
            INSERT INTO stock_portfolio.portfolio_holdings (portfolio_id, stock_id, weight)
            VALUES (%s, %s, %s)
        """, (portfolio_id, stock_id, weight))
        conn.commit()
        print("Holding created successfully.")
    except Exception as e:
        conn.rollback()
        print("Error creating holding:", e)

def read_holdings():
    """Retrieve all holdings with joined details."""
    try:
        cursor.execute("""
            SELECT h.holding_id, p.name AS portfolio_name, s.ticker, h.weight
            FROM stock_portfolio.portfolio_holdings h
            JOIN stock_portfolio.portfolios p ON h.portfolio_id = p.portfolio_id
            JOIN stock_portfolio.stocks s ON h.stock_id = s.stock_id
        """)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error reading holdings:", e)

def update_holding_weight(holding_id, new_weight):
    """Update weight for a holding."""
    try:
        cursor.execute("""
            UPDATE stock_portfolio.portfolio_holdings
            SET weight = %s
            WHERE holding_id = %s
        """, (new_weight, holding_id))
        conn.commit()
        print("Holding updated successfully.")
    except Exception as e:
        conn.rollback()
        print("Error updating holding:", e)

def delete_holding(holding_id):
    try:
        cursor.execute("DELETE FROM stock_portfolio.portfolio_holdings WHERE holding_id = %s", (holding_id,))
        conn.commit()
        print("Holding deleted successfully.")
    except Exception as e:
        conn.rollback()
        print("Error deleting holding:", e)

# --------------------------
# 6. DAILY_PRICES table CRUD
# --------------------------
def create_daily_price(stock_id, price_date, open_p, high, low, close, volume):
    """Insert daily price for a stock."""
    try:
        cursor.execute("""
            INSERT INTO stock_portfolio.daily_prices (stock_id, price_date, open, high, low, close, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (stock_id, price_date, open_p, high, low, close, volume))
        conn.commit()
        print("Daily price created successfully.")
    except Exception as e:
        conn.rollback()
        print("Error creating daily price:", e)

def read_daily_prices(stock_id):
    """Retrieve all daily prices for a stock."""
    try:
        cursor.execute("""
            SELECT price_id, price_date, open, high, low, close, volume, daily_return
            FROM stock_portfolio.daily_prices
            WHERE stock_id = %s
            ORDER BY price_date
        """, (stock_id,))
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error reading daily prices:", e)

def update_daily_price(price_id, close):
    try:
        cursor.execute("""
            UPDATE stock_portfolio.daily_prices
            SET close = %s
            WHERE price_id = %s
        """, (close, price_id))
        conn.commit()
        print("Daily price updated successfully.")
    except Exception as e:
        conn.rollback()
        print("Error updating daily price:", e)

def delete_daily_price(price_id):
    try:
        cursor.execute("DELETE FROM stock_portfolio.daily_prices WHERE price_id = %s", (price_id,))
        conn.commit()
        print("Daily price deleted successfully.")
    except Exception as e:
        conn.rollback()
        print("Error deleting daily price:", e)

# --------------------------
# 7. ANALYTICAL QUERIES
# --------------------------
def latest_stock_prices():
    """Return latest close price for each stock."""
    try:
        cursor.execute("""
            SELECT s.ticker, dp.close, dp.price_date
            FROM stock_portfolio.stocks s
            JOIN LATERAL (
                SELECT close, price_date FROM stock_portfolio.daily_prices dp2
                WHERE dp2.stock_id = s.stock_id
                ORDER BY price_date DESC LIMIT 1
            ) dp ON true
            ORDER BY s.ticker
        """)
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error fetching latest stock prices:", e)

def portfolio_holdings_with_latest_price(portfolio_name):
    """Show holdings with latest stock price and exposure."""
    try:
        cursor.execute("""
            SELECT p.name, s.ticker, h.weight, dp.close AS latest_close, (h.weight * dp.close) AS exposure
            FROM stock_portfolio.portfolio_holdings h
            JOIN stock_portfolio.portfolios p ON p.portfolio_id = h.portfolio_id
            JOIN stock_portfolio.stocks s ON s.stock_id = h.stock_id
            LEFT JOIN LATERAL (
                SELECT close FROM stock_portfolio.daily_prices dp2
                WHERE dp2.stock_id = s.stock_id
                ORDER BY price_date DESC LIMIT 1
            ) dp ON true
            WHERE p.name = %s
        """, (portfolio_name,))
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except Exception as e:
        print("Error fetching portfolio holdings:", e)

def compute_portfolio_daily_return(portfolio_name, date_str):
    """Call PostgreSQL function to compute portfolio return."""
    try:
        cursor.execute("""
            SELECT stock_portfolio.fn_compute_portfolio_daily_return(
                (SELECT portfolio_id FROM stock_portfolio.portfolios WHERE name = %s), %s
            )
        """, (portfolio_name, date_str))
        result = cursor.fetchone()
        print(f"Portfolio daily return on {date_str}: {result[0]}")
    except Exception as e:
        print("Error computing portfolio daily return:", e)

# --------------------------
# 8. Simple CLI menu 
# --------------------------
def menu():
    """Interactive text-based CLI menu."""
    while True:
        print("\n--- Stock Portfolio CRUD Menu ---")
        print("1. Create user")
        print("2. Read users")
        print("3. Update user full name")
        print("4. Delete user")
        print("5. Create stock")
        print("6. Read stocks")
        print("7. Update stock name")
        print("8. Delete stock")
        print("9. Create portfolio")
        print("10. Read portfolios")
        print("11. Update portfolio name")
        print("12. Delete portfolio")
        print("13. Create portfolio holding")
        print("14. Read holdings")
        print("15. Update holding weight")
        print("16. Delete holding")
        print("17. Create daily price")
        print("18. Read daily prices")
        print("19. Update daily price close")
        print("20. Delete daily price")
        print("21. Latest stock prices")
        print("22. Portfolio holdings with latest price")
        print("23. Compute portfolio daily return")
        print("0. Exit")
        choice = input("Select an option: ")

        try:
            if choice == '1':
                create_user(input("Username: "), input("Email: "), input("Full name: "))
            elif choice == '2':
                read_users()
            elif choice == '3':
                update_user_fullname(input("Username to update: "), input("New full name: "))
            elif choice == '4':
                delete_user(input("Username to delete: "))
            elif choice == '5':
                create_stock(input("Ticker: "), input("Name: "), input("Industry: "), input("Exchange: "), int(input("Market cap: ")))
            elif choice == '6':
                read_stocks()
            elif choice == '7':
                update_stock_name(input("Ticker: "), input("New stock name: "))
            elif choice == '8':
                delete_stock(input("Ticker: "))
            elif choice == '9':
                create_portfolio(int(input("User ID: ")), input("Portfolio name: "), input("Description: "))
            elif choice == '10':
                read_portfolios()
            elif choice == '11':
                update_portfolio_name(int(input("Portfolio ID: ")), input("New portfolio name: "))
            elif choice == '12':
                delete_portfolio(int(input("Portfolio ID: ")))
            elif choice == '13':
                create_holding(int(input("Portfolio ID: ")), int(input("Stock ID: ")), float(input("Weight: ")))
            elif choice == '14':
                read_holdings()
            elif choice == '15':
                update_holding_weight(int(input("Holding ID: ")), float(input("New weight: ")))
            elif choice == '16':
                delete_holding(int(input("Holding ID: ")))
            elif choice == '17':
                create_daily_price(int(input("Stock ID: ")), input("Price date YYYY-MM-DD: "), float(input("Open: ")), float(input("High: ")), float(input("Low: ")), float(input("Close: ")), int(input("Volume: ")))
            elif choice == '18':
                read_daily_prices(int(input("Stock ID: ")))
            elif choice == '19':
                update_daily_price(int(input("Price ID: ")), float(input("New close: ")))
            elif choice == '20':
                delete_daily_price(int(input("Price ID: ")))
            elif choice == '21':
                latest_stock_prices()
            elif choice == '22':
                portfolio_holdings_with_latest_price(input("Portfolio name: "))
            elif choice == '23':
                compute_portfolio_daily_return(input("Portfolio name: "), input("Date YYYY-MM-DD: "))
            elif choice == '0':
                print("Exiting...")
                break
            else:
                print("Invalid choice, try again.")
        except Exception as e:
            print("Error in input or operation:", e)

# --------------------------
# 9. Run CLI
# --------------------------
if __name__ == "__main__":
    menu()
    cursor.close()
    conn.close()
