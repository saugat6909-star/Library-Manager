"""Library Manager database file: connection, tables and every query the app uses.
main.py only calls the functions in here; it never writes SQL."""

import hashlib

import psycopg2


HOST = "localhost"
DATABASE = "library"
USER = "postgres"
PASSWORD = "postgres"
LOAN_DAYS = 14

connection = None


def run(sql, values=()):
   #return rows stored
    cursor = connection.cursor()
    cursor.execute(sql, values)
    if cursor.description:            # the statement returned rows (a SELECT)
        rows = cursor.fetchall()
    else:                             # INSERT / UPDATE / DELETE return no rows
        rows = []
    cursor.close()
    return rows


def hash_password(password):
    #hashed passwords
    return hashlib.sha256(password.encode()).hexdigest()


def setup():
    #conection and login and creation of the database if there is none
    global connection
    connection = psycopg2.connect(host=HOST, dbname=DATABASE, user=USER, password=PASSWORD)
    connection.autocommit = True      # every statement is saved straight away

    run("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT NOT NULL)")
    run("""CREATE TABLE IF NOT EXISTS books (
               id SERIAL PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL,
               isbn TEXT UNIQUE NOT NULL, category TEXT NOT NULL,
               copies INT NOT NULL, available INT NOT NULL)""")
    run("""CREATE TABLE IF NOT EXISTS members (
               id SERIAL PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL)""")
    run("""CREATE TABLE IF NOT EXISTS loans (
               id SERIAL PRIMARY KEY,
               book_id INT REFERENCES books(id) ON DELETE CASCADE,
               member_id INT REFERENCES members(id) ON DELETE CASCADE,
               due DATE NOT NULL, returned BOOLEAN NOT NULL DEFAULT FALSE)""")

    if not run("SELECT 1 FROM users"):
        run("INSERT INTO users VALUES ('admin', %s)", (hash_password("admin123"),))


# login
def check_login(username, password):
    rows = run("SELECT 1 FROM users WHERE username=%s AND password=%s",
               (username, hash_password(password)))
    return len(rows) > 0


# books
def search_books(text):
    pattern = "%" + text + "%"        # % means "anything", so this finds the text anywhere
    return run("""SELECT id, title, author, isbn, category, copies, available FROM books
                  WHERE title ILIKE %s OR author ILIKE %s OR isbn ILIKE %s OR category ILIKE %s
                  ORDER BY title""", (pattern, pattern, pattern, pattern))


def get_book(book_id):
    rows = run("SELECT id, title, author, isbn, category, copies, available FROM books WHERE id=%s",
               (book_id,))
    return rows[0]


def add_book(title, author, isbn, category, copies):
    if run("SELECT 1 FROM books WHERE isbn=%s", (isbn,)):
        return "A book with that ISBN already exists."
    run("INSERT INTO books (title, author, isbn, category, copies, available) VALUES (%s, %s, %s, %s, %s, %s)",
        (title, author, isbn, category, copies, copies))
    return ""


def update_book(book_id, title, author, isbn, category, copies):
    old = get_book(book_id)
    on_loan = old[5] - old[6]         
    if copies < on_loan:
        return f"{on_loan} copies are on loan, so copies can't be less than that."
    if run("SELECT 1 FROM books WHERE isbn=%s AND id<>%s", (isbn, book_id)):
        return "Another book already has that ISBN."
    run("UPDATE books SET title=%s, author=%s, isbn=%s, category=%s, copies=%s, available=%s WHERE id=%s",
        (title, author, isbn, category, copies, copies - on_loan, book_id))
    return ""


def delete_book(book_id):
    if run("SELECT 1 FROM loans WHERE book_id=%s AND NOT returned", (book_id,)):
        return "This book is on loan and can't be deleted."
    run("DELETE FROM books WHERE id=%s", (book_id,))
    return ""


# members
def search_members(text):
    pattern = "%" + text + "%"
    return run("SELECT id, name, email FROM members WHERE name ILIKE %s OR email ILIKE %s ORDER BY name",
               (pattern, pattern))


def get_member(member_id):
    rows = run("SELECT id, name, email FROM members WHERE id=%s", (member_id,))
    return rows[0]


def add_member(name, email):
    if run("SELECT 1 FROM members WHERE email=%s", (email,)):
        return "That email is already registered."
    run("INSERT INTO members (name, email) VALUES (%s, %s)", (name, email))
    return ""


def update_member(member_id, name, email):
    if run("SELECT 1 FROM members WHERE email=%s AND id<>%s", (email, member_id)):
        return "That email is already registered."
    run("UPDATE members SET name=%s, email=%s WHERE id=%s", (name, email, member_id))
    return ""


def delete_member(member_id):
    if run("SELECT 1 FROM loans WHERE member_id=%s AND NOT returned", (member_id,)):
        return "This member has books on loan and can't be deleted."
    run("DELETE FROM members WHERE id=%s", (member_id,))
    return ""


# issue / return
def issue_book(member_id, book_id):
    if not run("SELECT 1 FROM members WHERE id=%s", (member_id,)):
        return "No member with that ID."
    book = run("SELECT available FROM books WHERE id=%s", (book_id,))
    if not book:
        return "No book with that ID."
    if book[0][0] < 1:
        return "No copies of this book are available."
    if run("SELECT 1 FROM loans WHERE book_id=%s AND member_id=%s AND NOT returned", (book_id, member_id)):
        return "This member already has this book."
    run("INSERT INTO loans (book_id, member_id, due) VALUES (%s, %s, CURRENT_DATE + %s)",
        (book_id, member_id, LOAN_DAYS))
    run("UPDATE books SET available = available - 1 WHERE id=%s", (book_id,))
    return ""


def return_book(loan_id):
    loan = run("SELECT book_id FROM loans WHERE id=%s AND NOT returned", (loan_id,))
    if not loan:
        return "Loan not found or already returned."
    run("UPDATE loans SET returned=TRUE WHERE id=%s", (loan_id,))
    run("UPDATE books SET available = available + 1 WHERE id=%s", (loan[0][0],))
    return ""


# loans and reports
def active_loans():
    return run("""SELECT loans.id, books.title, members.name, loans.due
                  FROM loans JOIN books ON books.id = loans.book_id
                             JOIN members ON members.id = loans.member_id
                  WHERE NOT loans.returned ORDER BY loans.due""")


def overdue_loans():
    return run("""SELECT books.title, members.name, loans.due, CURRENT_DATE - loans.due
                  FROM loans JOIN books ON books.id = loans.book_id
                             JOIN members ON members.id = loans.member_id
                  WHERE NOT loans.returned AND loans.due < CURRENT_DATE ORDER BY loans.due""")


def available_books():
    return run("SELECT title, author, available FROM books WHERE available > 0 ORDER BY title")
