import matplotlib.pyplot as plt
import streamlit as st
import pandas as pd
import os 

st.set_page_config(
    page_title="LibOS 2.0",
    page_icon="📚",
    layout="wide"
)

# Initialize processes
if "processes" not in st.session_state:
    st.session_state.processes = pd.DataFrame({
        "Process ID": ["P1", "P2", "P3", "P4", "P5", "P6"],
        "Process Name": [
            "Book Issuing",
            "Book Returning",
            "Book Searching",
            "Book Reservation",
            "Report Generation",
            "Database Backup"
        ],
        "Priority": [1, 1, 2, 2, 3, 3],
        "Burst Time": [4, 3, 2, 3, 5, 6],
        "Memory (MB)": [128, 128, 64, 64, 256, 256],
        "Status": ["Ready"] * 6
    })

if "next_pid" not in st.session_state:
    st.session_state.next_pid = 7

if "total_memory" not in st.session_state:
    st.session_state.total_memory = 1024

if "allocated_memory" not in st.session_state:
    st.session_state.allocated_memory = {}

if "resources" not in st.session_state:
    st.session_state.resources = {
        "Books": 100,
        "Computers": 5,
        "Scanners": 2,
        "Printers": 2
    }

if "resource_allocations" not in st.session_state:
    st.session_state.resource_allocations = []

if "book_lock" not in st.session_state:
    st.session_state.book_lock = None

if "book_copies" not in st.session_state:
    st.session_state.book_copies = 1

if "sync_logs" not in st.session_state:
    st.session_state.sync_logs = []

if "io_devices" not in st.session_state:
    st.session_state.io_devices = {
        "Barcode Scanner": None,
        "Printer": None,
        "RFID Reader": None
    }

if "io_queue" not in st.session_state:
    st.session_state.io_queue = []

if "io_logs" not in st.session_state:
    st.session_state.io_logs = []

storage_folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library_files")

os.makedirs(storage_folder, exist_ok=True)

if "logged_user" not in st.session_state:
    st.session_state.logged_user = None

if "user_role" not in st.session_state:
    st.session_state.user_role = None

if "security_logs" not in st.session_state:
    st.session_state.security_logs = []

users = {
    "admin": {
        "password": "admin123",
        "role": "Librarian"
    },
    "student": {
        "password": "student 123",
        "role": "Student"
    }
}


# Shared kernel helpers
if "failed_devices" not in st.session_state:
    st.session_state.failed_devices = set()
if "memory_wait" not in st.session_state:
    st.session_state.memory_wait = set()

S = st.session_state
# Library book storage
BOOK_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "books.csv"
)

if not os.path.exists(BOOK_FILE):
    books = pd.DataFrame({
        "Book ID": ["B001", "B002", "B003", "B004", "B005"],
        "Title": [
            "Operating System Concepts",
            "Python Programming",
            "Data Structures",
            "Database Management",
            "Computer Networks"
        ],
        "Category": [
            "Operating Systems",
            "Programming",
            "Programming",
            "Database",
            "Networking"
        ],
        "Total Copies": [5, 8, 6, 4, 3],
        "Available Copies": [5, 8, 6, 4, 3]
    })

    books.to_csv(BOOK_FILE, index=False)

def load_books():
    return pd.read_csv(BOOK_FILE)

def save_books(books):
    books.to_csv(BOOK_FILE, index=False)

# Student storage
STUDENT_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "students.csv"
)

if not os.path.exists(STUDENT_FILE):
    students = pd.DataFrame({
        "Student ID": ["S001", "S002", "S003", "S004"],
        "Name": ["Divya", "Rahul", "Rohan", "Vishnu"],
        "Department": ["MCA", "BCA", "MCA", "BBA"]
    })

    students.to_csv(STUDENT_FILE, index=False)

def load_students():
    return pd.read_csv(STUDENT_FILE, dtype={"Student ID": str})

def save_students(students):
    students.to_csv(STUDENT_FILE, index=False)

from datetime import date, timedelta

# Transaction storage
TRANSACTION_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "transactions.csv"
)

if not os.path.exists(TRANSACTION_FILE):
    transactions = pd.DataFrame(columns=[
        "Transaction ID",
        "Student ID",
        "Student Name",
        "Book ID",
        "Book Title",
        "Issue Date",
        "Due Date",
        "Return Date",
        "Status"
    ])

    transactions.to_csv(TRANSACTION_FILE, index=False)

def load_transactions():
    return pd.read_csv(
        TRANSACTION_FILE,
        dtype=str,
        keep_default_na=False
    )

def save_transactions(transactions):
    transactions.to_csv(TRANSACTION_FILE, index=False)

# Reservation storage
RESERVATION_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "reservations.csv"
)

if not os.path.exists(RESERVATION_FILE):
    reservations = pd.DataFrame(columns=[
        "Reservation ID",
        "Student ID",
        "Student Name",
        "Book ID",
        "Book Title",
        "Reservation Date",
        "Status"
    ])

    reservations.to_csv(RESERVATION_FILE, index=False)

def load_reservations():
    return pd.read_csv(
        RESERVATION_FILE,
        dtype=str,
        keep_default_na=False
    )

def save_reservations(reservations):
    reservations.to_csv(RESERVATION_FILE, index=False)

def set_status(pid, status):
    S.processes.loc[S.processes["Process ID"] == pid, "Status"] = status

def allocate_ram(pid):
    if pid in S.allocated_memory:
        return True
    required = int(S.processes.loc[S.processes["Process ID"] == pid, "Memory (MB)"].iloc[0])
    if required > S.total_memory - sum(S.allocated_memory.values()):
        return False
    S.allocated_memory[pid] = required
    return True

def io_pending(pid):
    return pid in S.io_devices.values() or any(r["Process ID"] == pid for r in S.io_queue)

