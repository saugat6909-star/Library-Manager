"""Library Manager - screens and buttons (tkinter).
login: admin / admin123"""

import tkinter as tk
from tkinter import messagebox, ttk

import psycopg2

import database as db

root = tk.Tk()
root.title("Library Manager")
root.geometry("900x560")

# Connect to PostgreSQL.
try:
    db.setup()
except psycopg2.Error as error:
    messagebox.showerror("Database error",
                         "Could not connect to PostgreSQL.\n\n"
                         "Check the settings at the top of database.py and that the server is running.\n\n"
                         + str(error))
    raise SystemExit

message = tk.Label(root, text="", anchor="w")      # the line for errors / confirmations
notebook = ttk.Notebook(root)                      # the row of tabs


# helpers
def say(text, good=False):
    """Show a message at the bottom: green if it went well, red if not."""
    if good:
        message.config(text=text, fg="green")
    else:
        message.config(text=text, fg="red")


def make_table(parent, columns):
    table = ttk.Treeview(parent, columns=columns, show="headings", height=10)
    for name in columns:
        table.heading(name, text=name)
        table.column(name, width=110)
    table.pack(fill="both", expand=True, pady=5)
    return table


def fill_table(table, rows):
    for item in table.get_children():              # remove the old rows
        table.delete(item)
    for row in rows:
        table.insert("", "end", iid=row[0], values=row)   # iid = the row's ID number


def add_field(frame, label_text, variable, column):
    ttk.Label(frame, text=label_text).grid(row=0, column=column * 2, padx=3)
    ttk.Entry(frame, textvariable=variable, width=13).grid(row=0, column=column * 2 + 1)


# BOOKS TAB
def load_books():
    fill_table(books_table, db.search_books(book_search_var.get()))


def check_book(title, author, isbn, category, copies):
    """Return a problem as text, or "" if the form is fine."""
    if title == "" or author == "" or isbn == "" or category == "" or copies == "":
        return "Fill in every box."
    if not copies.isdigit() or int(copies) < 1:
        return "Copies must be a whole number of 1 or more."
    if len(isbn) != 10 and len(isbn) != 13:
        return "ISBN must have 10 or 13 characters."
    return ""


def pick_book(event):
    """When a row is clicked, copy that book into the boxes so it can be edited."""
    selected = books_table.selection()
    if selected:
        book = db.get_book(int(selected[0]))
        title_var.set(book[1])
        author_var.set(book[2])
        isbn_var.set(book[3])
        category_var.set(book[4])
        copies_var.set(book[5])


def click_add_book():
    title = title_var.get().strip()
    author = author_var.get().strip()
    isbn = isbn_var.get().strip().replace("-", "")
    category = category_var.get().strip()
    copies = copies_var.get().strip()

    problem = check_book(title, author, isbn, category, copies)
    if problem == "":
        problem = db.add_book(title, author, isbn, category, int(copies))
    if problem == "":
        say("Book added.", True)
        load_books()
    else:
        say(problem)


def click_update_book():
    selected = books_table.selection()
    if not selected:
        say("Select a book first.")
        return
    title = title_var.get().strip()
    author = author_var.get().strip()
    isbn = isbn_var.get().strip().replace("-", "")
    category = category_var.get().strip()
    copies = copies_var.get().strip()

    problem = check_book(title, author, isbn, category, copies)
    if problem == "":
        problem = db.update_book(int(selected[0]), title, author, isbn, category, int(copies))
    if problem == "":
        say("Book updated.", True)
        load_books()
    else:
        say(problem)


def click_delete_book():
    selected = books_table.selection()
    if not selected:
        say("Select a book first.")
        return
    if messagebox.askyesno("Delete", "Delete this book?"):
        problem = db.delete_book(int(selected[0]))
        if problem == "":
            say("Book deleted.", True)
            load_books()
        else:
            say(problem)


books_tab = ttk.Frame(notebook, padding=8)
notebook.add(books_tab, text="Books")

book_search_var = tk.StringVar()
book_search_row = ttk.Frame(books_tab)
book_search_row.pack(fill="x")
ttk.Entry(book_search_row, textvariable=book_search_var, width=30).pack(side="left")
ttk.Button(book_search_row, text="Search", command=load_books).pack(side="left", padx=5)

books_table = make_table(books_tab, ["ID", "Title", "Author", "ISBN", "Category", "Copies", "Available"])
books_table.bind("<<TreeviewSelect>>", pick_book)

