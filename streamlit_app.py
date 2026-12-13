from datetime import datetime, date, time
import streamlit as st
import db_service as db

st.set_page_config(
    page_title="SkillSwap – Student Skill Exchange Platform",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="auto",
)

# Custom styling for cards, skill badges, and clean spacing
st.markdown(
    """
    <style>
    .skill-teach {
        display: inline-block;
        background: rgba(13, 148, 136, 0.12);
        color: #0F766E;
        border: 1px solid rgba(13, 148, 136, 0.3);
        border-radius: 999px;
        padding: 3px 11px;
        font-size: 0.82rem;
        font-weight: 600;
        margin: 2px 4px 2px 0;
    }
    .skill-learn {
        display: inline-block;
        background: rgba(2, 132, 199, 0.12);
        color: #0369A1;
        border: 1px solid rgba(2, 132, 199, 0.3);
        border-radius: 999px;
        padding: 3px 11px;
        font-size: 0.82rem;
        font-weight: 600;
        margin: 2px 4px 2px 0;
    }
    .hero-box {
        background: linear-gradient(135deg, rgba(79,70,229,0.08), rgba(13,148,136,0.08));
        border: 1px solid #E2E8F0;
        border-radius: 16px;
        padding: 28px;
        margin-bottom: 20px;
    }
    @media (max-width: 768px) {
        .hero-box { padding: 18px; }
        .hero-box h1 { font-size: 1.55rem !important; }
        .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def ensure_db_ready():
    db.init_database()
    return True


def render_skill_badges(skills, kind):
    cls = "skill-teach" if kind == "teach" else "skill-learn"
    if not skills:
        st.caption("None listed yet.")
        return
    html = "".join(
        f"<span class='{cls}'>{s['skill_name']} ({s['proficiency']})</span>"
        for s in skills
    )
    st.markdown(html, unsafe_allow_html=True)


def fmt_dt(val, fmt="%b %d, %I:%M %p"):
    if val is None:
        return ""
    if hasattr(val, "strftime"):
        return val.strftime(fmt)
    for pattern in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(str(val)[:19], pattern).strftime(fmt)
        except ValueError:
            continue
    return str(val)


def show_db_setup_error(err):
    st.error("Could not connect to the configured cloud database.")
    st.code(str(err))
    st.markdown(
        """
        ### Configure Cloud Database (PostgreSQL or MySQL)
        **Option A — Render / Neon / Supabase (PostgreSQL):**
        In **App Settings -> Secrets**, add:
        ```toml
        database_url = "postgresql://user:password@host:5432/dbname?sslmode=require"
        ```
        **Option B — TiDB Cloud / Aiven (Cloud MySQL):**
        ```toml
        [mysql]
        host = "your-cloud-mysql-host"
        port = 3306
        user = "your-db-user"
        password = "your-db-password"
        database = "defaultdb"
        ssl = true
        auto_init_db = true
        ```
        **Local Testing:** Remove invalid `DATABASE_URL` / `DB_PASSWORD` to run automatically on local **SQLite** with zero setup!
        """
    )


def render_landing_and_auth():
    st.markdown(
        """
        <div class="hero-box">
            <h1 style="margin-bottom: 8px;">🎓 SkillSwap – Student Skill Exchange Platform</h1>
            <p style="font-size: 1.08rem; color: #334155; margin-bottom: 0;">
                Connect with students who can teach Python, Java, Web Development, Graphic Designing,
                English Communication, and more — <strong>100% free</strong>.
                Even if you don't have teaching skills yet, you can register and learn from peers!
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stats = db.get_platform_stats()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Students Joined", stats["students"])
    c2.metric("Active Skills", stats["active_skills"])
    c3.metric("Connections", stats["connections"])
    c4.metric("Learning Sessions", stats["sessions"])

    st.divider()
    left, right = st.columns([1.15, 1])

    with left:
        st.subheader("How SkillSwap Works")
        st.markdown(
            """
            1. **Create Your Student Profile** — Add your college, bio, and availability.
            2. **Manage Skills** — List skills you *want to learn* and (optionally) skills you *can teach*.
            3. **Find Learning Partners** — Search by skill, college, or Smart Mutual Match.
            4. **Connect, Chat & Schedule** — Send learning requests, message partners, book sessions, and leave ratings & reviews.
            """
        )
        st.subheader("Popular Skills")
        pop_html = "".join(
            f"<span class='skill-learn'>{name}</span>" for name, _cat in db.POPULAR_SKILLS
        )
        st.markdown(pop_html, unsafe_allow_html=True)

    with right:
        login_tab, register_tab = st.tabs(["🔐 Student Login", "✨ Register Free"])

        with login_tab:
            with st.form("login_form"):
                email = st.text_input("Email Address", placeholder="you@college.edu")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Log In", type="primary", use_container_width=True)
                if submitted:
                    user = db.authenticate_user(email, password)
                    if user:
                        st.session_state.user_id = user["id"]
                        st.session_state.page = "Dashboard"
                        st.rerun()
                    else:
                        st.error("Invalid email or password.")

            with st.expander("🧪 Demo Login Accounts"):
                st.markdown(
                    """
                    - **Mentor & Learner:** `ananya@skillswap.edu` / `Demo@123`
                    - **Learner Only:** `rohan@skillswap.edu` / `Demo@123`
                    - **Design Mentor:** `priya@skillswap.edu` / `Demo@123`
                    """
                )

        with register_tab:
            with st.form("register_form"):
                full_name = st.text_input("Full Name *", placeholder="e.g., Priya Nair")
                reg_email = st.text_input("Email Address *", placeholder="priya@college.edu")
                pw1 = st.text_input("Password (min 6 chars) *", type="password")
                pw2 = st.text_input("Confirm Password *", type="password")
                college = st.text_input("College / University *", placeholder="e.g., Anna University")
                col_a, col_b = st.columns(2)
                dept = col_a.text_input("Department / Major", placeholder="Computer Science")
                year = col_b.selectbox(
                    "Year of Study",
                    ["", "1st Year", "2nd Year", "3rd Year", "4th Year", "Postgraduate", "Recent Grad"],
                )
                bio = st.text_area("Short Bio", placeholder="What are you excited to learn or share?")
                reg_btn = st.form_submit_button("Create Free Account", type="primary", use_container_width=True)

                if reg_btn:
                    if len(full_name.strip()) < 2:
                        st.error("Please enter your full name.")
                    elif "@" not in reg_email:
                        st.error("Please enter a valid email address.")
                    elif len(pw1) < 6:
                        st.error("Password must be at least 6 characters.")
                    elif pw1 != pw2:
                        st.error("Passwords do not match.")
                    elif not college.strip():
                        st.error("College / University is required.")
                    elif db.get_user_by_email(reg_email):
                        st.error("An account with this email already exists.")
                    else:
                        uid = db.register_user(full_name, reg_email, pw1, college, dept, year, bio)
                        st.session_state.user_id = uid
                        st.session_state.page = "Dashboard"
                        st.success("Account created! Welcome to SkillSwap.")
                        st.rerun()


def render_dashboard(user):
    st.title(f"Welcome, {user['full_name']}")
    st.caption(
        f"🏫 {user['college']}"
        + (f" • {user['department']}" if user.get("department") else "")
        + (f" • {user['year_of_study']}" if user.get("year_of_study") else "")
    )

    skills = db.get_user_skills(user["id"])
    overview = db.get_connections_overview(user["id"])
    sessions = db.get_user_sessions(user["id"])
    upcoming = [s for s in sessions if s["status"] in ("pending", "confirmed")]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Skills You Teach", len(skills["teach"]))
    m2.metric("Skills to Learn", len(skills["learn"]))
    m3.metric("Pending Requests", len(overview["incoming"]))
    m4.metric("Connected Partners", len(overview["accepted"]))

    st.divider()
    left, right = st.columns([1.2, 1])

    with left:
        with st.container(border=True):
            st.subheader("📘 Skills I Want to Learn")
            st.caption("Students without teaching skills are always welcome to learn here.")
            render_skill_badges(skills["learn"], "learn")
            if skills["learn"]:
                rm_learn = st.selectbox(
                    "Remove a learning skill",
                    options=[None] + skills["learn"],
                    format_func=lambda x: "Select skill to remove..." if x is None else x["skill_name"],
                    key="rm_learn_sel",
                )
                if rm_learn and st.button("Remove Selected Learning Skill", key="rm_learn_btn"):
                    db.remove_user_skill(user["id"], rm_learn["id"])
                    st.rerun()

            with st.form("add_learn_form"):
                c1, c2 = st.columns([2, 1])
                skill_name = c1.text_input("Skill Name", placeholder="e.g., Python, English Communication")
                level = c2.selectbox("Current Level", ["Beginner", "Intermediate", "Advanced"])
                if st.form_submit_button("Add Learning Skill", use_container_width=True):
                    ok, msg = db.add_user_skill(user["id"], skill_name, "learn", level)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.warning(msg)

        with st.container(border=True):
            st.subheader("🎓 Skills I Can Teach (Optional)")
            render_skill_badges(skills["teach"], "teach")
            if skills["teach"]:
                rm_teach = st.selectbox(
                    "Remove a teaching skill",
                    options=[None] + skills["teach"],
                    format_func=lambda x: "Select skill to remove..." if x is None else x["skill_name"],
                    key="rm_teach_sel",
                )
                if rm_teach and st.button("Remove Selected Teaching Skill", key="rm_teach_btn"):
                    db.remove_user_skill(user["id"], rm_teach["id"])
                    st.rerun()

            with st.form("add_teach_form"):
                c1, c2 = st.columns([2, 1])
                t_name = c1.text_input("Skill Name", placeholder="e.g., Java, Graphic Designing")
                t_level = c2.selectbox("Proficiency", ["Intermediate", "Advanced", "Expert", "Beginner"])
                if st.form_submit_button("Add Teaching Skill", use_container_width=True):
                    ok, msg = db.add_user_skill(user["id"], t_name, "teach", t_level)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.warning(msg)

    with right:
        with st.container(border=True):
            st.subheader("👤 Profile Summary")
            st.write(user.get("bio") or "_No bio added yet._")
            st.caption(f"⏰ Availability: {user.get('availability', 'Flexible / Weekends')}")
            if user["review_count"] > 0:
                st.markdown(f"⭐ **{user['avg_rating']} / 5.0** ({user['review_count']} reviews)")
            if st.button("Edit Profile", use_container_width=True):
                st.session_state.page = "My Profile"
                st.rerun()

        with st.container(border=True):
            st.subheader("📩 Incoming Requests")
            if not overview["incoming"]:
                st.caption("No incoming connection requests.")
            else:
                for req in overview["incoming"][:4]:
                    st.markdown(f"**{req['full_name']}** ({req['college']})")
                    if req.get("skill_topic"):
                        st.caption(f"Topic: {req['skill_topic']}")
                    if req.get("message"):
                        st.write(f"\"{req['message']}\"")
                    b1, b2 = st.columns(2)
                    if b1.button("Accept", key=f"dash_acc_{req['id']}", type="primary", use_container_width=True):
                        db.respond_connection(req["id"], user["id"], "accept")
                        st.rerun()
                    if b2.button("Decline", key=f"dash_rej_{req['id']}", use_container_width=True):
                        db.respond_connection(req["id"], user["id"], "reject")
                        st.rerun()

        with st.container(border=True):
            st.subheader("📅 Upcoming Sessions")
            if not upcoming:
                st.caption("No upcoming sessions scheduled.")
            else:
                for s in upcoming[:4]:
                    st.markdown(
                        f"**{s['title']}** ({s['status'].capitalize()})  \n"
                        f"With {s['other_user_name']} • {s['skill_topic']} • {fmt_dt(s['scheduled_at'])}"
                    )


def render_find_partners(user):
    st.title("🔍 Find Learning Partners")
    st.caption("Search students by skill, college, or mutual match.")

    c1, c2, c3 = st.columns([2, 1.3, 1.3])
    query = c1.text_input("Skill, Name, or Keyword", placeholder="e.g., Python, Web Development")
    mode_label = c2.selectbox(
        "Filter Mode",
        ["All Students", "Students Who Can Teach", "Students Wanting to Learn", "Smart Matches For Me"],
    )
    mode_map = {
        "All Students": "all",
        "Students Who Can Teach": "teach",
        "Students Wanting to Learn": "learn",
        "Smart Matches For Me": "match",
    }
    college = c3.text_input("College (Optional)", placeholder="Filter by college")

    partners = db.search_partners(user["id"], query=query, filter_mode=mode_map[mode_label], college_filter=college)
    if not partners:
        st.info("No matching students found. Try clearing filters or searching for another skill.")
        return

    cols = st.columns(2)
    for idx, p in enumerate(partners):
        with cols[idx % 2]:
            with st.container(border=True):
                head_a, head_b = st.columns([3, 1])
                head_a.markdown(f"### {p['full_name']}")
                head_a.caption(f"🏫 {p['college']} • ⏰ {p['availability']}")
                if p["review_count"] > 0:
                    head_b.markdown(f"⭐ **{p['avg_rating']}** ({p['review_count']})")

                st.write((p.get("bio") or "Excited to connect and learn on SkillSwap.")[:150])
                st.markdown("**Can Teach:**")
                render_skill_badges(p["teach_skills"], "teach")
                st.markdown("**Wants to Learn:**")
                render_skill_badges(p["learn_skills"], "learn")

                reviews = db.get_reviews_for_user(p["id"])
                if reviews:
                    with st.expander(f"View {len(reviews)} Review(s)"):
                        for rev in reviews[:3]:
                            st.markdown(f"⭐ **{rev['rating']}/5** by {rev['reviewer_name']} ({rev['skill_topic']})")
                            st.caption(rev.get("comment") or "Great session!")

                conn = p.get("connection")
                if conn and conn["status"] == "accepted":
                    st.success("Connected Partner")
                elif conn and conn["status"] == "pending":
                    st.warning("Connection Request Pending")
                else:
                    with st.expander("➕ Send Learning Request"):
                        with st.form(f"req_form_{p['id']}"):
                            topic = st.text_input("Skill Topic", value=query, key=f"topic_{p['id']}")
                            msg = st.text_area("Intro Message", placeholder="Hi! I'd love to learn with you.", key=f"msg_{p['id']}")
                            if st.form_submit_button("Send Request", type="primary", use_container_width=True):
                                ok, res_msg = db.send_connection_request(user["id"], p["id"], topic, msg)
                                if ok:
                                    st.success(res_msg)
                                    st.rerun()
                                else:
                                    st.warning(res_msg)


def render_connections(user):
    st.title("🤝 Connections & Requests")
    overview = db.get_connections_overview(user["id"])

    t_in, t_out, t_acc = st.tabs([
        f"Incoming ({len(overview['incoming'])})",
        f"Sent ({len(overview['outgoing'])})",
        f"Connected ({len(overview['accepted'])})",
    ])

    with t_in:
        if not overview["incoming"]:
            st.info("No pending incoming requests.")
        for req in overview["incoming"]:
            with st.container(border=True):
                st.markdown(f"**{req['full_name']}** — {req['college']}")
                if req.get("skill_topic"):
                    st.caption(f"Skill Topic: {req['skill_topic']}")
                if req.get("message"):
                    st.write(req["message"])
                b1, b2 = st.columns(2)
                if b1.button("Accept", key=f"acc_{req['id']}", type="primary"):
                    db.respond_connection(req["id"], user["id"], "accept")
                    st.rerun()
                if b2.button("Reject", key=f"rej_{req['id']}"):
                    db.respond_connection(req["id"], user["id"], "reject")
                    st.rerun()

    with t_out:
        if not overview["outgoing"]:
            st.info("No pending sent requests.")
        for req in overview["outgoing"]:
            with st.container(border=True):
                st.markdown(f"**{req['full_name']}** — {req['college']}")
                if req.get("skill_topic"):
                    st.caption(f"Skill Topic: {req['skill_topic']}")
                if st.button("Cancel Request", key=f"can_{req['id']}"):
                    db.respond_connection(req["id"], user["id"], "cancel")
                    st.rerun()

    with t_acc:
        if not overview["accepted"]:
            st.info("No connected partners yet. Visit Find Partners to connect!")
        for conn in overview["accepted"]:
            with st.container(border=True):
                c1, c2, c3 = st.columns([2.5, 1, 1])
                c1.markdown(f"**{conn['full_name']}** ({conn['college']})")
                c1.caption(f"Availability: {conn['availability']}")
                if c2.button("💬 Message", key=f"go_msg_{conn['connection_id']}"):
                    st.session_state.active_chat_conn_id = conn["connection_id"]
                    st.session_state.page = "Messages"
                    st.rerun()
                if c3.button("📅 Schedule", key=f"go_ses_{conn['connection_id']}"):
                    st.session_state.page = "Learning Sessions"
                    st.rerun()


def render_messages(user):
    st.title("💬 Messages")
    overview = db.get_connections_overview(user["id"])
    accepted = overview["accepted"]
    if not accepted:
        st.info("Connect with a learning partner first to start messaging.")
        return

    conn_map = {c["connection_id"]: c for c in accepted}
    default_id = st.session_state.get("active_chat_conn_id")
    ids = list(conn_map.keys())
    idx = ids.index(default_id) if default_id in ids else 0

    col_sel, col_ref = st.columns([4, 1])
    selected_id = col_sel.selectbox(
        "Select Connected Partner",
        options=ids,
        index=idx,
        format_func=lambda cid: f"{conn_map[cid]['full_name']} ({conn_map[cid]['college']})"
        + (f" — {conn_map[cid]['unread_count']} unread" if conn_map[cid]["unread_count"] > 0 else ""),
    )
    st.session_state.active_chat_conn_id = selected_id
    if col_ref.button("🔄 Refresh", use_container_width=True):
        st.rerun()

    msgs = db.get_messages(selected_id, user["id"])
    with st.container(border=True):
        if not msgs:
            st.caption("No messages yet. Say hello!")
        for m in msgs:
            role = "user" if m["sender_id"] == user["id"] else "assistant"
            with st.chat_message(role):
                st.markdown(f"**{ 'You' if m['sender_id'] == user['id'] else m['sender_name'] }** · _{fmt_dt(m['created_at'])}_")
                st.write(m["body"])

    prompt = st.chat_input("Type your message...")
    if prompt:
        ok, err = db.post_message(selected_id, user["id"], prompt)
        if ok:
            st.rerun()
        else:
            st.warning(err)


def render_sessions(user):
    st.title("📅 Learning Sessions & Reviews")
    overview = db.get_connections_overview(user["id"])
    accepted = overview["accepted"]

    left, right = st.columns([1, 1.5])
    with left:
        with st.container(border=True):
            st.subheader("Schedule New Session")
            if not accepted:
                st.info("Connect with a student first before scheduling a session.")
            else:
                with st.form("schedule_session_form"):
                    conn_id = st.selectbox(
                        "Partner",
                        options=[c["connection_id"] for c in accepted],
                        format_func=lambda cid: next(
                            f"{c['full_name']} ({c['college']})" for c in accepted if c["connection_id"] == cid
                        ),
                    )
                    title = st.text_input("Session Title *", placeholder="e.g., Python Loops & Functions")
                    topic = st.text_input("Skill Topic *", placeholder="e.g., Python")
                    d_col, t_col = st.columns(2)
                    s_date = d_col.date_input("Date", value=date.today())
                    s_time = t_col.time_input("Time", value=time(18, 0))
                    duration = st.selectbox("Duration (minutes)", [30, 45, 60, 90], index=2)
                    mode = st.selectbox("Mode", ["Online", "In-Person"])
                    link = st.text_input("Meeting Link or Location", placeholder="https://meet.google.com/...")
                    notes = st.text_area("Agenda / Notes")
                    if st.form_submit_button("Send Session Invite", type="primary", use_container_width=True):
                        if not title.strip() or not topic.strip():
                            st.error("Title and skill topic are required.")
                        else:
                            dt = datetime.combine(s_date, s_time)
                            ok, msg = db.schedule_session(conn_id, user["id"], title, topic, dt, duration, mode, link, notes)
                            if ok:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)

    with right:
        sessions = db.get_user_sessions(user["id"])
        st.subheader(f"Your Sessions ({len(sessions)})")
        if not sessions:
            st.info("No sessions scheduled yet.")
        for s in sessions:
            with st.container(border=True):
                st.markdown(f"#### {s['title']} — `{s['status'].upper()}`")
                st.caption(
                    f"With **{s['other_user_name']}** • Topic: {s['skill_topic']} • "
                    f"{fmt_dt(s['scheduled_at'], '%b %d, %Y %I:%M %p')} ({s['duration_minutes']}m, {s['mode']})"
                )
                if s.get("meeting_link"):
                    st.write(f"🔗 {s['meeting_link']}")
                if s.get("notes"):
                    st.write(s["notes"])

                btn_cols = st.columns(4)
                if s["status"] == "pending" and s["partner_id"] == user["id"]:
                    if btn_cols[0].button("Confirm", key=f"s_conf_{s['id']}", type="primary"):
                        db.update_session_status(s["id"], user["id"], "confirmed")
                        st.rerun()
                    if btn_cols[1].button("Decline", key=f"s_decl_{s['id']}"):
                        db.update_session_status(s["id"], user["id"], "declined")
                        st.rerun()
                if s["status"] in ("pending", "confirmed"):
                    if btn_cols[2].button("Mark Completed", key=f"s_comp_{s['id']}"):
                        db.update_session_status(s["id"], user["id"], "completed")
                        st.rerun()
                    if btn_cols[3].button("Cancel", key=f"s_canc_{s['id']}"):
                        db.update_session_status(s["id"], user["id"], "cancelled")
                        st.rerun()

                if s["status"] == "completed":
                    if s.get("my_review_id"):
                        st.success("Review submitted!")
                    else:
                        with st.expander(f"⭐ Rate & Review {s['other_user_name']}"):
                            with st.form(f"rev_form_{s['id']}"):
                                rating = st.slider("Rating", 1, 5, 5, key=f"rat_{s['id']}")
                                comment = st.text_area("Feedback Comment", key=f"com_{s['id']}")
                                if st.form_submit_button("Submit Review", type="primary"):
                                    ok, msg = db.submit_review(s["id"], user["id"], rating, comment)
                                    if ok:
                                        st.success(msg)
                                        st.rerun()
                                    else:
                                        st.warning(msg)


