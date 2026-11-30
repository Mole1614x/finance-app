"""Native financial insights based on committed demo ledger transactions."""
from calendar import Calendar
from datetime import datetime, timezone
from uuid import uuid4
from kivy.uix.gridlayout import GridLayout
from kivy.uix.switch import Switch
from kivy.uix.widget import Widget
from kivy.metrics import dp
try:
    from .onboarding_ui import label, field, button
    from .dashboard_data import inr
    from .payment_data import parse_amount
    from .expense_calendar import day_history_bounds
    from .ui_components import GlassCard
except ImportError:
    from onboarding_ui import label, field, button
    from dashboard_data import inr
    from payment_data import parse_amount
    from expense_calendar import day_history_bounds
    from ui_components import GlassCard

def money(value):
    return inr(value) if value is not None else "Not set / unavailable"

def install_analytics_screens(manager, make, nav, go, run):
    screen, outer, body = make("analytics", "Financial insights")
    body.add_widget(label("Simulated transactions only. Month boundaries use UTC.", 60))
    month = field("Month YYYY-MM")
    month.text = datetime.now(timezone.utc).strftime("%Y-%m")
    body.add_widget(month)
    report = label("", 220)
    categories = label("", 220)
    status = label("", 60)
    body.add_widget(GlassCard(label("Monthly overview", 36, "H6", align="left"), report))
    body.add_widget(GlassCard(label("Spending by category", 36, "H6", align="left"), categories))
    body.add_widget(status)
    budget = field("Monthly spending budget in INR")
    body.add_widget(budget)

    def show(data):
        report.text = "\n".join([
            "Received: " + money(data["received_minor"]),
            "Spent: " + money(data["spent_minor"]),
            "Cashback: " + money(data["cashback_minor"]),
            "Opening funds: " + money(data["opening_funds_minor"]),
            "Budget: " + money(data["budget_limit_minor"]),
            "Budget remaining: " + money(data["budget_remaining_minor"]),
            "Estimated month spending: " + money(data["forecast_spending_minor"]),
        ])
        categories.text = "\n".join(r["category"] + ": " + money(r["amount_minor"]) for r in data["categories"]) or "No expenses."
    def load():
        value = month.text.strip()
        report.text = categories.text = ""
        run(lambda: manager.auth_client.insights(value), show, status)
    def save_budget():
        try:
            amount = parse_amount(budget.text)
        except ValueError as exc:
            status.text = str(exc)
            return
        value = month.text.strip()
        def saved(_):
            budget.text = ""
            load()
        run(lambda: manager.auth_client.set_budget(value, amount), saved, status)
    body.add_widget(button("Save budget", save_budget))
    body.add_widget(button("Refresh / select month", load, True))
    body.add_widget(button("Expense calendar", lambda: go("expense_calendar"), True))
    body.add_widget(button("Savings goal", lambda: go("savings"), True))
    body.add_widget(button("Anomaly review", lambda: go("risk_review"), True))
    body.add_widget(button("Financial assistant", lambda: go("assistant"), True))
    body.add_widget(button("Home", lambda: go("home"), True))
    screen.bind(on_pre_enter=lambda *_: load())
    nav(outer)

    calendar, outer, body = make("expense_calendar", "Expense calendar")
    body.add_widget(label("Demo transaction dates use UTC.", 36))
    calendar_month = field("Month YYYY-MM")
    body.add_widget(calendar_month)
    totals = label("", 72)
    body.add_widget(GlassCard(totals))
    grid = GridLayout(cols=7, spacing=dp(2), size_hint_y=None)
    grid.bind(minimum_height=grid.setter("height"))
    body.add_widget(grid)
    day_heading = label("", 72)
    entries = label("", 60)
    calendar_status = label("", 60)
    body.add_widget(GlassCard(day_heading, entries))
    body.add_widget(calendar_status)
    selected_day = None
    next_offset = None

    def show_transactions(offset=0):
        nonlocal next_offset
        if selected_day is None:
            return
        since, until = day_history_bounds(selected_day)

        def loaded(data):
            nonlocal next_offset
            lines = [
                item["kind"].title() + " · " + money(item["amount_minor"])
                for item in data["items"]
            ]
            if offset:
                entries.text += "\n" + "\n".join(lines)
            else:
                entries.text = "\n".join(lines) or "No transactions on this date."
            next_offset = data["next_offset"]
            more.disabled = next_offset is None

        run(lambda: manager.auth_client.transactions(offset=offset, since=since, until=until),
            loaded, calendar_status)

    def select_day(day, data):
        nonlocal selected_day, next_offset
        if getattr(manager, "dashboard_busy", False):
            return
        selected_day, next_offset = day, None
        index = day.day - 1
        day_heading.text = (
            f"{day:%d %b %Y}\nReceived {money(data['daily_received_minor'][index])}"
            f" · Spent {money(data['daily_spent_minor'][index])}"
            f" · Cashback {money(data['daily_cashback_minor'][index])}"
        )
        entries.text = ""
        more.disabled = True
        show_transactions()

    def show_calendar(data):
        year, number = map(int, data["month"].split("-"))
        totals.text = (
            f"Received {money(data['received_minor'])} · Spent {money(data['spent_minor'])}"
            f"\nCashback {money(data['cashback_minor'])}"
        )
        for weekday in ("M", "T", "W", "T", "F", "S", "S"):
            grid.add_widget(label(weekday, 30))
        for day in Calendar().itermonthdates(year, number):
            if day.month == number:
                grid.add_widget(button(str(day.day), lambda day=day: select_day(day, data), True))
            else:
                grid.add_widget(Widget(size_hint_y=None, height=dp(48)))

    def load_calendar():
        nonlocal selected_day, next_offset
        if getattr(manager, "dashboard_busy", False):
            return
        selected_day, next_offset = None, None
        more.disabled = True
        grid.clear_widgets()
        totals.text = day_heading.text = entries.text = ""
        value = calendar_month.text.strip()
        run(lambda: manager.auth_client.insights(value), show_calendar, calendar_status)

    def enter_calendar(*_):
        calendar_month.text = month.text
        load_calendar()

    more = button("Load more transactions", lambda: show_transactions(next_offset), True)
    more.disabled = True
    body.add_widget(more)
    body.add_widget(button("Load month", load_calendar))
    body.add_widget(button("Back to insights", lambda: go("analytics"), True))
    calendar.bind(on_pre_enter=enter_calendar)
    nav(outer)

    savings, outer, body = make("savings", "Savings goal")
    body.add_widget(label("One demo goal tracks your existing savings account balance. It does not reserve funds.", 100))
    goal_report = label("", 120)
    title = field("Goal name")
    target = field("Target in INR")
    transfer = field("Move INR from checking to savings")
    goal_status = label("", 72)
    body.add_widget(GlassCard(goal_report))
    body.add_widget(GlassCard(label("Set your goal", 36, "H6", align="left"), title, target))
    body.add_widget(GlassCard(transfer))
    body.add_widget(goal_status)
    pending = {}
    def show_goal(data):
        goal_report.text = (data["title"] or "No goal yet") + "\nSaved: " + money(data["saved_minor"]) + "\nTarget: " + money(data["target_minor"]) + "\nRemaining: " + money(data["remaining_minor"])
    def load_goal():
        goal_report.text = ""
        run(manager.auth_client.goal, show_goal, goal_status)
    def save_goal():
        try:
            value = parse_amount(target.text)
        except ValueError as exc:
            goal_status.text = str(exc)
            return
        name = title.text
        run(lambda: manager.auth_client.set_goal(name, value), show_goal, goal_status)
    def move_savings():
        try:
            amount = parse_amount(transfer.text)
        except ValueError as exc:
            goal_status.text = str(exc)
            return
        token = manager.auth_client.access
        if pending.get("token") != token:
            pending.clear()
        if pending and pending["amount"] != amount:
            goal_status.text = "Resolve the earlier transfer using its original amount first."
            return
        if not pending:
            pending.update(token=token, amount=amount, key=str(uuid4()))
        key = pending["key"]
        def done(_):
            pending.clear()
            transfer.text = ""
            load_goal()
        run(lambda: manager.auth_client.move("checking", "savings", amount, key), done, goal_status)
    body.add_widget(button("Save goal", save_goal))
    body.add_widget(button("Confirm / retry demo savings transfer", move_savings))
    body.add_widget(label("Retry an uncertain transfer with the same amount and session. Restart recovery is not supported.", 80))
    body.add_widget(button("Refresh", load_goal, True))
    body.add_widget(button("Home", lambda: go("home"), True))
    savings.bind(on_pre_enter=lambda *_: load_goal())
    nav(outer)

    risk, outer, body = make("risk_review", "Demo anomaly review")
    body.add_widget(label("Isolation Forest trained on synthetic data. Flags do not prove fraud and never block a payment.", 100))
    risk_report = label("", 160)
    risk_flags = label("", 180)
    risk_status = label("", 64)
    body.add_widget(GlassCard(risk_report))
    body.add_widget(GlassCard(risk_flags))
    body.add_widget(risk_status)
    def show_risk(data):
        risk_report.text = ("Month: " + data["month"] + "\nEvaluated: " + str(data["evaluated_count"]) +
                            "\nML review flags: " + str(data["flagged_count"]) +
                            "\n" + ("Insufficient prior history" if data["status"] == "insufficient_history" else data["note"]))
        risk_flags.text = "\n\n".join(money(row["amount_minor"]) + " | Review suggested\n" +
                            str(row["amount_to_prior_median"]) + "× prior median; " +
                            str(row["prior_hour_expense_count"]) + " earlier expenses in one hour\nReference: " +
                            row["transaction_id"] for row in data["flags"]) or "No ML review flags."
    def load_risk():
        value = month.text.strip()
        risk_report.text = risk_flags.text = ""
        run(lambda: manager.auth_client.risk_review(value), show_risk, risk_status)
    risk.bind(on_pre_enter=lambda *_: load_risk())
    risk.bind(on_leave=lambda *_: (setattr(risk_report, "text", ""), setattr(risk_flags, "text", "")))
    body.add_widget(button("Refresh", load_risk, True))
    body.add_widget(button("Back to insights", lambda: go("analytics"), True))
    nav(outer)

    assistant, outer, body = make("assistant", "Financial assistant")
    body.add_widget(label("Local assistant by default. Optional Gemini explanations send fictional aggregate amounts and fixed categories only to Google. No real data or financial advice.", 120))
    body.add_widget(label("Allow Gemini for this screen (optional)", 48))
    consent = Switch(active=False, size_hint_y=None, height=dp(48))
    body.add_widget(consent)
    answer = label("", 240)
    error = label("", 60)
    body.add_widget(GlassCard(answer))
    body.add_widget(error)
    def ask(topic):
        allow_external = consent.active
        answer.text = ""
        def show_answer(data):
            info = data["answer"]
            if topic == "spending":
                answer.text = "Spent this month: " + money(info["spent_minor"]) + "\n" + "\n".join(x["category"] + ": " + money(x["amount_minor"]) for x in info["categories"])
            elif topic == "budget":
                answer.text = "Budget: " + money(info["limit_minor"]) + "\nRemaining: " + money(info["remaining_minor"])
            elif topic == "savings":
                answer.text = "Saved: " + money(info["saved_minor"]) + "\nTarget: " + money(info["target_minor"])
            else:
                answer.text = info["note"] + "\n" + ("\n".join(money(x["amount_minor"]) + " — review suggested" for x in info["flags"]) or "No flags from the current heuristic.")
                ml = info["ml_review"]
                answer.text += "\nML reviewed: " + str(ml["evaluated_count"]) + "; flagged: " + str(ml["flagged_count"]) + "\n" + ml["note"]
            if data.get("engine") == "gemini":
                answer.text += "\n\nGemini explanation (may be inaccurate):\n" + data["explanation"]
            elif allow_external:
                answer.text += "\n\nGemini unavailable; local facts shown."
        run(lambda: manager.auth_client.assistant(topic, allow_external), show_answer, error)
    for topic, name in (("spending", "Spending summary"), ("budget", "Budget status"), ("savings", "Savings progress"), ("risk", "Unusual spending")):
        body.add_widget(button(name, lambda topic=topic: ask(topic)))
    body.add_widget(button("Back home", lambda: go("home"), True))
    def reset_assistant(*_):
        answer.text = error.text = ""
        consent.active = False
    assistant.bind(on_leave=reset_assistant)
    nav(outer)
