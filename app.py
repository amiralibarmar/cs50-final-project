from cs50 import SQL
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from math import ceil
from werkzeug.security import check_password_hash, generate_password_hash
from helpers import login_required, error
from calendar import day_abbr
from datetime import datetime, date, timedelta

app = Flask(__name__)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

db = SQL("sqlite:///habits.db")
db.execute("PRAGMA foreign_keys = ON")

MIN_PASSWORD_LENGTH = 8
MIN_HABITS_PER_GOAL = 3
MAX_ACTIVE_GOALS = 2
MAX_JOURNALS_PER_DAY = 2
MAX_JOURNAL_LENGTH = 1000
JOURNAL_BACKDATE_DAYS = 7
JOURNAL_HISTORY_DAYS = 365
JOURNALS_PER_PAGE = 20
REPORT_DAYS = 7

@app.after_request
def after_request(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response

@app.route("/login", methods=["POST", "GET"])
def login():
    session.pop("user_id", None)
    
    if request.method == "POST":
        username_email = request.form.get("username_email")
        password = request.form.get("password")
        
        if not username_email:
            return error("Must provide your username", 400)
        if not password:
            return error("Must provide your password", 400)
        
        rows = db.execute("SELECT * FROM users WHERE username = ? OR email = ?", username_email, username_email)
        
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            flash("Invalid username or password")
            return redirect("/login")
        
        session["user_id"] = rows[0]["id"]
        
        flash("Logged in successfully")
        return redirect("/")
    
    else:
        return render_template("login.html")

@app.route("/register", methods=["POST", "GET"])
def register():
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        
        if not name:
            return error("Must provide your name", 400)
        if not email:
            return error("Must provide your email", 400)
        if not username:
            return error("Must provide your username", 400)
        if not password:
            return error("Must provide your password", 400)
        if not confirmation:
            return error("Must provide your confirmation", 400)
        if password != confirmation:
            flash("Passwords do not match")
            return redirect("/register")
        if len(password) < MIN_PASSWORD_LENGTH:
            return error(f"Password must be at least {MIN_PASSWORD_LENGTH} characters", 400)
        
        rows_username = db.execute("SELECT * FROM users WHERE username = ?", username)
        
        if len(rows_username) != 0:
            flash("Username is already taken")
            return redirect("/register")
        
        rows_email =  db.execute("SELECT * FROM users WHERE email = ?", email)
        
        if len(rows_email) != 0:
            flash("An account with this email already exists")
            return redirect("/register")
        
        hash = generate_password_hash(password)
        db.execute("INSERT INTO users (name, email, username, hash) VALUES (?, ?, ?, ?)", name, email, username, hash)
        
        user_id = db.execute("SELECT id FROM users WHERE username = ?", username)[0]["id"]
        session["user_id"] = user_id
        
        flash("Registered successfully")
        return redirect("/")

    else:
        return render_template("register.html")

@app.route("/", methods=["GET"])
@login_required
def index():
    user_id = session["user_id"]
    
    db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
    
    goal_rows = db.execute("SELECT * FROM goals WHERE user_id = ? AND status = ?", user_id, "active")
    habit_rows = db.execute("SELECT * FROM habits WHERE user_id = ?", user_id)
    habit_logs_rows = db.execute("SELECT * FROM habit_logs WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                user_id)
    habit_days_rows = db.execute("SELECT weekday, habit_id FROM habit_days WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                    user_id)
    
    habit_days = {}
    for row in habit_days_rows:
        if row["habit_id"] not in habit_days:
            habit_days[row["habit_id"]] = []
        habit_days[row["habit_id"]].append(row["weekday"])
    
    goal_habits = {}
    for row in habit_rows:
        if row["goal_id"]:
            if row["goal_id"] not in goal_habits:
                goal_habits[row["goal_id"]] = []
            goal_habits[row["goal_id"]].append(row)
    
    goal_progress = {}
    
    for row in goal_rows:
        expected = 0
        actual = 0
        habit_ids = goal_habits.get(row["id"], [])
        
        for habit in habit_ids:
            weekdays = habit_days.get(habit["id"], [])
            start = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").date()
            today = date.today()
            num_days = (today - start).days
            
            for i in range(num_days):
                day = start + timedelta(days=i)
                if day.weekday() in weekdays:
                    expected += 1
            
            for log in habit_logs_rows:
                if log["habit_id"] == habit["id"]:
                    actual += 1
        
        if expected > 0:
            percent = (actual / expected * 100)
        else:
            percent = 0
        
        goal_progress[row["id"]] = percent
    
    today = date.today()
    monday = today - timedelta(days=today.weekday())
    week_dates = [monday + timedelta(days=i) for i in range(7)]
    habit_week = {}
    
    for habit_list in goal_habits.values():
        for habit in habit_list:
            statuses = []
            days = habit_days.get(habit["id"], [])
            for day in week_dates:
                if day.weekday() not in days:
                    statuses.append("off")
                    continue
                else:
                    for row in habit_logs_rows:
                        if row["habit_id"] == habit["id"] and row["date"] == day.strftime("%Y-%m-%d"):
                            statuses.append("done")
                            break
                    else:
                        if day > today:
                            statuses.append("upcoming")
                        elif day == today:
                            statuses.append("today")
                        else:
                            statuses.append("missed")

            habit_week[habit["id"]] = statuses
    
    return render_template("index.html", goal_rows=goal_rows, habit_rows=habit_rows, goal_habits=goal_habits, goal_progress=goal_progress, day_abbr=day_abbr, habit_week=habit_week)



@app.route("/habit", methods=["GET", "POST"])
@login_required
def habit():
    if request.method == "POST":
        user_id = session["user_id"]
        if request.form.get("remove"):
            habit_id = request.form.get("remove")
            db.execute("DELETE FROM habits WHERE habits.id = ? AND habits.user_id = ?", habit_id, user_id)
            return redirect("/habit")
        
        elif request.form.get("add"):
            habit_name = request.form.get("habit_name")
            goal_id = request.form.get("goal_id")
            weekdays = request.form.getlist("weekdays")
            
            if not habit_name:
                return error("Must provide a name for habit", 400)
            if not weekdays:
                flash("Choose at least one day of the week")
                return redirect("/habit")
            if not goal_id:
                goal_id = None
            
            new_habit_id = db.execute("INSERT INTO habits (user_id, goal_id, name) VALUES (?, ?, ?)", user_id, goal_id, habit_name)
            for day in weekdays:
                db.execute("INSERT INTO habit_days (habit_id, weekday) VALUES (?, ?)", new_habit_id, day)
            
            return redirect("/habit")
        
    else:
        user_id = session["user_id"]
        
        db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
        
        rows = db.execute("SELECT habits.name AS habit_name, goals.name AS goal_name, habits.id FROM habits LEFT JOIN goals ON habits.goal_id = goals.id WHERE habits.user_id = ?",
                            user_id)
        goals = db.execute("SELECT name, id FROM goals WHERE user_id = ? AND status = ?",
                            user_id, "active")
        habit_days_rows = db.execute("SELECT weekday, habit_id FROM habit_days WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                    user_id)
        habit_days = {}
        for row in habit_days_rows:
            if row["habit_id"] not in habit_days:
                habit_days[row["habit_id"]] = []
            habit_days[row["habit_id"]].append(row["weekday"])
        
        return render_template("habit.html", rows=rows, goals=goals, habit_days=habit_days, day_names=day_abbr)


@app.route("/goal", methods=["GET", "POST"])
@login_required
def goal():
    if request.method == "POST":
        user_id = session["user_id"]
        
        db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
        
        if request.form.get("delete"):
            goal_id = request.form.get("delete")
            db.execute("DELETE FROM habits WHERE user_id = ? AND goal_id = ?", user_id, goal_id)
            db.execute("DELETE FROM goals WHERE user_id = ? AND goals.id = ?", user_id, goal_id)
            return redirect("/goal")
        
        elif request.form.get("extend"):
            goal_id = request.form.get("extend")
            new_date = request.form.get("new_date")
            if not new_date:
                return error("Must provide a new deadline", 400)
        
            try:
                d = datetime.strptime(new_date, "%Y-%m-%d").date()
            except ValueError:
                return error("Must provide a valid date", 400)
            
            rows = db.execute("SELECT deadline FROM goals WHERE user_id = ? AND goals.id = ? AND status = ?", user_id, goal_id, "active")
            if not rows:
                flash("Goal not found or no longer active")
                return redirect("/goal")
            current_deadline = datetime.strptime(rows[0]["deadline"], "%Y-%m-%d").date()
            
            if d <= current_deadline or d <= date.today():
                flash("New deadline must be after today and the current deadline")
                return redirect("/goal")
            
            db.execute("UPDATE goals SET deadline = ? WHERE user_id = ? AND goals.id = ?", new_date, user_id, goal_id)
            return redirect("/goal")
    
        elif request.form.get("add"):
            #add goal
            goal_name = request.form.get("goal_name")
            deadline = request.form.get("deadline")
            habits = []
            weekdays = []
            
            if not goal_name:
                return error("Must provide a name for goal", 400)
            if not deadline:
                return error("Must provide a deadline for your goal", 400)
            try:
                d = datetime.strptime(deadline, "%Y-%m-%d").date()
            except ValueError:
                return error("Must provide a valid date", 400)
            if d <= date.today():
                flash("Deadline must be after today")
                return redirect("/goal")
    
            for i in range(MIN_HABITS_PER_GOAL):
                habit = request.form.get(f"habit{i}")
                if not habit:
                    return error("Must provide a name for habit", 400)
                habits.append(habit)
                
                weekday = request.form.getlist(f"weekdays{i}")
                if not weekday:
                    flash("Choose at least one day of the week for each habit")
                    return redirect("/goal")
                weekdays.append(weekday)
                
            goal_count = db.execute("SELECT COUNT(*) AS count FROM goals WHERE user_id= ? AND status = ?", user_id, "active")[0]["count"]
            if goal_count >= MAX_ACTIVE_GOALS:
                flash(f"You can only have {MAX_ACTIVE_GOALS} active goals")
                return redirect("/goal")
            
            goal_id = db.execute("INSERT INTO goals (user_id, name, deadline) VALUES (?, ?, ?)", user_id, goal_name, deadline)
            for i in range(len(habits)):
                habit_id = db.execute("INSERT INTO habits (user_id, goal_id, name) VALUES (?, ?, ?)", user_id, goal_id, habits[i])
                for day in weekdays[i]:
                    db.execute("INSERT INTO habit_days (habit_id, weekday) VALUES (?, ?)", habit_id, day)
            
            return redirect("/goal")
    
    else:
        user_id = session["user_id"]
        
        db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
        
        habit_rows = db.execute("SELECT * FROM habits WHERE user_id = ?", user_id)
        goal_rows = db.execute("SELECT * FROM goals WHERE user_id = ? AND status = 'active'", user_id)
        habit_days_rows = db.execute("SELECT weekday, habit_id FROM habit_days WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                    user_id)
        habit_logs_rows = db.execute("SELECT * FROM habit_logs WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                    user_id)
        
        goal_habits = {}
        for row in habit_rows:
            if row["goal_id"]:
                if row["goal_id"] not in goal_habits:
                    goal_habits[row["goal_id"]] = []
                goal_habits[row["goal_id"]].append(row)
        
        habit_days = {}
        for row in habit_days_rows:
            if row["habit_id"] not in habit_days:
                habit_days[row["habit_id"]] = []
            habit_days[row["habit_id"]].append(row["weekday"])
        
        goal_progress = {}
            
        for row in goal_rows:
            expected = 0
            actual = 0
            habit_ids = goal_habits.get(row["id"], [])
            
            for habit in habit_ids:
                weekdays = habit_days.get(habit["id"], [])
                start = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").date()
                today = date.today()
                num_days = (today - start).days
                
                for i in range(num_days):
                    day = start + timedelta(days=i)
                    if day.weekday() in weekdays:
                        expected += 1
                
                for log in habit_logs_rows:
                    if log["habit_id"] == habit["id"]:
                        actual += 1
            
            if expected > 0:
                percent = (actual / expected * 100)
            else:
                percent = 0
            
            goal_progress[row["id"]] = percent
        
        return render_template("goal.html", goals=goal_rows, goal_habits=goal_habits, goal_progress=goal_progress, MIN_HABITS_PER_GOAL=MIN_HABITS_PER_GOAL)

@app.route("/today", methods=["POST", "GET"])
@login_required
def today_page():
    if request.method == "POST":
        user_id = session["user_id"]
        day = date.today()
        weekday_number = day.weekday()
        today_date = day.strftime("%Y-%m-%d")
        
        if request.form.get("habit_done_toggle"):
            habit_id = request.form.get("habit_done_toggle")
            user_habits = db.execute("SELECT user_id FROM habits WHERE user_id = ? AND id = ?",
                                    user_id, habit_id)
            habit_log = db.execute("SELECT habit_id FROM habit_logs WHERE habit_id = ? AND date = ?",
                                    habit_id, today_date)
            
            if not user_habits:
                flash("Habit not found")
                return redirect("/today")
            
            if len(habit_log) == 0:
                db.execute("INSERT INTO habit_logs (habit_id, date) VALUES (?, ?)",
                            habit_id, today_date)
                return redirect("/today")
            
            else:
                db.execute("DELETE FROM habit_logs WHERE date = ? AND habit_id = ?", today_date, habit_id)
                return redirect("/today")
            

        elif request.form.get("todo_done_toggle"):
            todo_id = request.form.get("todo_done_toggle")
            db.execute("UPDATE todos SET is_done = 1 - is_done WHERE user_id = ? AND id = ?", user_id, todo_id)
            return redirect("/today")

        elif request.form.get("add_todo"):
            content = request.form.get("add_todo")
            db.execute("INSERT INTO todos (content, user_id, date) VALUES (?, ?, ?) ", content, user_id, today_date)
            return redirect("/today")

        elif request.form.get("remove_todo"):
            todo_id = request.form.get("remove_todo")
            db.execute("DELETE FROM todos WHERE user_id = ? AND id = ?", user_id, todo_id)
            return redirect("/today")
        
        elif request.form.get("add_journal"):
            journal_entry = request.form.get("add_journal")
            journal_content = journal_entry.strip()
            journal_date = request.form.get("journal_date")
            
            if not journal_content:
                flash("Journal cannot be empty")
                return redirect("/today")
            
            if len(journal_content) > MAX_JOURNAL_LENGTH:
                return error(f"Journal cannot be longer than {MAX_JOURNAL_LENGTH} characters", 400)
            
            if not journal_date:
                journal_date = today_date
            
            else:
                try:
                    d = datetime.strptime(journal_date, "%Y-%m-%d").date()
                except ValueError:
                    return error("Must provide a valid date", 400)
                
                if d > date.today():
                    flash("Journal date cannot be in the future")
                    return redirect("/today")
                
                a_week_ago = (day - timedelta(days=JOURNAL_BACKDATE_DAYS)).strftime("%Y-%m-%d") 
                if journal_date < a_week_ago:
                    flash(f"Journal date cannot be more than {JOURNAL_BACKDATE_DAYS} days ago")
                    return redirect("/today")
            
            journal_rows = db.execute("SELECT id FROM journal_entries WHERE user_id = ? AND date = ?", user_id, journal_date)
            if len(journal_rows) >= MAX_JOURNALS_PER_DAY:
                flash(f"You can write at most {MAX_JOURNALS_PER_DAY} journals per day")
                return redirect("/today")
            
            db.execute("INSERT INTO journal_entries (user_id, content, date) VALUES (?, ?, ?)", user_id, journal_content, journal_date)
            return redirect("/journal")
        
        return redirect("/today")
    
    else:
        user_id = session["user_id"]
        
        db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
        
        day = date.today()
        weekday_number = day.weekday()
        today_date = day.strftime("%Y-%m-%d")
        
        habits = db.execute("SELECT habits.name, habits.id, habits.goal_id FROM habits JOIN habit_days ON habit_days.habit_id = habits.id WHERE  habits.user_id = ? AND habit_days.weekday = ?"
                            , user_id, weekday_number)
        habit_logs_rows = db.execute("SELECT habit_logs.habit_id FROM habit_logs JOIN habits ON habits.id = habit_logs.habit_id WHERE habits.user_id = ? AND habit_logs.date = ?"
                                ,user_id, today_date)
        goal_rows = db.execute("SELECT name, id FROM goals WHERE user_id = ? AND status = ?", user_id, "active")
        todos = db.execute("SELECT id, content, is_done FROM todos WHERE user_id = ? AND date = ?"
                            , user_id, today_date)
        habit_logs = [row["habit_id"] for row in habit_logs_rows]
        goals = {row["id"]: row["name"] for row in goal_rows}
        
        return render_template("today.html", habits=habits, habit_logs=habit_logs, goals=goals, todos=todos, today_date=today_date)

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        user_id = session["user_id"]
        
        if request.form.get("logout"):
            session.clear()
            flash("Logged out successfully")
            return redirect("/login")
        
        if request.form.get("change_password"):
            current = request.form.get("current_password")
            new = request.form.get("new_password")
            confirmation = request.form.get("confirmation")
            
            if not current:
                return error("Must provide your current password", 400)
            if not new:
                return error("Must provide your new password", 400)
            if not confirmation:
                return error("Must provide your new password confirmation", 400)
            
            hash = db.execute("SELECT hash FROM users WHERE id = ?", user_id)[0]["hash"]
            if not check_password_hash(hash, current):
                flash("Current password is incorrect")
                return redirect("/profile")
            
            if new != confirmation:
                flash("New passwords do not match")
                return redirect("/profile")
            
            if new == current:
                flash("New password must be different from the current password")
                return redirect("/profile")
            
            if len(new) < MIN_PASSWORD_LENGTH:
                return error(f"Password must be at least {MIN_PASSWORD_LENGTH} characters", 400)
            
            new_hash = generate_password_hash(new)
            db.execute("UPDATE users SET hash = ? WHERE id = ?", new_hash, user_id)
            return redirect("/login")
        
        if request.form.get("delete_account"):
            password = request.form.get("password")
            hash = db.execute("SELECT hash FROM users WHERE id = ?", user_id)[0]["hash"]
            
            if not password:
                return error("Must provide your password", 400)
            
            if not check_password_hash(hash, password):
                flash("Password is incorrect")
                return redirect("/profile")
            
            db.execute("DELETE FROM users WHERE id = ?", user_id)
            session.clear()
            flash("Account deleted successfully")
            return redirect("/login")
        
        return redirect("/profile")
    
    else:
        user_id = session["user_id"]
        user_info = db.execute("SELECT username, name, email, created_at FROM users WHERE id = ?", user_id)[0]
        
        return render_template("profile.html", user_info=user_info)

@app.route("/journal", methods=["GET"])
@login_required
def journal():
    user_id = session["user_id"]
    day = date.today()
    a_year_ago = (day - timedelta(days=JOURNAL_HISTORY_DAYS)).strftime("%Y-%m-%d")
    page = request.args.get("page")
    
    if not page:
        page = 1
    
    try:
        page = int(page)
    except ValueError:
        return error("Invalid page number", 400)
    
    if page <= 0:
        return error("Invalid page number", 400)
    
    total_journals = db.execute("SELECT COUNT(*) AS total FROM journal_entries WHERE user_id = ? AND date >= ?", user_id, a_year_ago)[0]["total"]
    total_pages = ceil(total_journals / JOURNALS_PER_PAGE)
    
    if total_pages > 0:
        if page > total_pages:
            return error("Invalid page number", 400)
    
    offset = (page - 1) * JOURNALS_PER_PAGE
    
    journals = db.execute("SELECT content, date FROM journal_entries WHERE user_id = ? AND date >= ? ORDER BY date DESC LIMIT ? OFFSET ?",
                            user_id, a_year_ago, JOURNALS_PER_PAGE ,offset)
    return render_template("journal.html", journals=journals, total_pages=total_pages, page=page)

@app.route("/report", methods=["GET"])
@login_required
def report():
    user_id = session["user_id"]
    
    db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?", "inactive" ,user_id, "active" , date.today().strftime("%Y-%m-%d"))
    
    habit_rows = db.execute("SELECT habits.name AS habit_name, goals.name AS goal_name, habits.id, goals.id AS goal_id, habits.created_at AS habit_created_at FROM habits LEFT JOIN goals ON habits.goal_id = goals.id WHERE habits.user_id = ?",
                                user_id)
    habit_days_rows = db.execute("SELECT weekday, habit_id FROM habit_days WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                        user_id)
    goal_rows = db.execute("SELECT id, name, deadline, created_at FROM goals WHERE user_id = ? AND status = 'active'",
                            user_id)
    
    today = date.today()
    start = today - timedelta(days=REPORT_DAYS)
    days = [start + timedelta(days=i) for i in range(REPORT_DAYS)]
    
    habit_logs_rows = db.execute("SELECT * FROM habit_logs WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?) AND date BETWEEN ? AND ?",
                            user_id, days[0].strftime("%Y-%m-%d"), days[-1].strftime("%Y-%m-%d"))
    
    habit_days = {}
    for row in habit_days_rows:
        if row["habit_id"] not in habit_days:
            habit_days[row["habit_id"]] = []
        habit_days[row["habit_id"]].append(row["weekday"])
    
    habit_week = {}
    habit_stats = {}
        
    for habit in habit_rows:
        statuses = []
        scheduled = habit_days.get(habit["id"], [])
        habit_started_at = datetime.strptime(habit["habit_created_at"], "%Y-%m-%d %H:%M:%S").date()
        for day in days:
            if day.weekday() not in scheduled:
                statuses.append("off")
                continue
            else:
                if day < habit_started_at:
                    statuses.append("before")
                    continue

                for row in habit_logs_rows:
                    if row["habit_id"] == habit["id"] and row["date"] == day.strftime("%Y-%m-%d"):
                        statuses.append("done")
                        break
                else:
                    statuses.append("missed")
        habit_week[habit["id"]] = statuses
        
        habit_stats[habit["id"]] = {}
        for stat in ["done", "missed"]:
            habit_stats[habit["id"]][stat] = statuses.count(stat)
        
        habit_stats[habit["id"]]["expected"] = habit_stats[habit["id"]]["done"] + habit_stats[habit["id"]]["missed"]
        
        if habit_stats[habit["id"]]["expected"] > 0:
            habit_stats[habit["id"]]["percent"] = round(habit_stats[habit["id"]]["done"] / habit_stats[habit["id"]]["expected"] * 100)
        else:
            habit_stats[habit["id"]]["percent"] = 0
    
    goal_stats = {}
    
    for goal in goal_rows:
        goal_stats[goal["id"]] = {}
        deadline = datetime.strptime(goal["deadline"], "%Y-%m-%d").date()
        goal_stats[goal["id"]]["days_left"] = (deadline - today).days
    
    goal_habits = {}
    
    for row in habit_rows:
        if row["goal_id"]:
            if row["goal_id"] not in goal_habits:
                goal_habits[row["goal_id"]] = []
            goal_habits[row["goal_id"]].append(row)
    
    goal_progress = {}
    
    for row in goal_rows:
        expected = 0
        actual = 0
        habit_ids = goal_habits.get(row["id"], [])
        
        for habit in habit_ids:
            weekdays = habit_days.get(habit["id"], [])
            start = datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M:%S").date()
            today = date.today()
            num_days = (today - start).days
            
            for i in range(num_days):
                day = start + timedelta(days=i)
                if day.weekday() in weekdays:
                    expected += 1
            
            for log in habit_logs_rows:
                if log["habit_id"] == habit["id"]:
                    actual += 1
        
        if expected > 0:
            percent = (actual / expected * 100)
        else:
            percent = 0
        
        goal_progress[row["id"]] = percent
    
    return render_template("report.html", habit_rows=habit_rows, habit_days=habit_days, habit_week=habit_week, habit_stats=habit_stats,
                            goal_rows=goal_rows, goal_stats=goal_stats, goal_habits=goal_habits, goal_progress=goal_progress,
                            days=days, day_abbr=day_abbr)