def render_profile(user):
    st.title("👤 My Student Profile")
    with st.form("edit_profile_form"):
        full_name = st.text_input("Full Name *", value=user["full_name"])
        college = st.text_input("College / University *", value=user["college"])
        c1, c2 = st.columns(2)
        dept = c1.text_input("Department / Major", value=user.get("department", ""))
        years = ["", "1st Year", "2nd Year", "3rd Year", "4th Year", "Postgraduate", "Recent Grad"]
        cur_year = user.get("year_of_study", "")
        year = c2.selectbox("Year of Study", years, index=years.index(cur_year) if cur_year in years else 0)
        availability = st.text_input("Availability", value=user.get("availability", "Flexible / Weekends"))
        bio = st.text_area("Bio", value=user.get("bio") or "")
        if st.form_submit_button("Save Profile", type="primary"):
            if len(full_name.strip()) < 2 or not college.strip():
                st.error("Full name and college are required.")
            else:
                db.update_profile(user["id"], full_name, college, dept, year, bio, availability)
                st.success("Profile updated!")
                st.rerun()

    st.divider()
    reviews = db.get_reviews_for_user(user["id"])
    st.subheader(f"Reviews About You ({len(reviews)})")
    if not reviews:
        st.caption("No reviews yet.")
    for r in reviews:
        with st.container(border=True):
            st.markdown(f"⭐ **{r['rating']}/5** from **{r['reviewer_name']}** ({r['skill_topic']})")
            st.write(r.get("comment") or "Great learning session!")


