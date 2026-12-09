"""Second-hand Book Exchange (PY-064) - Python Hackathon A.Y. 2026-27
Run with:  streamlit run app.py
"""
import hashlib
import json
import uuid
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

DB_FILE = Path("books.json")
SEMESTERS = [1, 2, 3, 4, 5, 6, 7, 8]
OPEN_LIBRARY_SEARCH = "https://openlibrary.org/search.json"


# ---------- Auth & JSON storage ----------
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def load_db() -> dict:
    if DB_FILE.exists():
        try:
            data = json.loads(DB_FILE.read_text(encoding="utf-8"))
            data.setdefault("books", [])
            data.setdefault("demand", {})
            data.setdefault("users", {})
            data.setdefault("requests", [])
            return data
        except json.JSONDecodeError:
            pass
    return {
        "books": [
            {
                "id": "b101a001",
                "title": "Introduction to Algorithms",
                "subject": "Data Structures",
                "semester": 3,
                "price": 350.0,
                "seller": "Aarav Sharma",
                "status": "available",
                "available_from": date.today().isoformat(),
                "listed_at": "2026-12-01T10:30:00",
                "author": "Thomas H. Cormen, Charles E. Leiserson",
                "year": 1990,
                "pages": 1292,
            },
            {
                "id": "b101a002",
                "title": "Operating System Concepts",
                "subject": "Operating Systems",
                "semester": 4,
                "price": 280.0,
                "seller": "Priya Nair",
                "status": "available",
                "available_from": date.today().isoformat(),
                "listed_at": "2026-12-03T14:15:00",
                "author": "Abraham Silberschatz, Peter Baer Galvin",
                "year": 1983,
                "pages": 944,
            },
            {
                "id": "b101a003",
                "title": "Database System Concepts",
                "subject": "Database Management",
                "semester": 5,
                "price": 250.0,
                "seller": "Rohan Verma",
                "status": "reserved",
                "reserved_by": "Demo Student",
                "reserved_at": "2026-12-08T09:00:00",
                "pickup_date": date.today().isoformat(),
                "available_from": "2026-12-02",
                "listed_at": "2026-12-02T11:45:00",
                "author": "Abraham Silberschatz, Henry F. Korth",
                "year": 1986,
                "pages": 1376,
            },
            {
                "id": "b101a004",
                "title": "Computer Networks",
                "subject": "Computer Networks",
                "semester": 5,
                "price": 220.0,
                "seller": "Sneha Patel",
                "status": "available",
                "available_from": date.today().isoformat(),
                "listed_at": "2026-12-05T16:20:00",
                "author": "Andrew S. Tanenbaum",
                "year": 1981,
                "pages": 960,
            },
            {
                "id": "b101a005",
                "title": "Clean Code",
                "subject": "Software Engineering",
                "semester": 6,
                "price": 300.0,
                "seller": "Vikram Rao",
                "status": "available",
                "available_from": date.today().isoformat(),
                "listed_at": "2026-12-07T12:10:00",
                "author": "Robert C. Martin",
                "year": 2008,
                "pages": 464,
            },
            {
                "id": "b101a006",
                "title": "Higher Engineering Mathematics",
                "subject": "Mathematics",
                "semester": 1,
                "price": 180.0,
                "seller": "Ananya Iyer",
                "status": "sold",
                "available_from": "2026-11-20",
                "listed_at": "2026-11-20T09:30:00",
                "sold_at": "2026-12-04T17:00:00",
                "author": "B.S. Grewal",
                "year": 1965,
                "pages": 1200,
            },
        ],
        "demand": {
            "Data Structures": 4,
            "Operating Systems": 3,
            "Database Management": 2,
        },
        "requests": [
            {
                "id": "r101a001",
                "title": "Design Patterns",
                "subject": "Software Engineering",
                "semester": 6,
                "max_price": 300.0,
                "needed_by": date.today().isoformat(),
                "requested_by": "Demo Student",
                "created_at": "2026-12-08T15:00:00",
            }
        ],
        "users": {
            "student": {
                "name": "Demo Student",
                "password_hash": hash_password("student123"),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
        },
    }


def save_db(db: dict) -> None:
    DB_FILE.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")


def bump_demand(db: dict, subject: str, amount: int = 1) -> None:
    key = subject.strip().title()
    if key:
        db["demand"][key] = db["demand"].get(key, 0) + amount


# ---------- Open Library (level up) ----------
def fetch_book_details(title: str) -> dict:
    """Return cover/author/year/pages for a title, or {} if nothing found."""
    try:
        resp = requests.get(
            OPEN_LIBRARY_SEARCH,
            params={
                "title": title,
                "limit": 1,
                "fields": "title,author_name,first_publish_year,cover_i,number_of_pages_median",
            },
            timeout=8,
        )
        resp.raise_for_status()
        docs = resp.json().get("docs", [])
    except (requests.RequestException, ValueError):
        return {}
    if not docs:
        return {}
    d = docs[0]
    cover = f"https://covers.openlibrary.org/b/id/{d['cover_i']}-M.jpg" if d.get("cover_i") else ""
    return {
        "cover_url": cover,
        "author": ", ".join(d.get("author_name", [])[:2]),
        "year": d.get("first_publish_year"),
        "pages": d.get("number_of_pages_median"),
    }


# ---------- UI helpers ----------
STATUS_BADGE = {"available": "🟢 Available", "reserved": "🟡 Reserved", "sold": "🔴 Sold"}


def format_date(iso_str: str | None) -> str:
    if not iso_str:
        return "-"
    try:
        return datetime.fromisoformat(iso_str).strftime("%d %b %Y")
    except ValueError:
        return iso_str[:10]


def render_book_card(db: dict, book: dict, key_prefix: str) -> None:
    with st.container(border=True):
        c_img, c_info, c_act = st.columns([1, 3, 2])
        with c_img:
            if book.get("cover_url"):
                st.image(book["cover_url"], width=100)
            else:
                st.markdown("📘")
        with c_info:
            st.markdown(f"**{book['title']}**  \n{STATUS_BADGE[book['status']]}")
            meta = f"{book['subject']} · Semester {book['semester']} · ₹{book['price']:.0f}"
            st.caption(meta)
            date_parts = [f"Seller: {book['seller']}", f"Listed: {format_date(book.get('listed_at'))}"]
            if book.get("available_from"):
                date_parts.append(f"Available from: {format_date(book['available_from'])}")
            st.caption(" · ".join(date_parts))
            extra = []
            if book.get("author"):
                extra.append(f"by {book['author']}")
            if book.get("year"):
                extra.append(f"first published {book['year']}")
            if book.get("pages"):
                extra.append(f"{book['pages']} pages")
            if extra:
                st.caption(" · ".join(extra))
            if book["status"] == "reserved":
                res_info = f"Reserved by: {book.get('reserved_by', '-')}"
                if book.get("reserved_at"):
                    res_info += f" on {format_date(book['reserved_at'])}"
                if book.get("pickup_date"):
                    res_info += f" · Pickup: {format_date(book['pickup_date'])}"
                st.caption(res_info)
            elif book["status"] == "sold" and book.get("sold_at"):
                st.caption(f"Sold on: {format_date(book['sold_at'])}")
        with c_act:
            bid = book["id"]
            current_user = st.session_state.get("user", {})
            default_buyer = current_user.get("name", "")
            if book["status"] == "available":
                buyer = st.text_input("Your name", value=default_buyer, key=f"{key_prefix}_buyer_{bid}")
                pickup_dt = st.date_input(
                    "Pickup date", value=date.today(), min_value=date.today(), key=f"{key_prefix}_pickup_{bid}"
                )
                if st.button("Reserve", key=f"{key_prefix}_res_{bid}", use_container_width=True):
                    if buyer.strip():
                        book["status"] = "reserved"
                        book["reserved_by"] = buyer.strip()
                        book["reserved_at"] = datetime.now().isoformat(timespec="seconds")
                        book["pickup_date"] = pickup_dt.isoformat()
                        bump_demand(db, book["subject"])
                        save_db(db)
                        st.rerun()
                    else:
                        st.warning("Enter your name to reserve.")
            if book["status"] == "reserved":
                if st.button("Cancel reservation", key=f"{key_prefix}_can_{bid}", use_container_width=True):
                    book["status"] = "available"
                    book.pop("reserved_by", None)
                    book.pop("reserved_at", None)
                    book.pop("pickup_date", None)
                    save_db(db)
                    st.rerun()
            if book["status"] in ("available", "reserved"):
                if st.button("Mark sold", key=f"{key_prefix}_sold_{bid}", use_container_width=True):
                    book["status"] = "sold"
                    book["sold_at"] = datetime.now().isoformat(timespec="seconds")
                    save_db(db)
                    st.rerun()


# ---------- Pages ----------
def page_login(db: dict) -> None:
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.subheader("🔐 Student Login")
        tab_login, tab_reg = st.tabs(["Login", "Register"])

        with tab_login:
            with st.form("login_form"):
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", type="primary", use_container_width=True)
            if submitted:
                uname = username.strip().lower()
                user = db["users"].get(uname)
                if user and user["password_hash"] == hash_password(password):
                    st.session_state["user"] = {"username": uname, "name": user["name"]}
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
            st.caption("Demo account: username **student** · password **student123**")

        with tab_reg:
            with st.form("register_form"):
                full_name = st.text_input("Full name *")
                new_user = st.text_input("Username *")
                new_pass = st.text_input("Password *", type="password")
                confirm_pass = st.text_input("Confirm password *", type="password")
                reg_submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)
            if reg_submitted:
                uname = new_user.strip().lower()
                if not all([full_name.strip(), uname, new_pass]):
                    st.error("Please fill in all required fields.")
                elif len(new_pass) < 4:
                    st.error("Password must be at least 4 characters.")
                elif new_pass != confirm_pass:
                    st.error("Passwords do not match.")
                elif uname in db["users"]:
                    st.error("Username already exists.")
                else:
                    db["users"][uname] = {
                        "name": full_name.strip(),
                        "password_hash": hash_password(new_pass),
                        "created_at": datetime.now().isoformat(timespec="seconds"),
                    }
                    save_db(db)
                    st.session_state["user"] = {"username": uname, "name": full_name.strip()}
                    st.rerun()


