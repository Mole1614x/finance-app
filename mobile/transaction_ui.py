"""Authenticated transaction history, filters and receipt view."""
from kivy.metrics import dp
from datetime import datetime, timezone
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.spinner import Spinner
from kivy.core.clipboard import Clipboard
try:
    from .onboarding_ui import label, button
    from .transaction_data import row_label, receipt_text, NAMES, time_label
    from .ui_components import GlassCard, field, ActionRow, TransactionRow, success_badge
except ImportError:
    from onboarding_ui import label, button
    from transaction_data import row_label, receipt_text, NAMES, time_label
    from ui_components import GlassCard, field, ActionRow, TransactionRow, success_badge

def install_transaction_screens(manager, make, nav, go, run):
    screen, outer, body = make("transactions", "Transaction history")
    body.add_widget(label("Completed demo transactions only. No real money.", 56))
    names = {"All": "all", "Opening funds": "opening", "Internal transfers": "internal",
             "Money sent": "sent", "Money received": "received", "Bills / recharge": "service", "Cashback": "reward"}
    selector = Spinner(text="All", values=list(names), size_hint_y=None, height=dp(48))
    selector.background_normal = ""
    selector.background_color = (.24,.34,.67,1)
    search = field("Search loaded transactions")
    body.add_widget(GlassCard(search))
    filters = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(4))
    for title, kind in (("All", "All"), ("Sent", "Money sent"), ("Received", "Money received")):
        filters.add_widget(button(title, lambda kind=kind: apply_filter(kind), True))
    body.add_widget(filters)
    body.add_widget(GlassCard(selector))
    items = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    items.bind(minimum_height=items.setter("height"))
    body.add_widget(items)
    status = label("", 60)
    body.add_widget(status)
    state = {"next": None, "rows": []}
    detail, detail_outer, detail_body = make("transaction_receipt", "Demo receipt")
    detail_label = label("", 300)
    detail_body.add_widget(success_badge())
    detail_body.add_widget(label("Payment completed", 48, "H5"))
    detail_body.add_widget(GlassCard(detail_label))
    copied = label("", 40)
    detail_body.add_widget(copied)
    def copy_receipt():
        if detail_label.text:
            Clipboard.copy(detail_label.text)
            copied.text = "Demo receipt copied."
    detail_body.add_widget(button("Copy receipt", copy_receipt))
    detail_body.add_widget(button("Back to history", lambda: go("transactions"), True))
    nav(detail_outer)

    def show_detail(reference):
        def ready(data):
            detail_label.text = receipt_text(data)
            copied.text = ""
            go("transaction_receipt")
        run(lambda: manager.auth_client.transaction(reference), ready, status)

    def redraw(*_):
        query = search.text.casefold().strip()
        items.clear_widgets()
        last_date = None
        for row in state["rows"]:
            if query and query not in row_label(row).casefold() and query not in str(row.get("id", "")).casefold():
                continue
            day = datetime.fromtimestamp(row["created_at"], timezone.utc).date()
            if day != last_date:
                items.add_widget(label(day.strftime("%d %b %Y") + " · UTC", 28, "Caption", align="left"))
                last_date = day
            kind = NAMES.get(row["kind"], "Transaction")
            name = row.get("counterparty_name") or kind
            items.add_widget(GlassCard(TransactionRow(row, lambda ref=row["id"]: show_detail(ref))))
    search.bind(text=redraw)

    def load(offset=0):
        kind = names[selector.text]
        def render(data):
            if selector.text != next(k for k, v in names.items() if v == kind):
                return
            if offset == 0:
                state["rows"] = []
            state["rows"].extend(data["items"])
            redraw()
            state["next"] = data["next_offset"]
            more.disabled = state["next"] is None
            if not data["items"] and offset == 0:
                status.text = "No transactions found."
        if offset == 0:
            items.clear_widgets()
            state["rows"] = []
            state["next"] = None
            more.disabled = True
        run(lambda: manager.auth_client.transactions(kind, offset), render, status)

    def apply_filter(kind):
        if manager.dashboard_busy:
            return
        selector.text = kind
        load()

    def next_page():
        if state["next"] is not None:
            load(state["next"])

    more = button("Load more", next_page, True)
    more.disabled = True
    body.add_widget(more)
    body.add_widget(button("Refresh / apply filter", lambda: load(), True))
    body.add_widget(button("Back to home", lambda: go("home"), True))
    nav(outer)
    screen.bind(on_pre_enter=lambda *_: load())
    screen.bind(on_leave=lambda *_: (state["rows"].clear(), items.clear_widgets(), setattr(search, "text", "")))
    detail.bind(on_leave=lambda *_: setattr(detail_label, "text", ""))