def main():
    try:
        ensure_db_ready()
    except Exception as exc:
        show_db_setup_error(exc)
        return

    uid = st.session_state.get("user_id")
    user = db.get_user_by_id(uid) if uid else None
    if uid and not user:
        st.session_state.pop("user_id", None)

    if not user:
        render_landing_and_auth()
        return

    overview = db.get_connections_overview(user["id"])
    unread_msgs = sum(c["unread_count"] for c in overview["accepted"])
    pending_reqs = len(overview["incoming"])

    with st.sidebar:
        st.markdown("## 🎓 SkillSwap")
        st.caption(f"Database: {db.get_backend_label()}")
        st.markdown(f"**{user['full_name']}**  \n_{user['college']}_")
        if pending_reqs > 0:
            st.info(f"📩 {pending_reqs} pending request(s)")
        if unread_msgs > 0:
            st.info(f"💬 {unread_msgs} unread message(s)")

        pages = ["Dashboard", "Find Partners", "Connections", "Messages", "Learning Sessions", "My Profile"]
        current_page = st.session_state.get("page", "Dashboard")
        idx = pages.index(current_page) if current_page in pages else 0
        chosen = st.radio("Navigation", pages, index=idx, label_visibility="collapsed")
        st.session_state.page = chosen

        st.divider()
        if st.button("🚪 Log Out", use_container_width=True):
            st.session_state.clear()
            st.rerun()

    page = st.session_state.get("page", "Dashboard")
    if page == "Dashboard":
        render_dashboard(user)
    elif page == "Find Partners":
        render_find_partners(user)
    elif page == "Connections":
        render_connections(user)
    elif page == "Messages":
        render_messages(user)
    elif page == "Learning Sessions":
        render_sessions(user)
    elif page == "My Profile":
        render_profile(user)


if __name__ == "__main__":
    main()