def page_browse(db: dict) -> None:
    st.subheader("🔍 Find a book")
    books = db["books"]
    subjects = sorted({b["subject"] for b in books})

    with st.form("search_form"):
        c1, c2, c3, c4 = st.columns([2, 1.5, 1.5, 1])
        subject_q = c1.text_input("Subject", placeholder="e.g. Data Structures")
        sem_q = c2.selectbox("Semester", ["Any"] + SEMESTERS)
        date_from = c3.date_input("Listed from", value=None)
        show_all = c4.checkbox("Include sold", value=False)
        submitted = st.form_submit_button("Search", type="primary")

    if subjects:
        st.caption("Subjects listed: " + ", ".join(subjects))

    if submitted and subject_q.strip():
        bump_demand(db, subject_q)  # a search for a subject counts as demand
        save_db(db)

    results = []
    for b in books:
        if not show_all and b["status"] == "sold":
            continue
        if subject_q.strip() and subject_q.strip().lower() not in b["subject"].lower():
            continue
        if sem_q != "Any" and b["semester"] != sem_q:
            continue
        if date_from and b.get("listed_at", "")[:10] < date_from.isoformat():
            continue
        results.append(b)

    st.write(f"**{len(results)}** book(s) found")
    if not books:
        st.info("No books listed yet. Use the **List a book** page to add the first one.")
    for b in results:
        render_book_card(db, b, "browse")


