"""
Stock Portfolio Management System - Streamlit Web Application
Author: Zhimin Wang
11/20/2025
Course: Database Systems Final Project

Description:
This Streamlit web application provides a complete front-end interface 
for interacting with the PostgreSQL stock portfolio database developed 
in this project. It supports full CRUD (Create, Read, Update, Delete) 
operations for all main entities, including Users, Stocks, Portfolios, 
Portfolio Holdings, and Daily Prices.
Users interact with the system entirely through the web UI, without 
requiring SQL knowledge. All operations are performed via buttons, 
form inputs, and interactive tables within Streamlit.
"""

import streamlit as st
import psycopg2
import pandas as pd

# -----------------------------
# Database Connection
# -----------------------------
def get_connection():
    return psycopg2.connect(
        host="localhost",
        dbname="final_project",        # <-- CHANGE THIS
        user="postgres",               
        password="password",           # <-- CHANGE THIS
        port=5432
    )

# -----------------------------
# Execute SQL Helper
# -----------------------------
def run_query(query, params=None, fetch=True):
    conn = get_connection()
    cur = conn.cursor()
    # Ensure schema search order
    cur.execute("SET search_path TO stock_portfolio, public;")
    cur.execute(query, params or ())
    data = None
    columns = None
    # If SELECT query → fetch results
    if fetch:
        data = cur.fetchall()
        columns = [desc[0] for desc in cur.description]
    conn.commit()
    cur.close()
    conn.close()
    return (data, columns) if fetch else None

# -----------------------------
# Streamlit Web UI
# -----------------------------
st.title("📈 Stock Portfolio Management System")
st.write("A complete CRUD + Update web app for the course project.")

# Side navigation panel
menu = st.sidebar.selectbox(
    "Choose a module",
    [
        "Users",
        "Stocks",
        "Portfolios",
        "Portfolio Holdings",
        "Daily Prices",
        "Analysis Queries"
    ]
)

# --------------------------------------------------------------------------------
# USERS CRUD
# --------------------------------------------------------------------------------
if menu == "Users":
    st.header("👤 User Management")

    if st.button("Load Users"):
        rows, columns = run_query("SELECT * FROM users;")
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)

    # CREATE USER FORM
    st.subheader("Create User")
    username = st.text_input("Username", key="create_user_username")
    email = st.text_input("Email", key="create_user_email")
    full_name = st.text_input("Full Name", key="create_user_fullname")
    if st.button("Create User", key="create_user_btn"):
        run_query(
            "INSERT INTO users (username,email,full_name) VALUES (%s,%s,%s)",
            (username, email, full_name),
            fetch=False
        )
        st.success("User created!")

    # UPDATE USER
    st.subheader("Update User")
    user_rows, _ = run_query("SELECT user_id, username, email, full_name FROM users;")
    if user_rows:
        user_options = {f"{uid} - {uname}": uid for uid, uname, _, _ in user_rows}
        selected_user = st.selectbox("Select User to Update", options=list(user_options.keys()), key="update_user_select")
        uid = user_options[selected_user]

        cur_user = next(u for u in user_rows if u[0] == uid)
        cur_username, cur_email, cur_fullname = cur_user[1], cur_user[2], cur_user[3]

        new_username = st.text_input("Username", value=cur_username, key=f"update_user_username_{uid}")
        new_email = st.text_input("Email", value=cur_email, key=f"update_user_email_{uid}")
        new_full_name = st.text_input("Full Name", value=cur_fullname, key=f"update_user_fullname_{uid}")

        if st.button("Update User", key=f"update_user_btn_{uid}"):
            run_query(
                "UPDATE users SET username=%s, email=%s, full_name=%s WHERE user_id=%s",
                (new_username, new_email, new_full_name, uid),
                fetch=False
            )
            st.success("User updated!")

    # DELETE USER
    st.subheader("Delete User")
    delete_id = st.number_input("User ID to delete", min_value=1, key="delete_user_id")
    if st.button("Delete", key="delete_user_btn"):
        run_query("DELETE FROM users WHERE user_id=%s", (delete_id,), fetch=False)
        st.success("User deleted!")