title_var = tk.StringVar()
author_var = tk.StringVar()
isbn_var = tk.StringVar()
category_var = tk.StringVar()
copies_var = tk.StringVar()
book_form = ttk.Frame(books_tab)
book_form.pack(fill="x")
add_field(book_form, "Title", title_var, 0)
add_field(book_form, "Author", author_var, 1)
add_field(book_form, "ISBN", isbn_var, 2)
add_field(book_form, "Category", category_var, 3)
add_field(book_form, "Copies", copies_var, 4)

book_buttons = ttk.Frame(books_tab)
book_buttons.pack(pady=6)
ttk.Button(book_buttons, text="Add", command=click_add_book).pack(side="left", padx=4)
ttk.Button(book_buttons, text="Update", command=click_update_book).pack(side="left", padx=4)
ttk.Button(book_buttons, text="Delete", command=click_delete_book).pack(side="left", padx=4)


# MEMBERS TAB
def load_members():
    fill_table(members_table, db.search_members(member_search_var.get()))


def check_member(name, email):
    if name == "" or email == "":
        return "Fill in name and email."
    if "@" not in email or "." not in email:
        return "Enter a valid email address."
    return ""


def pick_member(event):
    selected = members_table.selection()
    if selected:
        member = db.get_member(int(selected[0]))
        name_var.set(member[1])
        email_var.set(member[2])


def click_add_member():
    name = name_var.get().strip()
    email = email_var.get().strip()

    problem = check_member(name, email)
    if problem == "":
        problem = db.add_member(name, email)
    if problem == "":
        say("Member added.", True)
        load_members()
    else:
        say(problem)


def click_update_member():
    selected = members_table.selection()
    if not selected:
        say("Select a member first.")
        return
    name = name_var.get().strip()
    email = email_var.get().strip()

    problem = check_member(name, email)
    if problem == "":
        problem = db.update_member(int(selected[0]), name, email)
    if problem == "":
        say("Member updated.", True)
        load_members()
    else:
        say(problem)


def click_delete_member():
    selected = members_table.selection()
    if not selected:
        say("Select a member first.")
        return
    if messagebox.askyesno("Delete", "Delete this member?"):
        problem = db.delete_member(int(selected[0]))
        if problem == "":
            say("Member deleted.", True)
            load_members()
        else:
            say(problem)


members_tab = ttk.Frame(notebook, padding=8)
notebook.add(members_tab, text="Members")

member_search_var = tk.StringVar()
member_search_row = ttk.Frame(members_tab)
member_search_row.pack(fill="x")
ttk.Entry(member_search_row, textvariable=member_search_var, width=30).pack(side="left")
ttk.Button(member_search_row, text="Search", command=load_members).pack(side="left", padx=5)

members_table = make_table(members_tab, ["ID", "Name", "Email"])
members_table.bind("<<TreeviewSelect>>", pick_member)

name_var = tk.StringVar()
email_var = tk.StringVar()
member_form = ttk.Frame(members_tab)
member_form.pack(fill="x")
add_field(member_form, "Name", name_var, 0)
add_field(member_form, "Email", email_var, 1)

member_buttons = ttk.Frame(members_tab)
member_buttons.pack(pady=6)
ttk.Button(member_buttons, text="Add", command=click_add_member).pack(side="left", padx=4)
ttk.Button(member_buttons, text="Update", command=click_update_member).pack(side="left", padx=4)
ttk.Button(member_buttons, text="Delete", command=click_delete_member).pack(side="left", padx=4)


# ISSUE / RETURN TAB
def load_loans():
    fill_table(loans_table, db.active_loans())


def click_issue():
    member = member_id_var.get().strip()
    book = book_id_var.get().strip()
    if not member.isdigit() or not book.isdigit():
        say("Enter the member ID and book ID as numbers (see the Members and Books tabs).")
        return
    problem = db.issue_book(int(member), int(book))
    if problem == "":
        say(f"Book issued. It is due in {db.LOAN_DAYS} days.", True)
        load_loans()
    else:
        say(problem)


def click_return():
    selected = loans_table.selection()
    if not selected:
        say("Select a loan first.")
        return
    problem = db.return_book(int(selected[0]))
    if problem == "":
        say("Book returned.", True)
        load_loans()
    else:
        say(problem)


loans_tab = ttk.Frame(notebook, padding=8)
notebook.add(loans_tab, text="Issue / Return")