def page_list(db: dict) -> None:
    st.subheader("📚 List a book")
    default_seller = st.session_state.get("user", {}).get("name", "")
    with st.form("list_form", clear_on_submit=True):
        title = st.text_input("Book title *")
        c1, c2 = st.columns(2)
        subject = c1.text_input("Subject *")
        semester = c2.selectbox("Semester *", SEMESTERS)
        c3, c4, c5 = st.columns(3)
        price = c3.number_input("Price (₹) *", min_value=0.0, step=10.0, value=100.0)
        seller = c4.text_input("Seller name *", value=default_seller)
        available_from = c5.date_input("Available from *", value=date.today())
        use_api = st.checkbox("Fetch cover & details from Open Library", value=True)
        submitted = st.form_submit_button("List book", type="primary")

    if submitted:
        if not all([title.strip(), subject.strip(), seller.strip()]):
            st.error("Please fill in title, subject and seller name.")
            return
        book = {
            "id": uuid.uuid4().hex[:8],
            "title": title.strip(),
            "subject": subject.strip().title(),
            "semester": semester,
            "price": float(price),
            "seller": seller.strip(),
            "status": "available",
            "available_from": available_from.isoformat(),
            "listed_at": datetime.now().isoformat(timespec="seconds"),
        }
        if use_api:
            with st.spinner("Contacting Open Library..."):
                details = fetch_book_details(book["title"])
            if details:
                book.update(details)
                st.success("Book listed with details from Open Library.")
            else:
                st.warning("Book listed, but Open Library details could not be fetched.")
        else:
            st.success("Book listed.")
        db["books"].append(book)
        save_db(db)


def page_my_books(db: dict) -> None:
    st.subheader("👤 My Activity")
    user_name = st.session_state.get("user", {}).get("name", "").strip().lower()
    my_listings = [b for b in db["books"] if b.get("seller", "").strip().lower() == user_name]
    my_reserved = [
        b for b in db["books"]
        if b.get("status") == "reserved" and b.get("reserved_by", "").strip().lower() == user_name
    ]

    tab_sell, tab_res = st.tabs([f"My Listings ({len(my_listings)})", f"My Reservations ({len(my_reserved)})"])
    with tab_sell:
        if not my_listings:
            st.info("You haven't listed any books yet.")
        for b in my_listings:
            render_book_card(db, b, "my_sell")
    with tab_res:
        if not my_reserved:
            st.info("You have no active reservations.")
        for b in my_reserved:
            render_book_card(db, b, "my_res")