def dispatch_device(device):
    if device in S.failed_devices or S.io_devices[device] is not None:
        return
    for request in list(S.io_queue):
        if request["Device"] == device:
            S.io_queue.remove(request)
            pid = request["Process ID"]
            S.io_devices[device] = pid
            S.io_logs.append(f"{pid} acquired {device}")
            break

def terminate(pid):
    set_status(pid, "Terminated")
    S.allocated_memory.pop(pid, None)
    S.memory_wait.discard(pid)
    S.resource_allocations[:] = [a for a in S.resource_allocations if a["Process ID"] != pid]
    S.io_queue[:] = [r for r in S.io_queue if r["Process ID"] != pid]
    for device in S.io_devices:
        if S.io_devices[device] == pid:
            S.io_devices[device] = None
            dispatch_device(device)

def require_admin():
    if S.user_role != "Librarian":
        st.error("Access denied. Log in as Librarian in Security.")
        st.stop()


# LIBOS CUSTOM UI
st.markdown("""
<style>

    .stApp {
        background-color: #f1f5f9;
        color: #0f172a;
    }

    [data-testid="stSidebar"] {
        background-color: #0f172a;
    }

    [data-testid="stSidebar"] * {
        color: #f8fafc !important;
    }

    h1, h2, h3 {
        color: #0f172a;
        font-weight: 700;
    }

    [data-testid="stMetric"] {
        background-color: #ffffff;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        border-left: 5px solid #2563eb;
        box-shadow: 0 4px 10px rgba(0,0,0,0.06);
    }

    [data-testid="stMetric"] * {
        color: #0f172a !important;
    }

    .stButton > button {
        background-color: #2563eb;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
    }

    .stButton > button:hover {
        background-color: #1d4ed8;
        color: white;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid #cbd5e1;
        border-radius: 10px;
        overflow: hidden;
    }

    .block-container {
        padding-top: 2rem;
    }

</style>
""", unsafe_allow_html=True)


st.title("📚 LibOS 2.o")
st.subheader("Smart Library Management and Analytics System")

st.sidebar.title("Control Panel")
st.sidebar.caption(f"Role: {S.user_role or 'Guest'}")
st.caption("Integrated Library Management, Analytics and OS Simulation Platform")

menu = st.sidebar.radio(
    "Select Module",
    [
        "Dashboard",
        "Book Management",
        "Student Management",
        "Book Issue and Return",
        "Book Reservations",
        "Process Management",
        "CPU Scheduling",
        "Memory Management",
        "Resource Management",
        "Synchronization",
        "I/O Management",
        "File Management",
        "Security",
        "Unexpected Constraints"
    ]
)

# DASHBOARD
if menu == "Dashboard":

    st.header("System Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Active Processes",
        len(st.session_state.processes[
            st.session_state.processes["Status"] != "Terminated"
        ])
    )

    col2.metric("Free RAM", f"{S.total_memory - sum(S.allocated_memory.values())} / {S.total_memory} MB")
    col3.metric("Available Books", S.resources["Books"] - sum(a["Quantity"] for a in S.resource_allocations if a["Resource"] == "Books"))
    col4.metric("System Status", "Degraded" if S.failed_devices or S.total_memory < 1024 else "Online")
    st.progress(sum(S.allocated_memory.values()) / S.total_memory)
    st.caption("RAM utilization")

    st.subheader("Process Control Block (PCB)")

    st.dataframe(
        st.session_state.processes,
        use_container_width=True,
        hide_index=True
    )

    st.success("LibOS initialized successfully!")

# BOOK MANAGEMENT
elif menu == "Book Management":

    st.header("📚 Book Management")
    st.caption("Manage and search library book records")

    books = load_books()

    col1, col2, col3 = st.columns(3)

    col1.metric("Book Titles", len(books))
    col2.metric("Total Copies", int(books["Total Copies"].sum()))
    col3.metric("Available Copies", int(books["Available Copies"].sum()))

    st.divider()

    st.subheader("Search Books")

    search = st.text_input("Enter book title or ID")

    category = st.selectbox(
        "Filter by Category",
        ["All"] + books["Category"].unique().tolist()
    )

    filtered = books.copy()

    if search:
        filtered = filtered[
            filtered["Title"].str.contains(
                search, case=False, regex=False
            ) |
            filtered["Book ID"].str.contains(
                search, case=False, regex=False
            )
        ]

    if category != "All":
        filtered = filtered[
            filtered["Category"] == category
        ]

    st.dataframe(filtered, hide_index=True)

    st.divider()

    st.subheader("Add New Book")

    if S.user_role == "Librarian":

        book_id = st.text_input("Book ID")
        title = st.text_input("Book Title")

        book_category = st.selectbox(
            "Book Category",
            [
                "Programming",
                "Operating Systems",
                "Database",
                "Networking",
                "Mathematics",
                "Literature",
                "Others"
            ]
        )

        copies = st.number_input(
            "Number of Copies",
            min_value=1,
            max_value=100,
            step=1
        )

        if st.button("Add Book"):

            book_id = book_id.strip().upper()
            title = title.strip()

            if not book_id or not title:
                st.warning("Enter all required details.")

            elif book_id in books["Book ID"].values:
                st.error("Book ID already exists!")

            else:
                new_book = pd.DataFrame([{
                    "Book ID": book_id,
                    "Title": title,
                    "Category": book_category,
                    "Total Copies": copies,
                    "Available Copies": copies
                }])

                books = pd.concat(
                    [books, new_book],
                    ignore_index=True
                )

                save_books(books)
                st.rerun()

    else:
        st.info("Log in as Librarian to add books.")