member_id_var = tk.StringVar()
book_id_var = tk.StringVar()
issue_row = ttk.Frame(loans_tab)
issue_row.pack(fill="x", pady=5)
ttk.Label(issue_row, text="Member ID").pack(side="left")
ttk.Entry(issue_row, textvariable=member_id_var, width=8).pack(side="left", padx=5)
ttk.Label(issue_row, text="Book ID").pack(side="left")
ttk.Entry(issue_row, textvariable=book_id_var, width=8).pack(side="left", padx=5)
ttk.Button(issue_row, text="Issue book", command=click_issue).pack(side="left", padx=5)

loans_table = make_table(loans_tab, ["Loan", "Book", "Member", "Due"])
ttk.Button(loans_tab, text="Return selected book", command=click_return).pack()


# REPORTS TAB
def show_report(title, lines):
    report_box.delete("1.0", "end")
    report_box.insert("end", f"{title} ({len(lines)})\n\n")
    for line in lines:
        report_box.insert("end", line + "\n")


def show_issued():
    lines = []
    for loan_id, title, member, due in db.active_loans():
        lines.append(f"{title}  -  {member}  (due {due})")
    show_report("Issued books", lines)


def show_overdue():
    lines = []
    for title, member, due, days_late in db.overdue_loans():
        lines.append(f"{title}  -  {member}  (due {due}, {days_late} days late)")
    show_report("Overdue books", lines)


def show_available():
    lines = []
    for title, author, available in db.available_books():
        lines.append(f"{title} by {author}  -  {available} available")
    show_report("Available books", lines)


reports_tab = ttk.Frame(notebook, padding=8)
notebook.add(reports_tab, text="Reports")

report_buttons = ttk.Frame(reports_tab)
report_buttons.pack(pady=6)
ttk.Button(report_buttons, text="Issued books", command=show_issued).pack(side="left", padx=4)
ttk.Button(report_buttons, text="Overdue books", command=show_overdue).pack(side="left", padx=4)
ttk.Button(report_buttons, text="Available books", command=show_available).pack(side="left", padx=4)
report_box = tk.Text(reports_tab, height=20)
report_box.pack(fill="both", expand=True)


# LOGIN AND MAIN WINDOW
def tab_changed(event):
    """Reload the data every time you switch tabs."""
    say("")
    tab = notebook.index("current")
    if tab == 0:
        load_books()
    elif tab == 1:
        load_members()
    elif tab == 2:
        load_loans()
    else:
        show_overdue()


def try_login():
    username = username_var.get().strip()
    if db.check_login(username, password_var.get()):
        login_error.config(text="")
        login_frame.pack_forget()                      # hide the login screen
        logged_in_label.config(text="Logged in as " + username)
        top_bar.pack(fill="x")                         # show the real app
        notebook.pack(fill="both", expand=True, padx=8, pady=4)
        message.pack(fill="x", padx=10, pady=4)
        say("")
        notebook.select(books_tab)
        load_books()
    else:
        login_error.config(text="Wrong username or password.")


def enter_pressed(event):
    try_login()


def logout():
    top_bar.pack_forget()                              # hide the app, show the login screen again
    notebook.pack_forget()
    message.pack_forget()
    password_var.set("")
    login_frame.pack(expand=True)


notebook.bind("<<NotebookTabChanged>>", tab_changed)

# top bar (shown after login)
top_bar = tk.Frame(root, bg="#1f3a5f", padx=10, pady=8)
tk.Label(top_bar, text="Library Manager", bg="#1f3a5f", fg="white", font=("TkDefaultFont", 14, "bold")).pack(side="left")
ttk.Button(top_bar, text="Logout", command=logout).pack(side="right")
logged_in_label = tk.Label(top_bar, text="", bg="#1f3a5f", fg="white")
logged_in_label.pack(side="right", padx=10)

# login screen (shown first)
login_frame = ttk.Frame(root, padding=40)
login_frame.pack(expand=True)
username_var = tk.StringVar()
password_var = tk.StringVar()
ttk.Label(login_frame, text="Library Manager", font=("TkDefaultFont", 18, "bold")).pack(pady=10)
ttk.Label(login_frame, text="Username").pack(anchor="w")
ttk.Entry(login_frame, textvariable=username_var, width=28).pack()
ttk.Label(login_frame, text="Password").pack(anchor="w", pady=(8, 0))
password_entry = ttk.Entry(login_frame, textvariable=password_var, show="*", width=28)
password_entry.pack()
password_entry.bind("<Return>", enter_pressed)
login_error = tk.Label(login_frame, text="", fg="red")
login_error.pack()
ttk.Button(login_frame, text="Log in", command=try_login).pack(pady=6)

root.mainloop()