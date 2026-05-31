import streamlit as st
import sqlite3
from datetime import datetime, timedelta
import uuid
import pandas as pd

# ----------------------------
# DB SETUP
# ----------------------------
conn = sqlite3.connect("notes.db", check_same_thread=False)
cursor = conn.cursor()

# Weekly balance table
cursor.execute("""
CREATE TABLE IF NOT EXISTS balance (
    id TEXT PRIMARY KEY,
    weekly_balance REAL NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL
)
""")

# Expenses table
cursor.execute("""
CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    amount REAL NOT NULL,
    created_at TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL
)
""")

conn.commit()


# ----------------------------
# FUNCTIONS
# ----------------------------
def set_balance(amount, start_date, end_date):

    cursor.execute("""
        DELETE FROM balance
        WHERE start_date=? AND end_date=?
    """, (str(start_date), str(end_date)))

    cursor.execute("""
        INSERT INTO balance (
            id,
            weekly_balance,
            start_date,
            end_date
        )
        VALUES (?, ?, ?, ?)
    """, (
        str(uuid.uuid4()),
        amount,
        str(start_date),
        str(end_date)
    ))

    conn.commit()


def get_balance(start_date, end_date):

    cursor.execute("""
        SELECT weekly_balance
        FROM balance
        WHERE start_date=? AND end_date=?
    """, (
        str(start_date),
        str(end_date)
    ))

    result = cursor.fetchone()

    return result[0] if result else 0


def add_expense(name, amount, start_date, end_date):

    cursor.execute("""
        INSERT INTO expenses (
            name,
            amount,
            created_at,
            start_date,
            end_date
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        name,
        amount,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        str(start_date),
        str(end_date)
    ))

    conn.commit()


def get_weekly_expenses(start_date, end_date):

    cursor.execute("""
        SELECT *
        FROM expenses
        WHERE start_date=? AND end_date=?
        ORDER BY created_at DESC
    """, (
        str(start_date),
        str(end_date)
    ))

    return cursor.fetchall()


def get_weekly_spent(start_date, end_date):

    cursor.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE start_date=? AND end_date=?
    """, (
        str(start_date),
        str(end_date)
    ))

    result = cursor.fetchone()[0]

    return result if result else 0


def delete_expense(expense_id):

    cursor.execute("""
        DELETE FROM expenses
        WHERE id=?
    """, (expense_id,))

    conn.commit()

def reset_week(start_date, end_date):
    # reset balance for the week
    cursor.execute("""
        DELETE FROM balance
        WHERE start_date=? AND end_date=?
    """, (str(start_date), str(end_date)))

    # delete all expenses for the week
    cursor.execute("""
        DELETE FROM expenses
        WHERE start_date=? AND end_date=?
    """, (str(start_date), str(end_date)))

    conn.commit()

# ----------------------------
# PAGE CONFIG
# ----------------------------
st.set_page_config(
    page_title="Expense Tracker",
    layout="wide"
)

st.title("📝 Weekly Expense Tracker")


# ----------------------------
# DATE SELECTION
# ----------------------------
st.subheader("Select Week Range")

today = datetime.now()

default_monday = today - timedelta(days=today.weekday())
default_sunday = default_monday + timedelta(days=6)

# User input
selected_date = st.date_input(
    "Pick a Monday (week start)",
    value=default_monday.date()
)

# Validate Monday
if selected_date.weekday() != 0:
    st.error("You can't pick a day other than Monday. Resetting to default week.")

    selected_date = default_monday.date()

# Force week range
start_date = selected_date
end_date = selected_date + timedelta(days=6)

st.write(f"Week automatically set to:")
st.write(f"From: {start_date}")
st.write(f"To: {end_date}")


# ----------------------------
# CURRENT WEEK
# ----------------------------
st.subheader("Current Week")

st.write(f"From: {start_date}")
st.write(f"To: {end_date}")

if st.button("Reset Week"):
    reset_week(start_date, end_date)
    st.success("Week has been reset")
    st.rerun()
# ----------------------------
# SET BALANCE
# ----------------------------
st.subheader("Set Weekly Balance")

with st.form("balance_form"):

    weekly_balance_input = st.number_input(
        "Enter your weekly budget ($)",
        min_value=0.0,
        step=1.0
    )

    submitted_balance = st.form_submit_button(
        "Set Balance"
    )

    if submitted_balance:

        set_balance(
            weekly_balance_input,
            start_date,
            end_date
        )

        st.success("Weekly balance updated!")

        st.rerun()


# ----------------------------
# CALCULATIONS
# ----------------------------
balance = get_balance(start_date, end_date)

spent = get_weekly_spent(start_date, end_date)

remaining = balance - spent


# ----------------------------
# BALANCE DISPLAY
# ----------------------------
balance_color = (
    "green"
    if remaining >= 0
    else "red"
)

st.markdown(
    f"""
    <h1 style='
        text-align:center;
        font-size:70px;
        color:{balance_color};
    '>
        ${remaining:.2f}
    </h1>

    <h3 style='text-align:center;'>
        Remaining Balance
    </h3>
    """,
    unsafe_allow_html=True
)

st.write(f"Budget: ${balance:.2f}")

st.write(f"Spent: ${spent:.2f}")


# ----------------------------
# ADD EXPENSE
# ----------------------------
with st.form("expense_form"):

    st.subheader("Add Expense")

    name = st.text_input("Expense Name")

    amount = st.number_input(
        "Amount ($)",
        min_value=0.0,
        step=0.5
    )

    submitted = st.form_submit_button(
        "Add Expense"
    )

    if submitted:

        if not name.strip():

            st.warning(
                "Please enter an expense name."
            )

        elif amount <= 0:

            st.warning(
                "Amount must be greater than 0."
            )

        else:

            add_expense(
                name.strip(),
                amount,
                start_date,
                end_date
            )

            st.success("Expense added!")

            st.rerun()


# ----------------------------
# DISPLAY EXPENSES
# ----------------------------
st.subheader("Your Expenses")

expenses = get_weekly_expenses(
    start_date,
    end_date
)

if expenses:

    df = pd.DataFrame(
        expenses,
        columns=[
            "ID",
            "Name",
            "Amount",
            "Created At",
            "Start Date",
            "End Date"
        ]
    )

    delete_id = None
    
    st.write("### Expense List")
    for _, row in df.iterrows():
        col1, col2, col3, col4= st.columns([3,2,2,1])
        with col1:
            st.write(row["Name"])
        with col2:
            st.write(f"S{row['Amount']:.2f}")
        with col3:
            st.write(row["Created At"])
        with col4:
            if st.button("Delete", key=f"del_{row['ID']}"):
               delete_id=row["ID"]
    
    if delete_id is not None:
        delete_expense(delete_id)
        st.success("Expense deleted")
        st.rerun()

    st.markdown("---")

    total=df["Amount"].sum()
    st.write(f"### Total: ${total:.2f}")


else:

    st.info(
        "No expenses yet for this week."
    )