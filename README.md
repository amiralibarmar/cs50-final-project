# Habit Tracker
#### Video Demo: <URL HERE>
#### Description:

Habit Tracker is a web app that lets us track our goals, or create new habits for ourselves and track them. I needed a web app like this myself, so I decided to build it on my own. Every feature it has is something I genuinely found useful. Each user has their own account, and users can do a lot in the app, including adding goals, adding habits, writing journals, and keeping a to-do list.

## Goals and habits

Each user can have at most 2 active goals at the same time. I made this decision based on my own experience. Each goal has at least 3 habits that help the user get closer to the goal. This is also based on my own experience: without strong habits, a person can't reach their goals. Because of this, it is not possible to have fewer than 3 habits for a goal.

Each goal has a deadline, and on that date the goal becomes inactive. The user can easily extend the deadline if more time is needed. However, if the user already has 2 active goals, they can't extend the deadline of an inactive goal, because that would make it active again and the user would have 3 active goals, which contradicts how the app works. Each active goal has a progress bar that shows how much of the work that should have been done is actually done. A goal can easily be deleted at any time.

There are 2 types of habits: (1) habits that belong to a goal, and (2) habits that don't belong to any goal. A user can have an unlimited number of habits. Each habit has weekdays, which are the days of the week the habit is scheduled for. A habit can easily be deleted too.

## Routes

**Register and login.** On the register page the user creates an account with a name, email, username, password and password confirmation. The username must be at least 8 characters long and can only contain English letters, numbers and `_`. The password must be at least 8 characters long and must match its confirmation. Usernames and emails are unique and are always stored in lowercase, so uppercase and lowercase don't matter. After registering, the user is redirected to the index page. On the login page the user logs in with a username or email and a password. All other routes need a login.

**Today (`/today`).** This is the route users use the most, because here they can mark the habits of the day as done or undone. They can also write a journal for that day, or for any of the past 7 days (but not for the future). The to-do list is on this route too. To-dos are not linked to any goal or habit. They are a list of specific tasks that usually happen only once. A user can have an unlimited number of to-dos and can easily delete them. Only today's to-dos are shown.

**Index (`/`).** This is the page the user sees after login or register. It has 3 sections:
1. Goals: the user's active goals, with a progress bar and the number of habits of each goal.
2. This week: a table of the week (Monday to Sunday). Each row is a habit that belongs to a goal (type 1), and each column is a day. Each cell is one of these: *done* (the habit was scheduled that day and was completed), *off* (the habit is not scheduled for that day of the week), *missed* (it was scheduled but not completed), *n/a* (that day is before the habit was created), *upcoming* (it is scheduled, but that day hasn't come yet), or *today* (it is scheduled for today but is not done yet).
3. Habits: a simple list of all active habits (type 1 and type 2).

**Goals (`/goal`).** This route has 2 main sections: the goals and the add goal form. In the goals section the user sees all their goals, both active and expired ones. Each goal shows its name, its status (active or inactive), its deadline and all of its habits. Active goals also have a progress bar, exactly like the one on the index page. Inactive goals don't have a progress bar. The habits of active goals can be seen in the other routes too (index, today and report), but they can only be removed in the habits route. The habits of inactive goals are shown only here. Each goal also has a menu (for both active and inactive goals) with 2 options: extend the deadline, or delete the goal. In the add goal section, a form lets the user create a new goal with a name, a deadline and 3 habits (each with its weekdays). Remember that a user can have only 2 active goals.

**Habits (`/habit`).** This route also has 2 main sections: the habit list and the add habit form. The list is a table of all the user's habits (except habits of inactive goals), with the name of each habit, the goal it belongs to (or "None" if it doesn't belong to any goal) and its weekdays. Next to each habit there is a remove button. Clicking it opens a popup that asks the user to confirm, because a removed habit can't be brought back. A habit can't be removed if that would leave its goal with fewer than 3 habits. In the second section, a form lets the user add a new habit. Each habit needs a name and weekdays. A habit can optionally be linked to a goal with a dropdown, which only shows active goals, and its default option is "No goal".

**Journal (`/journal`).** This route is a collection of all the journals the user has written. Each page shows 20 journals, sorted by date from newest to oldest, and only the journals of the last year are shown. Clicking a journal opens a popup with its full text. The "add journal" button redirects to the today route, where journals are written. The maximum length of a journal is 1,000 characters, and this is checked in the today route.