# STUDENT MANAGEMENT
elif menu == "Student Management":

    st.header("🎓 Student Management")
    st.caption("Register and manage library members")

    require_admin()

    students = load_students()

    col1, col2 = st.columns(2)

    col1.metric("Registered Students", len(students))
    col2.metric(
        "Departments",
        students["Department"].nunique()
    )

    st.divider()

    st.subheader("Register New Student")

    student_id = st.text_input("Student ID")
    student_name = st.text_input("Student Name")

    department = st.selectbox(
        "Department",
        ["MCA", "BCA", "BBA", "MBA", "BSc", "MSc", "Others"]
    )

    if st.button("Register Student"):

        student_id = student_id.strip().upper()
        student_name = student_name.strip()

        if not student_id or not student_name:
            st.warning("Enter all required details.")

        elif student_id in students["Student ID"].values:
            st.error("Student ID already exists!")

        else:
            new_student = pd.DataFrame([{
                "Student ID": student_id,
                "Name": student_name,
                "Department": department
            }])

            students = pd.concat(
                [students, new_student],
                ignore_index=True
            )

            save_students(students)
            st.rerun()

    st.divider()

    st.subheader("Registered Students")

    search = st.text_input("Search by student name or ID")

    filtered = students.copy()

    if search:
        filtered = filtered[
            filtered["Name"].str.contains(
                search, case=False, regex=False, na=False
            ) |
            filtered["Student ID"].str.contains(
                search, case=False, regex=False, na=False
            )
        ]

    st.dataframe(filtered, hide_index=True)

    st.download_button(
        "Download Student Records",
        students.to_csv(index=False),
        file_name="student_records.csv",
        mime="text/csv"
    )

