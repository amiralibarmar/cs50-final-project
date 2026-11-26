from flask import redirect, render_template, session
from functools import wraps
from datetime import datetime, date, timedelta, timezone

def login_required(f):
    """
    Decorate routes to require login.

    https://flask.palletsprojects.com/en/latest/patterns/viewdecorators/
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)

    return decorated_function

def utc_to_local_date(created_at):
    utc_time = datetime.strptime(created_at, "%Y-%m-%d %H:%M:%S")
    utc_time = utc_time.replace(tzinfo=timezone.utc)
    local_time = utc_time.astimezone()
    return local_time.date()

def error(message, code):
    return render_template("error.html", message=message, code=code), code

def get_habit_days(db, user_id):
    habit_days_rows = db.execute("SELECT weekday, habit_id FROM habit_days WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                    user_id)
    
    habit_days = {}
    for row in habit_days_rows:
        if row["habit_id"] not in habit_days:
            habit_days[row["habit_id"]] = []
        habit_days[row["habit_id"]].append(row["weekday"])
        
    return habit_days

def get_goal_habits(habit_rows):
    goal_habits = {}
    for row in habit_rows:
        if row["goal_id"]:
            if row["goal_id"] not in goal_habits:
                goal_habits[row["goal_id"]] = []
            goal_habits[row["goal_id"]].append(row)
    
    return goal_habits

def calculate_goal_progress(db, user_id):
    goal_rows = db.execute("SELECT * FROM goals WHERE user_id = ? AND status = ?",
                            user_id, "active")
    habit_rows = db.execute("SELECT * FROM habits WHERE user_id = ?",
                            user_id)
    habit_logs_rows = db.execute("SELECT * FROM habit_logs WHERE habit_id IN (SELECT id FROM habits WHERE user_id = ?)",
                                user_id)

    habit_days = get_habit_days(db, user_id)
    
    goal_habits = get_goal_habits(habit_rows)
    
    goal_progress = {}
        
    for row in goal_rows:
        expected = 0
        actual = 0
        habit_ids = goal_habits.get(row["id"], [])
        
        for habit in habit_ids:
            weekdays = habit_days.get(habit["id"], [])
            start = utc_to_local_date(row["created_at"])
            today = date.today()
            num_days = (today - start).days
            
            for i in range(num_days):
                day = start + timedelta(days=i)
                if day.weekday() in weekdays:
                    expected += 1
            
            for log in habit_logs_rows:
                if log["habit_id"] == habit["id"] and log["date"] < today.strftime("%Y-%m-%d"):
                    actual += 1
        
        if expected > 0:
            percent = (actual / expected * 100)
        else:
            percent = 0
        
        goal_progress[row["id"]] = percent
        
    return goal_progress

def update_goal_status(db, user_id):
    db.execute("UPDATE goals SET status = ? WHERE user_id = ? AND status = ? AND deadline < ?",
                "inactive", user_id, "active", date.today().strftime("%Y-%m-%d"))