def page_requests(db: dict) -> None:
    st.subheader("🙋 Book Requests")
    st.caption("Looking for a specific textbook? Post a request so seniors know what to list.")
    default_user = st.session_state.get("user", {}).get("name", "")

    with st.form("book_request_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        req_title = c1.text_input("Book title *")
        req_subject = c2.text_input("Subject *")
        c3, c4, c5 = st.columns(3)
        req_sem = c3.selectbox("Semester *", SEMESTERS, key="req_sem")
        req_budget = c4.number_input("Max budget (₹)", min_value=0.0, step=10.0, value=250.0)
        needed_by = c5.date_input("Needed by", value=date.today(), min_value=date.today())
        req_submitted = st.form_submit_button("Post request", type="primary")

    if req_submitted:
        if not all([req_title.strip(), req_subject.strip()]):
            st.error("Please enter both book title and subject.")
        else:
            db["requests"].append(
                {
                    "id": uuid.uuid4().hex[:8],
                    "title": req_title.strip(),
                    "subject": req_subject.strip().title(),
                    "semester": req_sem,
                    "max_price": float(req_budget),
                    "needed_by": needed_by.isoformat(),
                    "requested_by": default_user or "Anonymous",
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                }
            )
            bump_demand(db, req_subject)
            save_db(db)
            st.success("Book request posted!")
            st.rerun()

    reqs = db.get("requests", [])
    if not reqs:
        st.info("No open book requests yet.")
        return
    for r in reqs:
        with st.container(border=True):
            c_info, c_act = st.columns([4, 1])
            with c_info:
                st.markdown(f"**{r['title']}**")
                st.caption(
                    f"{r['subject']} · Semester {r['semester']} · Max ₹{r['max_price']:.0f} · "
                    f"Needed by: {format_date(r.get('needed_by'))}"
                )
                st.caption(f"Requested by: {r['requested_by']} · Posted: {format_date(r.get('created_at'))}")
            with c_act:
                if st.button("Mark fulfilled", key=f"req_done_{r['id']}", use_container_width=True):
                    db["requests"] = [item for item in db["requests"] if item["id"] != r["id"]]
                    save_db(db)
                    st.rerun()


def page_manage(db: dict) -> None:
    st.subheader("🛠️ All listings")
    if not db["books"]:
        st.info("Nothing listed yet.")
        return
    status_filter = st.multiselect(
        "Status", ["available", "reserved", "sold"], default=["available", "reserved"]
    )
    for b in db["books"]:
        if b["status"] in status_filter:
            render_book_card(db, b, "manage")


def page_report(db: dict) -> None:
    st.subheader("📈 Most-wanted subjects")
    st.caption("Demand = number of reservations + subject searches.")
    demand = db["demand"]
    if not demand:
        st.info("No demand data yet. Search for subjects or reserve a book.")
        return
    df = (
        pd.DataFrame({"Subject": list(demand.keys()), "Requests": list(demand.values())})
        .sort_values("Requests", ascending=False)
        .reset_index(drop=True)
    )
    df.index += 1
    st.bar_chart(df.set_index("Subject")["Requests"])
    st.dataframe(df, use_container_width=True)

    books = db["books"]
    if books:
        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("Available", sum(b["status"] == "available" for b in books))
        c2.metric("Reserved", sum(b["status"] == "reserved" for b in books))
        c3.metric("Sold", sum(b["status"] == "sold" for b in books))


# ---------- Main ----------
def main() -> None:
    st.set_page_config(page_title="Second-hand Book Exchange", page_icon="📚", layout="wide")
    st.title("📚 Second-hand Book Exchange")
    st.caption("Seniors pass textbooks on. Juniors find them. · PY-064 · Python Hackathon A.Y. 2026-27")

    db = load_db()
    st.sidebar.caption(f"📅 Today: {date.today().strftime('%d %b %Y')}")

    user = st.session_state.get("user")
    if not user:
        page_login(db)
        return

    st.sidebar.success(f"Signed in as **{user['name']}**")
    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.pop("user", None)
        st.rerun()

    st.sidebar.caption(f"{len(db['books'])} books stored in {DB_FILE.name}")

    t_browse, t_list, t_my, t_req, t_all, t_rep = st.tabs(
        [
            "🔍 Browse & Search",
            "📚 List a Book",
            "👤 My Activity",
            "🙋 Book Requests",
            "🛠️ All Listings",
            "📈 Most-Wanted Report",
        ]
    )

    with t_browse:
        page_browse(db)
    with t_list:
        page_list(db)
    with t_my:
        page_my_books(db)
    with t_req:
        page_requests(db)
    with t_all:
        page_manage(db)
    with t_rep:
        page_report(db)


if __name__ == "__main__":
    main()