# --------------------------------------------------------------------------------
# STOCKS CRUD
# --------------------------------------------------------------------------------
elif menu == "Stocks":
    st.header("🏢 Stocks Management")

    # LOAD STOCKS
    if st.button("Load Stocks", key="load_stocks"):
        rows, columns = run_query("SELECT * FROM stocks;")
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)

    # CREATE STOCK
    st.subheader("Create Stock")
    t = st.text_input("Ticker", key="create_stock_ticker")
    n = st.text_input("Stock Name", key="create_stock_name")
    ind = st.text_input("Industry", key="create_stock_industry")
    exch = st.text_input("Exchange", key="create_stock_exchange")
    mc = st.number_input("Market Cap", min_value=0, key="create_stock_mc")
    if st.button("Add Stock", key="add_stock_btn"):
        run_query(
            "INSERT INTO stocks (ticker,stock_name,industry,exchange,market_cap) VALUES (%s,%s,%s,%s,%s)",
            (t, n, ind, exch, mc),
            fetch=False
        )
        st.success("Stock added!")
    
    # UPDATE STOCK
    st.subheader("Update Stock")
    stock_rows, _ = run_query("SELECT stock_id, ticker, stock_name, industry, exchange, market_cap FROM stocks;")
    if stock_rows:
        stock_options = {f"{sid} - {ticker}": sid for sid, ticker, _, _, _, _ in stock_rows}
        selected_stock = st.selectbox("Select Stock to Update", options=list(stock_options.keys()), key="update_stock_select")
        sid = stock_options[selected_stock]

        cur_stock = next(s for s in stock_rows if s[0] == sid)
        cur_ticker, cur_name, cur_ind, cur_exch, cur_mc = cur_stock[1], cur_stock[2], cur_stock[3], cur_stock[4], cur_stock[5]

        new_ticker = st.text_input("Ticker", value=cur_ticker, key=f"update_stock_ticker_{sid}")
        new_name = st.text_input("Stock Name", value=cur_name, key=f"update_stock_name_{sid}")
        new_ind = st.text_input("Industry", value=cur_ind, key=f"update_stock_industry_{sid}")
        new_exch = st.text_input("Exchange", value=cur_exch, key=f"update_stock_exchange_{sid}")
        new_mc = st.number_input("Market Cap", min_value=0, value=cur_mc, key=f"update_stock_mc_{sid}")

        if st.button("Update Stock", key=f"update_stock_btn_{sid}"):
            run_query(
                "UPDATE stocks SET ticker=%s, stock_name=%s, industry=%s, exchange=%s, market_cap=%s WHERE stock_id=%s",
                (new_ticker, new_name, new_ind, new_exch, new_mc, sid),
                fetch=False
            )
            st.success("Stock updated!")

    st.subheader("Delete Stock")
    sid_del = st.number_input("Stock ID", min_value=1, key="delete_stock_id")
    if st.button("Delete Stock", key="delete_stock_btn"):
        run_query("DELETE FROM stocks WHERE stock_id=%s", (sid_del,), fetch=False)
        st.success("Stock deleted!")

# --------------------------------------------------------------------------------
# PORTFOLIOS CRUD
# --------------------------------------------------------------------------------
elif menu == "Portfolios":
    st.header("📂 Portfolio Management")

    if st.button("Load Portfolios", key="load_portfolios"):
        rows, columns = run_query("SELECT * FROM portfolios;")
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)

    st.subheader("Create Portfolio")
    uid = st.number_input("User ID", min_value=1, key="create_portfolio_uid")
    pname = st.text_input("Portfolio Name", key="create_portfolio_name")
    pdesc = st.text_input("Description", key="create_portfolio_desc")
    if st.button("Add Portfolio", key="add_portfolio_btn"):
        run_query(
            "INSERT INTO portfolios (user_id,name,description) VALUES (%s,%s,%s)",
            (uid, pname, pdesc),
            fetch=False
        )
        st.success("Portfolio created!")

    st.subheader("Update Portfolio")
    portfolio_rows, _ = run_query("SELECT portfolio_id, name, description FROM portfolios;")
    if portfolio_rows:
        portfolio_options = {f"{pid} - {name}": pid for pid, name, _ in portfolio_rows}
        selected_portfolio = st.selectbox("Select Portfolio to Update", options=list(portfolio_options.keys()), key="update_portfolio_select")
        pid = portfolio_options[selected_portfolio]

        cur_portfolio = next(p for p in portfolio_rows if p[0] == pid)
        cur_name, cur_desc = cur_portfolio[1], cur_portfolio[2]

        new_name = st.text_input("Portfolio Name", value=cur_name, key=f"update_portfolio_name_{pid}")
        new_desc = st.text_input("Description", value=cur_desc, key=f"update_portfolio_desc_{pid}")

        if st.button("Update Portfolio", key=f"update_portfolio_btn_{pid}"):
            run_query(
                "UPDATE portfolios SET name=%s, description=%s WHERE portfolio_id=%s",
                (new_name, new_desc, pid),
                fetch=False
            )
            st.success("Portfolio updated!")

    st.subheader("Delete Portfolio")
    pid_del = st.number_input("Portfolio ID", min_value=1, key="delete_portfolio_id")
    if st.button("Delete", key="delete_portfolio_btn"):
        run_query("DELETE FROM portfolios WHERE portfolio_id=%s", (pid_del,), fetch=False)
        st.success("Portfolio deleted!")

