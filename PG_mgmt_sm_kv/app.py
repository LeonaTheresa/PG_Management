



import streamlit as st
import sqlite3

# ---------------- DATABASE SETUP ----------------
conn = sqlite3.connect("pg.db", check_same_thread=False)
cur = conn.cursor()

# Users table: tenant or owner
cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT,
    role TEXT,
    room_no TEXT
)
""")

# Tenant details
cur.execute("""
CREATE TABLE IF NOT EXISTS tenants(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    room_no TEXT UNIQUE,
    contact TEXT
)
""")

# Rent table
cur.execute("""
CREATE TABLE IF NOT EXISTS rent(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_name TEXT,
    month TEXT,
    status TEXT,
    UNIQUE (tenant_name, month)
)
""")

# Complaints table
cur.execute("""
CREATE TABLE IF NOT EXISTS complaints(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    room_no TEXT,
    issue TEXT,
    status TEXT
)
""")
conn.commit()

# ---------------- SESSION STATE ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.user = None
    st.session_state.room_no = None

# ---------------- LOGIN PAGE ----------------
def login():
    st.title("PG Management System Login")
    role = st.selectbox("Login as", ["Owner", "Tenant"])
    username = st.text_input("Username")
    password = st.text_input("Password", type="password", placeholder="Enter password")

    if st.button("Login"):
        if role == "Owner":
            if username == "admin" and password == "admin123":
                st.session_state.logged_in = True
                st.session_state.role = "Owner"
                st.session_state.user = username
                st.success("Owner login successful")
            else:
                st.error("Invalid Owner credentials")
        else:
            user = cur.execute(
                "SELECT username, password, room_no FROM users WHERE username=? AND role='Tenant'",
                (username,)
            ).fetchone()
            if user and user[1] == password:
                st.session_state.logged_in = True
                st.session_state.role = "Tenant"
                st.session_state.user = username
                st.session_state.room_no = user[2]
                st.success(f"Tenant login successful (Room {user[2]})")
            else:
                st.error("Invalid Tenant credentials")

# ---------------- LOGOUT ----------------
def logout():
    st.session_state.logged_in = False
    st.session_state.role = None
    st.session_state.user = None
    st.session_state.room_no = None
    st.rerun()

# ---------------- APP ----------------
if not st.session_state.logged_in:
    login()
else:
    st.sidebar.button("Logout", on_click=logout)
    st.title(" PG Management System")

    # -------- TENANT PANEL --------
    if st.session_state.role == "Tenant":
        st.header(" Submit Complaint")
        room = st.session_state.room_no
        issue = st.text_area("Describe the issue")

        if st.button("Submit Complaint"):
            if not issue:
                st.warning("Please enter the issue")
            else:
                cur.execute(
                    "INSERT INTO complaints VALUES (NULL, ?, ?, ?)",
                    (room, issue.strip().lower(), "Open")
                )
                conn.commit()
                st.success("Complaint submitted!")

        # View tenant's complaints
        st.subheader(" Your Complaints")
        complaints = cur.execute(
            "SELECT issue, status FROM complaints WHERE room_no=?",
            (room,)
        ).fetchall()

        if complaints:
            # Count repeated issues among all open complaints
            all_open_issues = [c[0] for c in cur.execute("SELECT issue FROM complaints WHERE status='Open'").fetchall()]
            issue_count = {i: all_open_issues.count(i) for i in set(all_open_issues)}

            for issue_text, status in complaints:
                is_repeated = issue_count.get(issue_text, 0) > 1
                if is_repeated:
                    st.markdown(f"<span style='color:red;font-weight:bold'>{issue_text.capitalize()}</span> - {status}", unsafe_allow_html=True)
                else:
                    st.markdown(f"{issue_text.capitalize()} - {status}")
        else:
            st.info("No complaints submitted yet.")

    # -------- OWNER PANEL --------
    else:
        menu = st.sidebar.selectbox(
            "Menu",
            ["Tenant Management", "Rent Tracking", "Maintenance Requests"]
        )

        # ---------------- TENANT MANAGEMENT ----------------
        if menu == "Tenant Management":
            st.header(" Tenant Management")

            st.subheader(" Add Tenant")
            name = st.text_input("Tenant Name")
            room = st.text_input("Room Number")
            contact = st.text_input("Contact Number")
            tenant_password = st.text_input("Password for Tenant", type="password")

            if st.button("Add Tenant"):
                if not name or not room or not contact or not tenant_password:
                    st.warning("Fill all fields")
                else:
                    existing = cur.execute(
                        "SELECT * FROM tenants WHERE room_no=?",
                        (room,)
                    ).fetchone()
                    if existing:
                        st.error("Room already occupied")
                    else:
                        cur.execute(
                            "INSERT INTO tenants VALUES (NULL, ?, ?, ?)",
                            (name, room, contact)
                        )
                        # Add user login
                        cur.execute(
                            "INSERT INTO users (username, password, role, room_no) VALUES (?, ?, 'Tenant', ?)",
                            (name, tenant_password, room)
                        )
                        conn.commit()
                        st.success("Tenant added successfully")

            st.subheader(" All Tenants")
            # st.write("      Name     |      Room No.         |      Contact       |         Action      ")
            # st.write("      ---      |      ---              | ---                |          ---        ")
            # coln1, coln2, coln3, coln4, coln5 = st.columns([3, 2, 3, 3, 2])

            # coln1.write("Name")
            # coln2.write("Room No.")
            # coln3.write("Contact")
            # coln4.write("Caution Deposit")
            # coln5.write("Action")
            coln1, coln2, coln3, coln4 = st.columns([3, 2, 2, 1])

            coln1.write("Name")
            coln2.write("Room No.")
            coln3.write("Contact")
            coln4.write("Action")


            tenants = cur.execute(
                "SELECT id, name, room_no, contact FROM tenants"
            ).fetchall()

            if tenants:
                for tid, name, room_no, contact in tenants:
                    col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
                    with col1:
                        st.write(name)
                    with col2:
                        st.write(room_no)
                    with col3:
                        st.write(contact)
                    with col4:
                        if st.button("🗑️ Delete", key=f"del_tenant_{tid}"):
                            # Delete tenant from tenants table
                            cur.execute("DELETE FROM tenants WHERE id=?", (tid,))
                            # Delete tenant login from users table
                            cur.execute("DELETE FROM users WHERE username=?", (name,))
                            # Delete their rent records
                            cur.execute("DELETE FROM rent WHERE tenant_name=?", (name,))
                            # Delete their complaints
                            cur.execute("DELETE FROM complaints WHERE room_no=?", (room_no,))
                            conn.commit()
                            st.success(f"Tenant {name} deleted successfully")
                            st.rerun()
            else:
                st.info("No tenants added yet.")

            

        # ---------------- RENT TRACKING ----------------
        elif menu == "Rent Tracking":
            st.header(" Month-wise Rent Tracking")
            month = st.text_input("Enter Month (Eg: Jan 2025)")
            if month:
                tenants = cur.execute("SELECT name FROM tenants").fetchall()
                tenant_names = [t[0] for t in tenants]

                if tenant_names:
                    st.subheader(f" Rent Status for {month}")
                    for tenant_name in tenant_names:
                        record = cur.execute(
                            "SELECT status FROM rent WHERE tenant_name=? AND month=?",
                            (tenant_name, month)
                        ).fetchone()

                        if not record:
                            cur.execute(
                                "INSERT INTO rent (tenant_name, month, status) VALUES (?, ?, ?)",
                                (tenant_name, month, "Pending")
                            )
                            conn.commit()
                            current_status = "Pending"
                        else:
                            current_status = record[0]

                        col1, col2, col3 = st.columns([3, 2, 2])
                        with col1:
                            st.write(f" {tenant_name}")
                        with col2:
                            status = st.selectbox(
                                "Status",
                                ["Paid", "Pending"],
                                index=0 if current_status == "Paid" else 1,
                                key=f"status_{tenant_name}_{month}"
                            )
                            if status != current_status:
                                cur.execute(
                                    "UPDATE rent SET status=? WHERE tenant_name=? AND month=?",
                                    (status, tenant_name, month)
                                )
                                conn.commit()
                        with col3:
                            if st.button("🗑️ Delete", key=f"del_{tenant_name}_{month}"):
                                cur.execute(
                                    "DELETE FROM rent WHERE tenant_name=? AND month=?",
                                    (tenant_name, month)
                                )
                                conn.commit()
                                st.warning(f"Deleted rent record for {tenant_name}")
                                st.rerun()

                        if status == "Pending":
                            st.markdown(f"<span style='color:red;font-weight:bold'>{status}</span>", unsafe_allow_html=True)
                        else:
                            st.markdown(f"<span style='color:green;font-weight:bold'>{status}</span>", unsafe_allow_html=True)

                        st.divider()

        # ---------------- MAINTENANCE REQUESTS ----------------
        elif menu == "Maintenance Requests":
            st.header(" Maintenance Requests")
            st.subheader(" Open Complaints")

            complaints = cur.execute(
                "SELECT id, room_no, issue FROM complaints WHERE status='Open'"
            ).fetchall()

            if not complaints:
                st.info("No open complaints")
            else:
                all_issues = [c[2] for c in complaints]
                issue_count = {i: all_issues.count(i) for i in set(all_issues)}

                for cid, room_no, issue in complaints:
                    is_repeated = issue_count[issue] > 1
                    col1, col2, col3 = st.columns([2, 6, 2])
                    with col1:
                        st.write(f" Room {room_no}")
                    with col2:
                        if is_repeated:
                            st.markdown(f"<span style='color:red;font-weight:bold'>{issue.capitalize()}</span>", unsafe_allow_html=True)
                        else:
                            st.write(issue.capitalize())
                    with col3:
                        if st.button("✅ Close", key=f"close_{cid}"):
                            cur.execute(
                                "UPDATE complaints SET status='Closed' WHERE id=?",
                                (cid,)
                            )
                            conn.commit()
                            st.rerun()
                    st.divider()