**Report (`/report`).** This route has 4 main sections: goals progress, goals, habits progress and habits. It was built so that in the future we could send each user a weekly report using n8n (this is not implemented yet). That is why some of its content is repeated: the user can see everything about their goals and habits in one route. Goals progress is a table of the user's active goals with the name and progress bar of each goal. Goals is a table of the user's active goals with the name, the deadline (and the days left) and the habits of each goal. Habits progress is a table of all the user's habits (except habits of inactive goals) showing the trend of the last 7 days (yesterday and the 6 days before it, not including today). It is just like the table in the index route, but it shows all habits, even those without a goal. Next to the trend there is a progress column: the number of completed days divided by the number of days the habit was scheduled in those 7 days, with a percentage. Habits is a list of all the user's habits (again without habits of inactive goals) with the name, the goal (or "-") and the weekdays.

**Profile (`/profile`).** This route has 2 main sections: the user's information and the change password form. The information is what we get from the user at register: name, email, username, and the date the account was created. Under it there are 2 buttons: logout and delete account. Logout opens a popup that asks the user to confirm, and then redirects to the login route. Delete account opens a popup that asks for the account password. If the password is correct, the user is completely deleted from the database. The change password form needs the current password, the new password and its confirmation. The new password can't be the same as the current one. After changing the password, the user is redirected to the login route.

## Design Choices

- **2 tables for habits.** The `habit_days` table stores the weekdays of each habit, which means it says on which days the habit is scheduled. The `habit_logs` table, as its name says, stores the logs of the habits.
- **Only today in the today route.** If the user could change the past and future days, we could not track accurately what the user really did and what they really didn't.
- **Journals can't be deleted.** I thought it was not logical to let the user delete a journal, because it is already written. Instead, I designed it so that the user can write 2 journals for each day. If the user left something out, they can add a second journal, but nothing is deleted.
- **Flash messages for errors.** Normal users (people who don't use dev tools or curl) can run into some errors. I first planned to redirect them to an error page, but it didn't look nice, so I decided to show these errors with flash messages. The error page is still used for broken or modified requests.
- **UTC and local time.** Times are stored in the database in UTC, but the user works with their local time. For example, if a user creates a habit at 1 AM in Dubai, it is still the previous day in UTC. Without conversion, the app would think the habit was created a day earlier, and that day would count as "missed" in the chart and progress, even though the habit didn't exist yet. So I convert UTC dates to local dates when showing and calculating things.

## Files

- **app.py:** the main file of the app (Flask). All routes are here: `/register`, `/login`, `/`, `/goal`, `/habit`, `/today`, `/journal`, `/report` and `/profile`. The constants of the app (like `MAX_ACTIVE_GOALS` and `MIN_HABITS_PER_GOAL`) are also defined at the top of this file.
- **helpers.py:** helper functions used in several routes, such as `login_required` (blocks access without login), `error` (shows the error page), `update_goal_status` (makes expired goals inactive), `calculate_goal_progress` (calculates the progress percentage of each goal), `get_habit_days` and `get_goal_habits` (prepare data for the pages) and `utc_to_local_date` (converts UTC time to the local date).
- **schema.sql:** the structure of the database. Its tables are `users`, `goals`, `habits`, `habit_days`, `habit_logs`, `todos` and `journal_entries`.
- **habits.db:** a SQLite database that has a demo user with sample data.
- **requirements.txt:** the libraries the app needs.
- **templates/:** all the HTML pages. `layout.html` is the shared layout (menu and footer), and the others (`index.html`, `goal.html`, `habit.html`, `today.html`, `journal.html`, `report.html`, `profile.html`, `login.html`, `register.html` and `error.html`) are one page each. The popups (like the delete confirmation) are written with JavaScript inside these files.
- **static/styles.css:** the style of the whole site.

## How to Run

1. (Recommended) Create a virtual environment and activate it:
   `python3 -m venv venv` and then `source venv/bin/activate`
2. Install the libraries:
   `pip install -r requirements.txt`
3. The `habits.db` file comes with the project and has the demo user with sample data. If it is missing, create an empty database with this command (then you need to register yourself):
   `sqlite3 habits.db < schema.sql`
4. Run the app:
   `flask run`
   and open `http://127.0.0.1:5000` in your browser.
5. To see the sample data, log in with this account:
   username: `user_demo`
   password: `12345678`

## AI Usage

In this project I also got help from AI, specifically from Claude. Claude helped me a lot with writing the CSS of this project: I told it exactly how the design should look, Claude wrote it, and then I checked it to make sure there were no problems. The rest of the project, like the logic of the routes, the database and the big parts of the templates, was written completely by me, except for a few small things, like the header and footer of `layout.html`, the flash messages (because I wanted all of them to be exactly similar), and formatting the project with the style50 standard. Claude also helped me debug different parts of the project. Where I could not find a problem myself, I asked Claude for help so I could see the problem from another point of view.