# --------------------------------------------------------------------------------
# PORTFOLIO HOLDINGS CRUD
# --------------------------------------------------------------------------------
elif menu == "Portfolio Holdings":
    st.header("📊 Portfolio Holdings")

    portfolio_rows, _ = run_query("SELECT portfolio_id, name FROM portfolios;")
    stock_rows, _ = run_query("SELECT stock_id, ticker FROM stocks;")
    portfolio_options = {name: pid for pid, name in portfolio_rows} if portfolio_rows else {}
    stock_options = {ticker: sid for sid, ticker in stock_rows} if stock_rows else {}

    if st.button("Load Holdings", key="load_holdings"):
        rows, columns = run_query("SELECT * FROM portfolio_holdings;")
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)
        else:
            st.write("No holdings found")

    st.subheader("Add / Update Holding")
    if portfolio_options and stock_options:
        selected_portfolio = st.selectbox("Select Portfolio", options=list(portfolio_options.keys()), key="select_portfolio_for_holding")
        selected_stock = st.selectbox("Select Stock", options=list(stock_options.keys()), key="select_stock_for_holding")
        w = st.number_input("Weight (0-1)", min_value=0.0, max_value=1.0, key="holding_weight")

        if st.button("Add / Update Holding", key="add_update_holding_btn"):
            hpid = portfolio_options[selected_portfolio]
            hsid = stock_options[selected_stock]

            run_query(
                """
                INSERT INTO portfolio_holdings (portfolio_id, stock_id, weight)
                VALUES (%s, %s, %s)
                ON CONFLICT (portfolio_id, stock_id)
                DO UPDATE SET weight = EXCLUDED.weight
                """,
                (hpid, hsid, w),
                fetch=False
            )
            st.success(f"Holding for portfolio '{selected_portfolio}' and stock '{selected_stock}' added/updated!")
    else:
        st.warning("No portfolios or stocks available. Please create them first.")

    st.subheader("Delete Holding")
    hid = st.number_input("Holding ID", min_value=1, key="delete_holding_id")
    if st.button("Delete Holding", key="delete_holding_btn"):
        run_query("DELETE FROM portfolio_holdings WHERE holding_id=%s", (hid,), fetch=False)
        st.success("Holding deleted!")