# BOOK ISSUE AND RETURN
elif menu == "Book Issue and Return":

    st.header("📖 Book Issue and Return")
    st.caption("Manage library borrowing transactions")

    require_admin()

    books = load_books()
    students = load_students()
    transactions = load_transactions()

    active = transactions[
        transactions["Status"] == "Issued"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Transactions", len(transactions))
    col2.metric("Currently Issued", len(active))
    col3.metric(
        "Returned Books",
        len(transactions) - len(active)
    )

    st.divider()

    operation = st.radio(
        "Select Operation",
        ["Issue Book", "Return Book"],
        horizontal=True
    )

    # ISSUE BOOK
    if operation == "Issue Book":

        available = books[
            books["Available Copies"] > 0
        ]

        if available.empty or students.empty:
            st.warning("No available books or students.")

        else:

            student = st.selectbox(
                "Select Student",
                students.index,
                format_func=lambda i:
                students.loc[i, "Name"]
                + " - " + students.loc[i, "Student ID"]
            )

            book = st.selectbox(
                "Select Book",
                available.index,
                format_func=lambda i:
                books.loc[i, "Title"]
            )

            issue_date = st.date_input(
                "Issue Date",
                value=date.today(),
                max_value=date.today()
            )

            duration = st.slider(
                "Borrowing Period (Days)",
                1, 30, 14
            )

            due_date = issue_date + timedelta(days=duration)

            st.info(f"Return Due Date: {due_date}")

            if st.button("Issue Book"):

                student_id = students.loc[student, "Student ID"]
                book_id = str(books.loc[book, "Book ID"])

                duplicate = active[
                    (active["Student ID"] == student_id) &
                    (active["Book ID"] == book_id)
                ]

                if not duplicate.empty:
                    st.warning("Student already has this book.")

                else:

                    new_transaction = pd.DataFrame([{
                        "Transaction ID": "T" + str(
                            len(transactions) + 1
                        ).zfill(3),
                        "Student ID": student_id,
                        "Student Name": students.loc[student, "Name"],
                        "Book ID": book_id,
                        "Book Title": books.loc[book, "Title"],
                        "Issue Date": str(issue_date),
                        "Due Date": str(due_date),
                        "Return Date": "",
                        "Status": "Issued"
                    }])

                    transactions = pd.concat(
                        [transactions, new_transaction],
                        ignore_index=True
                    )

                    books.loc[book, "Available Copies"] -= 1

                    save_books(books)
                    save_transactions(transactions)

                    st.rerun()

    # RETURN BOOK
    elif operation == "Return Book":

        if active.empty:
            st.info("No borrowed books to return.")

        else:

            selected = st.selectbox(
                "Select Borrowed Book",
                active.index,
                format_func=lambda i:
                active.loc[i, "Book Title"]
                + " - " + active.loc[i, "Student Name"]
            )

            if st.button("Confirm Return"):

                book_id = transactions.loc[
                    selected, "Book ID"
                ]

                books.loc[
                    books["Book ID"].astype(str) == book_id,
                    "Available Copies"
                ] += 1

                transactions.loc[
                    selected, "Status"
                ] = "Returned"

                transactions.loc[
                    selected, "Return Date"
                ] = str(date.today())

                save_books(books)
                save_transactions(transactions)

                st.rerun()

    st.divider()

    st.subheader("Transaction History")

    st.dataframe(transactions, hide_index=True)

    st.download_button(
        "Download Transaction Report",
        transactions.to_csv(index=False),
        file_name="transaction_report.csv",
        mime="text/csv"
    ) 

# BOOK RESERVATIONS
elif menu == "Book Reservations":

    st.header("📅 Book Reservations")
    st.caption("Manage book requests and FIFO waiting lists")

    require_admin()

    books = load_books()
    students = load_students()
    reservations = load_reservations()
    transactions = load_transactions()

    waiting = reservations[
        reservations["Status"] == "Waiting"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Reservations", len(reservations))
    col2.metric("Waiting Requests", len(waiting))
    col3.metric(
        "Fulfilled Requests",
        len(reservations[
            reservations["Status"] == "Fulfilled"
        ])
    )

    st.divider()

    st.subheader("Reserve a Book")

    unavailable = books[
        books["Available Copies"] == 0
    ]

    if unavailable.empty:
        st.info("All book titles currently have available copies.")

    elif students.empty:
        st.warning("No registered students.")

    else:

        student = st.selectbox(
            "Select Student",
            students.index,
            format_func=lambda i:
            students.loc[i, "Name"]
        )

        book = st.selectbox(
            "Select Unavailable Book",
            unavailable.index,
            format_func=lambda i:
            books.loc[i, "Title"]
        )

        if st.button("Reserve Book"):

            student_id = students.loc[student, "Student ID"]
            book_id = str(books.loc[book, "Book ID"])

            duplicate = waiting[
                (waiting["Student ID"] == student_id) &
                (waiting["Book ID"] == book_id)
            ]

            borrowed = transactions[
                (transactions["Student ID"] == student_id) &
                (transactions["Book ID"] == book_id) &
                (transactions["Status"] == "Issued")
            ]

            if not duplicate.empty:
                st.warning("Reservation already exists.")

            elif not borrowed.empty:
                st.warning("Student already has this book.")

            else:

                new_reservation = pd.DataFrame([{
                    "Reservation ID": "R" + str(
                        len(reservations) + 1
                    ).zfill(3),
                    "Student ID": student_id,
                    "Student Name": students.loc[student, "Name"],
                    "Book ID": book_id,
                    "Book Title": books.loc[book, "Title"],
                    "Reservation Date": str(date.today()),
                    "Status": "Waiting"
                }])

                reservations = pd.concat(
                    [reservations, new_reservation],
                    ignore_index=True
                )

                save_reservations(reservations)
                st.rerun()

    st.divider()

    st.subheader("Reservation Waiting List")

    st.dataframe(waiting, hide_index=True)

    st.subheader("Manage Reservations")

    if not waiting.empty:

        selected = st.selectbox(
            "Select Reservation",
            waiting.index,
            format_func=lambda i:
            waiting.loc[i, "Reservation ID"] + " - " +
            waiting.loc[i, "Student Name"] + " - " +
            waiting.loc[i, "Book Title"]
        )

        book_id = waiting.loc[selected, "Book ID"]

        matching = books[
            books["Book ID"].astype(str) == book_id
        ]

        queue = waiting[
            waiting["Book ID"] == book_id
        ]

        if not matching.empty:

            copies = int(
                matching["Available Copies"].iloc[0]
            )

            st.write("Available Copies:", copies)

            if st.button("Fulfill Reservation"):

                if copies == 0:
                    st.warning("Book is still unavailable.")

                elif selected != queue.index[0]:
                    st.warning("Fulfill the earliest reservation first.")

                else:

                    student_id = waiting.loc[selected, "Student ID"]

                    borrowed = transactions[
                        (transactions["Student ID"] == student_id) &
                        (transactions["Book ID"] == book_id) &
                        (transactions["Status"] == "Issued")
                    ]

                    if not borrowed.empty:
                        st.warning("Student already has this book.")

                    else:

                        new_transaction = pd.DataFrame([{
                            "Transaction ID": "T" + str(
                                len(transactions) + 1
                            ).zfill(3),
                            "Student ID": student_id,
                            "Student Name": waiting.loc[selected, "Student Name"],
                            "Book ID": book_id,
                            "Book Title": waiting.loc[selected, "Book Title"],
                            "Issue Date": str(date.today()),
                            "Due Date": str(date.today() + timedelta(days=14)),
                            "Return Date": "",
                            "Status": "Issued"
                        }])

                        transactions = pd.concat(
                            [transactions, new_transaction],
                            ignore_index=True
                        )

                        books.loc[
                            matching.index,
                            "Available Copies"
                        ] -= 1

                        reservations.loc[
                            selected, "Status"
                        ] = "Fulfilled"

                        save_books(books)
                        save_transactions(transactions)
                        save_reservations(reservations)

                        st.rerun()

        if st.button("Cancel Reservation"):

            reservations.loc[
                selected, "Status"
            ] = "Cancelled"

            save_reservations(reservations)
            st.rerun()

    else:
        st.info("No pending reservations.")

    st.divider()

    st.subheader("Reservation History")

    st.dataframe(reservations, hide_index=True)

# PROCESS MANAGEMENT
elif menu == "Process Management":

    st.header("Process Management")

    st.subheader("Create New Process")

    name = st.selectbox(
        "Process Name",
        [
            "Book Issuing",
            "Book Returning",
            "Book Searching",
            "Book Reservation",
            "Report Generation",
            "Database Backup"
        ]
    )

    priority = st.selectbox("Priority (1 = Highest)", [1, 2, 3])

    burst = st.number_input(
        "Burst Time",
        min_value=1,
        max_value=20
    )

    memory = st.number_input(
        "Memory Required (MB)",
        min_value=32,
        max_value=1024,
        step=32
    )

    if st.button("Create Process"):

        new_process = pd.DataFrame([{
            "Process ID": "P" + str(st.session_state.next_pid),
            "Process Name": name,
            "Priority": priority,
            "Burst Time": burst,
            "Memory (MB)": memory,
            "Status": "Ready"
        }])

        st.session_state.processes = pd.concat(
            [st.session_state.processes, new_process],
            ignore_index=True
        )

        st.session_state.next_pid += 1

        st.success("Process created successfully!")

    st.divider()

    st.subheader("Manage Processes")

    pid = st.selectbox(
        "Select Process",
        st.session_state.processes["Process ID"]
    )

    index = st.session_state.processes[
        st.session_state.processes["Process ID"] == pid
    ].index[0]

    status = st.session_state.processes.loc[index, "Status"]

    st.write("Current Status:", status)

    col1, col2, col3, col4 = st.columns(4)

    if col1.button("Execute"):
        if status == "Ready":
            if "Running" in st.session_state.processes["Status"].values:
                    st.warning("CPU is busy!")

            else:
                required = int(
                    st.session_state.processes.loc[index, "Memory (MB)"]
                )

                allocated = st.session_state.allocated_memory

                available = (
                    st.session_state.total_memory
                    - sum(allocated.values())
                )

                if pid not in allocated and required > available:
                    st.error("Insufficient RAM to execute process!")

                else:
                    if pid not in allocated:
                        allocated[pid] = required

                    st.session_state.processes.loc[
                        index, "Status"
                    ] = "Running"

                    st.rerun()

        else:
            st.warning("Only ready processes can execute.")

    if col2.button("Block"):

        if status == "Running":
            st.session_state.processes.loc[index, "Status"] = "Waiting"
            st.rerun()
        else:
            st.warning("Only running processes can be blocked.")

    if col3.button("Resume"):

        if status == "Waiting":
            if io_pending(pid):
                st.warning("Complete pending I/O first.")
            elif not allocate_ram(pid):
                st.error("Insufficient RAM.")
            else:
                S.memory_wait.discard(pid)
                set_status(pid, "Ready")
                st.rerun()
        else:
            st.warning("Only waiting processes can resume.")

    if col4.button("Terminate"):

        if status != "Terminated":
            terminate(pid)
            st.rerun()

    st.subheader("Updated Process Control Block")

    st.dataframe(
        st.session_state.processes,
        use_container_width=True,
        hide_index=True
    )


# CPU SCHEDULING
elif menu == "CPU Scheduling":

    st.header("CPU Scheduling")
    st.caption("Batch scheduling preview: all ready processes arrive at time zero. Use Process Management for live execution and RAM allocation.")

    algorithm = st.selectbox(
        "Select Scheduling Algorithm",
        ["FCFS", "Priority Scheduling", "Round Robin"]
    )

    if algorithm == "Round Robin":
        quantum = st.number_input(
            "Time Quantum",
            min_value=1,
            max_value=10,
            value=2
        )

    processes = st.session_state.processes[
        st.session_state.processes["Status"] == "Ready"
    ].copy()

    st.subheader("Ready Queue")
    st.dataframe(processes, hide_index=True)

    if st.button("Run CPU Scheduler"):

        if processes.empty:
            st.warning("No ready processes available.")

        elif "Running" in st.session_state.processes["Status"].values:
            st.warning("CPU is busy. Block or terminate the running process first.")

        else:

            if algorithm == "Priority Scheduling":
                processes = processes.sort_values(
                    "Priority", kind="stable"
                )

            time = 0
            gantt = []
            results = []
            completion = {}

            if algorithm in ["FCFS", "Priority Scheduling"]:

                for _, p in processes.iterrows():

                    pid = p["Process ID"]
                    burst = p["Burst Time"]

                    gantt.append((pid, time, burst))

                    time += burst
                    completion[pid] = time

            else:

                remaining = dict(zip(
                    processes["Process ID"],
                    processes["Burst Time"]
                ))

                while any(v > 0 for v in remaining.values()):

                    for pid in remaining:

                        if remaining[pid] > 0:

                            duration = min(
                                quantum, remaining[pid]
                            )

                            gantt.append(
                                (pid, time, duration)
                            )

                            time += duration
                            remaining[pid] -= duration

                            if remaining[pid] == 0:
                                completion[pid] = time

            for _, p in processes.iterrows():

                pid = p["Process ID"]
                burst = p["Burst Time"]

                turnaround = completion[pid]
                waiting = turnaround - burst

                results.append({
                    "Process ID": pid,
                    "Process Name": p["Process Name"],
                    "Burst Time": burst,
                    "Completion Time": completion[pid],
                    "Waiting Time": waiting,
                    "Turnaround Time": turnaround
                })

            result_df = pd.DataFrame(results)

            st.subheader("Scheduling Results")
            st.dataframe(result_df, hide_index=True)

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Average Waiting Time",
                round(result_df["Waiting Time"].mean(), 2)
            )

            col2.metric(
                "Average Turnaround Time",
                round(result_df["Turnaround Time"].mean(), 2)
            )

            col3.metric("Total Execution Time", time)

            st.subheader("Gantt Chart")

            fig, ax = plt.subplots(figsize=(12, 2))

            colors = plt.get_cmap("tab10")

            process_colors = {
                pid: colors(i % 10)
                for i, pid in enumerate(processes["Process ID"])
            }

            for pid, start, duration in gantt:

                ax.barh(
                    0, duration,
                    left=start,
                    color=process_colors[pid],
                    edgecolor="black"
                )

                ax.text(
                    start + duration / 2,
                    0,
                    pid,
                    ha="center",
                    va="center"
                )

            ax.set_yticks([])
            ax.set_xticks(
                sorted(set(
                    [0] + [
                        start + duration
                        for pid, start, duration in gantt
                    ]
                ))
            )

            ax.set_xlabel("CPU Time")
            ax.set_title(algorithm)

            st.pyplot(fig)
            plt.close(fig)

            st.success("CPU scheduling completed!")


# MEMORY MANAGEMENT
elif menu == "Memory Management":

    st.header("Memory Management")

    total = st.session_state.total_memory
    allocated = st.session_state.allocated_memory

    # Release memory of terminated processes
    active = st.session_state.processes[
        st.session_state.processes["Status"] != "Terminated"
    ]

    for pid in list(allocated):
        if pid not in active["Process ID"].values:
            del allocated[pid]

    used = sum(allocated.values())
    available = total - used

    col1, col2, col3 = st.columns(3)

    col1.metric("Total RAM", f"{total} MB")
    col2.metric("Allocated RAM", f"{used} MB")
    col3.metric("Available RAM", f"{available} MB")

    st.subheader("Memory Utilization")

    st.progress(used / total)

    st.write(
        f"Memory utilization: {used / total * 100:.2f}%"
    )

    st.divider()

    st.subheader("Allocate Memory")

    if not active.empty:

        pid = st.selectbox(
            "Select Process",
            active["Process ID"]
        )

        required = int(active.loc[
            active["Process ID"] == pid,
            "Memory (MB)"
        ].iloc[0])

        st.write("Memory Required:", required, "MB")

        if st.button("Allocate Memory"):

            if pid in allocated:
                st.warning("Memory already allocated!")

            elif required > available:
                st.error("Insufficient memory!")

            else:
                allocated[pid] = required
                st.rerun()

    else:
        st.info("No active processes available.")

    st.subheader("Deallocate Memory")

    if allocated:

        release_pid = st.selectbox(
            "Select Process to Release",
            list(allocated.keys())
        )

        if st.button("Release Memory"):
            if S.processes.loc[S.processes["Process ID"] == release_pid, "Status"].iloc[0] == "Running":
                st.warning("Block or terminate the running process first.")
            else:
                del allocated[release_pid]
                st.rerun()

    else:
        st.info("No memory allocated.")

    st.subheader("Memory Allocation Table")

    memory_df = pd.DataFrame(
        list(allocated.items()),
        columns=["Process ID", "Allocated Memory (MB)"]
    )

    st.dataframe(memory_df, hide_index=True)

    st.subheader("RAM Distribution")

    fig, ax = plt.subplots(figsize=(5, 3))

    ax.pie(
        [used, available],
        labels=["Allocated", "Available"],
        autopct="%1.1f%%",
        colors=["#ef4444", "#22c55e"]
    )

    st.pyplot(fig)
    plt.close(fig)


# RESOURCE MANAGEMENT
elif menu == "Resource Management":

    st.header("Resource Management")
    require_admin()

    resources = st.session_state.resources
    allocations = st.session_state.resource_allocations

    st.subheader("Available System Resources")

    cols = st.columns(4)

    for i, (name, total) in enumerate(resources.items()):

        used = sum(
            a["Quantity"] for a in allocations
            if a["Resource"] == name
        )

        cols[i].metric(name, total - used)

    st.divider()

    st.subheader("Allocate Resource")

    active = st.session_state.processes[
        st.session_state.processes["Status"] != "Terminated"
    ]

    if not active.empty:

        pid = st.selectbox(
            "Select Process",
            active["Process ID"]
        )

        resource = st.selectbox(
            "Select Resource",
            list(resources.keys())
        )

        quantity = st.number_input(
            "Quantity",
            min_value=1,
            max_value=100
        )

        used = sum(
            a["Quantity"] for a in allocations
            if a["Resource"] == resource
        )

        available = resources[resource] - used

        st.write("Available Quantity:", available)

        if st.button("Allocate Resource"):

            if quantity > available:
                st.error("Insufficient resources!")

            else:
                allocations.append({
                    "Process ID": pid,
                    "Resource": resource,
                    "Quantity": quantity
                })

                st.rerun()

    else:
        st.info("No active processes available.")

    st.divider()

    st.subheader("Release Resource")

    if allocations:

        selected = st.selectbox(
            "Select Allocation",
            range(len(allocations)),
            format_func=lambda i: (
                allocations[i]["Process ID"] + " - " +
                allocations[i]["Resource"] + " - " +
                str(allocations[i]["Quantity"])
            )
        )

        if st.button("Release Resource"):
            allocations.pop(selected)
            st.rerun()

    else:
        st.info("No resources allocated.")

    st.subheader("Resource Allocation Table")

    st.dataframe(
        pd.DataFrame(
            allocations,
            columns=[
                "Process ID",
                "Resource",
                "Quantity"
            ]
        ),
        hide_index=True
    )

    st.subheader("Resource Utilization")

    for name, total in resources.items():

        used = sum(
            a["Quantity"] for a in allocations
            if a["Resource"] == name
        )

        st.write(f"{name}: {used}/{total} allocated")

        st.progress(used / total)


# SYNCHRONIZATION
elif menu == "Synchronization":

    st.header("Process Synchronization")

    st.subheader("Mutex Lock Simulation")
    st.caption("Independent single-copy demonstration; not a real concurrent lock.")

    st.write("Shared Resource: Operating System Concepts")

    col1, col2 = st.columns(2)

    col1.metric(
        "Available Copies",
        st.session_state.book_copies
    )

    col2.metric(
        "Mutex Status",
        "Locked" if st.session_state.book_lock else "Unlocked"
    )

    st.write(
        "Lock Owner:",
        st.session_state.book_lock or "None"
    )

    st.divider()

    student = st.selectbox(
        "Select Student",
        ["Rahul", "Divya", "Rohan", "Vishnu"]
    )

    if st.button("Request Book"):

        if st.session_state.book_lock is not None:

            st.warning(
                f"{student} must wait. Resource is locked!"
            )

            st.session_state.sync_logs.append(
                f"{student}: Waiting for lock"
            )

        elif st.session_state.book_copies == 0:

            st.error("Book unavailable!")

            st.session_state.sync_logs.append(
                f"{student}: Book unavailable"
            )

        else:

            st.session_state.book_lock = student

            st.session_state.sync_logs.append(
                f"{student}: Mutex acquired"
            )

            st.rerun()

    if st.button("Complete Book Issue"):

        if st.session_state.book_lock == student:

            st.session_state.book_copies -= 1

            st.session_state.book_lock = None

            st.session_state.sync_logs.append(
                f"{student}: Book issued and mutex released"
            )

            st.rerun()

        else:

            st.error("Only the lock owner can issue the book.")

    if st.button("Reset Simulation"):

        st.session_state.book_lock = None
        st.session_state.book_copies = 1
        st.session_state.sync_logs = []

        st.rerun()

    st.divider()

    st.subheader("Synchronization Logs")

    for log in st.session_state.sync_logs:
        st.write(log)


# I/O MANAGEMENT
elif menu == "I/O Management":

    st.header("Input/Output Management")

    devices = st.session_state.io_devices
    queue = st.session_state.io_queue
    logs = st.session_state.io_logs

    st.subheader("Device Status")

    cols = st.columns(3)

    for i, (device, owner) in enumerate(devices.items()):

        cols[i].metric(
            device,
            "Failed" if device in S.failed_devices else ("Available" if owner is None else "Busy")
        )

        cols[i].write(
            "Process: " + (owner or "None")
        )

    st.divider()

    st.subheader("Request I/O Device")

    active = st.session_state.processes[
        st.session_state.processes["Status"] != "Terminated"
    ]

    if not active.empty:

        pid = st.selectbox(
            "Select Process",
            active["Process ID"]
        )

        device = st.selectbox(
            "Select I/O Device",
            list(devices.keys())
        )

        if st.button("Request Device"):

            request = {
                "Process ID": pid,
                "Device": device
            }

            if devices[device] == pid or request in queue:

                st.warning("Request already exists!")

            elif devices[device] is None and device not in S.failed_devices:

                set_status(pid, "Waiting")
                devices[device] = pid

                logs.append(
                    f"{pid} acquired {device}"
                )

                st.rerun()

            else:

                queue.append(request)
                set_status(pid, "Waiting")

                logs.append(
                    f"{pid} waiting for {device}"
                )

                st.rerun()

    else:
        st.info("No active processes available.")

    st.divider()

    st.subheader("Complete I/O Operation")

    selected = st.selectbox(
        "Select Device to Release",
        list(devices.keys())
    )

    if st.button("Complete I/O"):

        if selected in S.failed_devices:
            st.error("Device failed. Restore it first.")
        elif devices[selected] is None:

            st.warning("Device is already available!")

        else:

            logs.append(
                f"{devices[selected]} completed I/O on {selected}"
            )

            finished = devices[selected]
            devices[selected] = None
            dispatch_device(selected)
            if not io_pending(finished) and finished not in S.memory_wait:
                set_status(finished, "Ready")

            st.rerun()

    st.subheader("I/O Waiting Queue")

    st.dataframe(
        pd.DataFrame(
            queue,
            columns=["Process ID", "Device"]
        ),
        hide_index=True
    )

    st.subheader("I/O Operation Logs")

    for log in logs:
        st.write(log)


# FILE MANAGEMENT
elif menu == "File Management":

    st.header("File Management")
    require_admin()

    files = [
        f for f in os.listdir(storage_folder)
        if f.endswith(".txt")
        and os.path.isfile(os.path.join(storage_folder, f))
    ]

    total_size = sum(
        os.path.getsize(os.path.join(storage_folder, f))
        for f in files
    )

    col1, col2 = st.columns(2)

    col1.metric("Total Files", len(files))
    col2.metric("Storage Used", f"{total_size} Bytes")

    st.divider()

    operation = st.selectbox(
        "Select File Operation",
        ["Create", "Read", "Update", "Delete"]
    )

    # CREATE FILE
    if operation == "Create":

        filename = st.text_input("Enter File Name")
        content = st.text_area("Enter File Content")

        if st.button("Create File"):

            if not filename.strip():
                st.warning("Enter a valid file name.")

            elif not filename.replace("_", "").replace("-", "").isalnum():
                st.error("Use only letters, numbers, underscores or hyphens.")

            else:

                path = os.path.join(
                    storage_folder, filename + ".txt"
                )

                if os.path.exists(path):
                    st.error("File already exists!")

                else:

                    with open(path, "w", encoding="utf-8") as file:
                        file.write(content)

                    st.rerun()

    # READ, UPDATE AND DELETE
    else:

        if not files:

            st.info("No files available.")

        else:

            selected = st.selectbox(
                "Select File", files
            )

            path = os.path.join(
                storage_folder, selected
            )

            if operation == "Read":

                if st.button("Read File"):

                    with open(path, "r", encoding="utf-8") as file:
                        st.code(file.read(), language="text")

            elif operation == "Update":

                with open(path, "r", encoding="utf-8") as file:
                    old_content = file.read()

                new_content = st.text_area(
                    "Update Content",
                    value=old_content,
                    key="update_" + selected
                )

                if st.button("Update File"):

                    with open(path, "w", encoding="utf-8") as file:
                        file.write(new_content)

                    st.success("File updated successfully!")

            elif operation == "Delete":

                confirm = st.checkbox("Confirm deletion")

                if st.button("Delete File", disabled=not confirm):

                    os.remove(path)
                    st.rerun()

    st.divider()

    st.subheader("File Directory")

    file_data = []

    for filename in os.listdir(storage_folder):

        path = os.path.join(
            storage_folder, filename
        )

        if filename.endswith(".txt") and os.path.isfile(path):

            file_data.append({
                "File Name": filename,
                "File Type": "Text File",
                "Size (Bytes)": os.path.getsize(path)
            })

    st.dataframe(
        pd.DataFrame(
            file_data,
            columns=[
                "File Name",
                "File Type",
                "Size (Bytes)"
            ]
        ),
        hide_index=True
    )


# SECURITY MANAGEMENT
elif menu == "Security":

    st.header("Security Management")

    st.subheader("User Authentication")

    if st.session_state.logged_user is None:

        username = st.text_input("Username")

        password = st.text_input(
            "Password",
            type="password"
        )

        if st.button("Login"):

            username = username.strip().lower()
            if (
                username in users
                and users[username]["password"] == password
            ):

                st.session_state.logged_user = username

                st.session_state.user_role = (
                    users[username]["role"]
                )

                st.session_state.security_logs.append(
                    f"{username}: Login successful"
                )

                st.rerun()

            else:

                st.error("Invalid username or password!")

                st.session_state.security_logs.append(
                    f"{username}: Login failed"
                )

    else:

        role = st.session_state.user_role

        st.success("Authentication successful!")

        col1, col2 = st.columns(2)

        col1.metric(
            "Logged-in User",
            st.session_state.logged_user
        )

        col2.metric("User Role", role)

        st.divider()

        st.subheader("Access Control")

        action = st.selectbox(
            "Select Operation",
            [
                "Search Books",
                "Request Books",
                "Read Files",
                "Create Files",
                "Update Files",
                "Delete Files",
                "Manage Resources"
            ]
        )

        if st.button("Check Permission"):

            if role == "Librarian" or action in [
                "Search Books",
                "Request Books"
            ]:

                st.success("Access Granted!")

                st.session_state.security_logs.append(
                    f"{role}: {action} - Access Granted"
                )

            else:

                st.error("Access Denied!")

                st.session_state.security_logs.append(
                    f"{role}: {action} - Access Denied"
                )

        if st.button("Logout"):

            st.session_state.security_logs.append(
                f"{st.session_state.logged_user}: Logged out"
            )

            st.session_state.logged_user = None
            st.session_state.user_role = None

            st.rerun()

    st.divider()

    st.subheader("Security Audit Logs")

    if st.session_state.security_logs:

        for log in st.session_state.security_logs:
            st.write(log)

    else:
        st.info("No security events recorded.")


# UNEXPECTED CONSTRAINTS
elif menu == "Unexpected Constraints":

    st.header("Unexpected Constraints Simulation")
    require_admin()

    st.write(
        "Simulate disruptive situations and observe "
        "how LibOS responds."
    )

    scenario = st.selectbox(
        "Select Unexpected Situation",
        [
            "RAM Failure",
            "High Priority Process Arrival",
            "Resource Shortage",
            "Printer Failure",
            "Unauthorized Access"
        ]
    )

    # RAM FAILURE
    if scenario == "RAM Failure":

        st.subheader("Memory Failure Simulation")

        st.write("Normal RAM Capacity: 1024 MB")
        st.write(f"Current RAM capacity: {S.total_memory} MB")

        if st.button("Simulate RAM Failure"):

            st.session_state.total_memory = 512

            allocated = st.session_state.allocated_memory

            processes = st.session_state.processes

            priorities = dict(zip(
                processes["Process ID"],
                processes["Priority"]
            ))

            released = []

            for pid in sorted(
                allocated,
                key=lambda p: priorities.get(p, 3),
                reverse=True
            ):

                if sum(allocated.values()) <= 512:
                    break

                released.append(pid)
                S.memory_wait.add(pid)
                del allocated[pid]

                processes.loc[
                    processes["Process ID"] == pid,
                    "Status"
                ] = "Waiting"

            st.error("RAM capacity reduced by 50%!")

            st.success(
                "Memory manager released lower-priority "
                "process allocations."
            )

            st.write("Suspended Processes:", released)

            st.write(
                "Allocated RAM:",
                sum(allocated.values()),
                "MB"
            )

        if st.button("Restore RAM"):

            st.session_state.total_memory = 1024

            st.success("RAM capacity restored to 1024 MB.")

    # HIGH PRIORITY PROCESS
    elif scenario == "High Priority Process Arrival":

        st.subheader("CPU Preemption Simulation")

        st.write(
            "An urgent library request arrives while "
            "normal processes are executing."
        )

        if st.button("Simulate Urgent Request"):

            processes = st.session_state.processes

            running = processes[
                processes["Status"] == "Running"
            ]

            if S.total_memory - sum(S.allocated_memory.values()) < 64:
                st.error("Urgent request cannot be admitted: insufficient RAM. Release memory and retry.")
                st.stop()

            if not running.empty:

                processes.loc[
                    processes["Status"] == "Running",
                    "Status"
                ] = "Ready"

                st.warning(
                    "Current running process preempted."
                )

            pid = "P" + str(st.session_state.next_pid)

            new_process = pd.DataFrame([{
                "Process ID": pid,
                "Process Name": "Urgent Library Request",
                "Priority": 0,
                "Burst Time": 2,
                "Memory (MB)": 64,
                "Status": "Running"
            }])

            st.session_state.processes = pd.concat(
                [processes, new_process],
                ignore_index=True
            )

            S.allocated_memory[pid] = 64
            st.session_state.next_pid += 1

            st.success(
                f"{pid} assigned to CPU immediately."
            )

        st.dataframe(
            st.session_state.processes,
            hide_index=True
        )

    # RESOURCE SHORTAGE
    elif scenario == "Resource Shortage":

        st.subheader("Resource Shortage Simulation")

        resource = st.selectbox(
            "Select Resource",
            list(st.session_state.resources.keys())
        )

        if st.button("Simulate Resource Shortage"):

            total = st.session_state.resources[resource]

            used = sum(
                a["Quantity"]
                for a in st.session_state.resource_allocations
                if a["Resource"] == resource
            )

            available = total - used
            requested = available + 1

            st.write("Available:", available)
            st.write("Requested:", requested)

            st.error("Resource request denied!")

            st.success(
                "Existing allocations are protected. "
                "The new request must wait or retry."
            )

    # PRINTER FAILURE
    elif scenario == "Printer Failure":

        st.subheader("I/O Device Failure Simulation")

        st.write("Printer status:", "Failed" if "Printer" in S.failed_devices else "Online")
        if st.button("Simulate Printer Failure"):

            S.failed_devices.add("Printer")
            owner = st.session_state.io_devices["Printer"]

            if owner is not None:

                st.session_state.io_queue.insert(0, {
                    "Process ID": owner,
                    "Device": "Printer"
                })

                st.session_state.io_devices["Printer"] = None

            st.error("Printer failure detected!")

            st.warning(
                "Interrupted print requests are retained "
                "in the waiting queue."
            )

        if st.button("Restore Printer"):

            S.failed_devices.discard("Printer")
            dispatch_device("Printer")

            st.success("Printer recovery simulated.")

    # UNAUTHORIZED ACCESS
    elif scenario == "Unauthorized Access":

        st.subheader("Security Threat Simulation")

        st.write(
            "A student attempts to delete confidential "
            "library records."
        )

        if st.button("Simulate Unauthorized Access"):

            st.error("Unauthorized access detected!")

            st.session_state.security_logs.append(
                "Student: Unauthorized deletion attempt denied"
            )

            st.success(
                "Access denied. Security event recorded."
            )

    st.divider()

    st.subheader("System Recovery Strategy")

    st.info(
        "LibOS uses priority scheduling, resource "
        "allocation checks, memory management, "
        "I/O queues and access control to respond "
        "to disruptive situations."
    )

else:
    st.header(menu)
    st.info("Module under development.")