# --------------------------------------------------------------------------------
# DAILY PRICES CRUD  (FULL CRUD: Create, Read, Update, Delete)
# --------------------------------------------------------------------------------
elif menu == "Daily Prices":
    st.header("📅 Daily Prices Management")

    # ----------------------------------------------------------
    # READ — Load all daily price records
    # ----------------------------------------------------------
    if st.button("Load Prices", key="load_prices"):
        rows, columns = run_query("SELECT * FROM daily_prices;")
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)
        else:
            st.write("No price records found.")

    # ----------------------------------------------------------
    # CREATE — Add a new daily price record
    # ----------------------------------------------------------
    st.subheader("➕ Add Daily Price")
    dsid = st.number_input("Stock ID", min_value=1, key="add_price_stock_id")
    date = st.date_input("Date", key="add_price_date")
    openp = st.number_input("Open Price", key="add_price_open")
    highp = st.number_input("High Price", key="add_price_high")
    lowp = st.number_input("Low Price", key="add_price_low")
    closep = st.number_input("Close Price", key="add_price_close")
    vol = st.number_input("Volume", min_value=0, key="add_price_volume")

    if st.button("Add Price", key="add_price_btn"):
        run_query(
            """
            INSERT INTO daily_prices (stock_id, price_date, open, high, low, close, volume)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (dsid, date, openp, highp, lowp, closep, vol),
            fetch=False
        )
        st.success("Daily price record added successfully!")

    # ----------------------------------------------------------
    # UPDATE — Update an existing daily price record
    # ----------------------------------------------------------
    st.subheader("✏️ Update Daily Price")

    # Load available price rows: (price_id, stock_id, date)
    price_rows, _ = run_query(
        "SELECT price_id, stock_id, price_date, close FROM daily_prices ORDER BY price_id;"
    )

    if price_rows:
        price_options = {
            f"ID {pid} | Stock {sid} | Date {pdate} | Close {close}": pid
            for pid, sid, pdate, close in price_rows
        }

        selected_price = st.selectbox(
            "Select a price record to update",
            options=list(price_options.keys()),
            key="update_price_select"
        )

        price_id = price_options[selected_price]

        # Get full row
        cur_price = next(row for row in price_rows if row[0] == price_id)
        _, cur_sid, cur_date, _ = cur_price

        # New inputs
        new_sid = st.number_input("New Stock ID", min_value=1, value=cur_sid, key=f"upd_sid_{price_id}")
        new_date = st.date_input("New Date", value=cur_date, key=f"upd_date_{price_id}")
        new_open = st.number_input("New Open Price", key=f"upd_open_{price_id}")
        new_high = st.number_input("New High Price", key=f"upd_high_{price_id}")
        new_low = st.number_input("New Low Price", key=f"upd_low_{price_id}")
        new_close = st.number_input("New Close Price", key=f"upd_close_{price_id}")
        new_vol = st.number_input("New Volume", min_value=0, key=f"upd_vol_{price_id}")

        if st.button("Update Price", key=f"update_price_btn_{price_id}"):
            run_query(
                """
                UPDATE daily_prices
                SET stock_id=%s, price_date=%s, open=%s, high=%s, low=%s, close=%s, volume=%s
                WHERE price_id=%s
                """,
                (new_sid, new_date, new_open, new_high, new_low, new_close, new_vol, price_id),
                fetch=False
            )
            st.success("Daily price updated successfully!")

    else:
        st.write("No price records available to update.")

    # ----------------------------------------------------------
    # DELETE — Delete a daily price record
    # ----------------------------------------------------------
    st.subheader("🗑️ Delete Daily Price")

    del_pid = st.number_input("Price ID to Delete", min_value=1, key="delete_price_id")

    if st.button("Delete Price", key="delete_price_btn"):
        run_query("DELETE FROM daily_prices WHERE price_id=%s", (del_pid,), fetch=False)
        st.success(f"Price ID {del_pid} deleted!")


# --------------------------------------------------------------------------------
# ANALYSIS QUERIES
# --------------------------------------------------------------------------------
elif menu == "Analysis Queries":
    st.header("📈 Analysis & Reports")

    st.subheader("1️⃣ Latest Price of All Stocks")
    if st.button("Run Query 1", key="analysis_q1"):
        q = """
            SELECT s.ticker, dp.close, dp.price_date
            FROM stocks s
            JOIN daily_prices dp ON s.stock_id = dp.stock_id
            WHERE dp.price_date = (SELECT MAX(price_date) FROM daily_prices)
        """
        rows, columns = run_query(q)
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)
        else:
            st.write("No data found")

    st.subheader("2️⃣ Portfolio Holdings with Latest Price")
    pid = st.number_input("Portfolio ID", min_value=1, key="analysis_q2_pid")
    if st.button("Run Query 2", key="analysis_q2_btn"):
        q = """
            SELECT s.ticker, ph.weight, dp.close
            FROM portfolio_holdings ph
            JOIN stocks s ON s.stock_id = ph.stock_id
            JOIN daily_prices dp ON dp.stock_id = s.stock_id
            WHERE ph.portfolio_id = %s
            AND dp.price_date = (SELECT MAX(price_date) FROM daily_prices)
        """
        rows, columns = run_query(q, (pid,))
        if rows:
            df = pd.DataFrame(rows, columns=columns)
            st.dataframe(df)
        else:
            st.write("No data found")

    st.subheader("3️⃣ Compute Portfolio Daily Return")
    pid2 = st.number_input("Portfolio ID for Return", min_value=1, key="analysis_q3_pid")
    if st.button("Compute Return", key="analysis_q3_btn"):
        q = """
            SELECT SUM(ph.weight * dp.close)
            FROM portfolio_holdings ph
            JOIN daily_prices dp ON ph.stock_id = dp.stock_id
            WHERE ph.portfolio_id = %s
            AND dp.price_date = (SELECT MAX(price_date) FROM daily_prices);
        """
        rows, _ = run_query(q, (pid2,))
        st.write("Portfolio Value =", rows[0][0] if rows else 0)
