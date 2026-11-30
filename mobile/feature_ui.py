"""Native UI for implemented search, session and read-only invoice APIs."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
try:
    from .ui_components import label, field, button, GlassCard, TransactionRow
    from .dashboard_data import inr
except ImportError:
    from ui_components import label, field, button, GlassCard, TransactionRow
    from dashboard_data import inr


def install_feature_screens(manager, make, nav, go, run, sign_out):
    search_screen, outer, body = make("smart_search", "Smart transaction search")
    body.add_widget(label("Search your demo history using supported phrases. Dates use UTC.", 56))
    query = field("Enter a search phrase")
    body.add_widget(GlassCard(query))
    status = label("", 48)
    results = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    results.bind(minimum_height=results.setter("height"))
    state = {"query": "", "offset": None}
    def search(phrase, offset=0):
        if manager.dashboard_busy:
            return
        phrase = phrase.strip()
        if not phrase or len(phrase) > 160:
            status.text = "Enter a search phrase of 1–160 characters."
            return
        if offset == 0:
            results.clear_widgets()
            state.update(query=phrase, offset=None)
            more.disabled = True
        def loaded(data):
            for item in data["items"]:
                results.add_widget(GlassCard(label(
                    item["kind"].title() + " · " + inr(item["amount_minor"]) + "\n" +
                    (item.get("counterparty_name") or "") + "\n" +
                    datetime.fromtimestamp(item["created_at"], timezone.utc).strftime("%d %b %Y, %H:%M UTC"),
                    82, align="left")))
            if not data["items"] and offset == 0:
                status.text = "No matching transactions."
            state["offset"] = data["next_offset"]
            more.disabled = state["offset"] is None
        run(lambda: manager.auth_client.search_transactions(phrase, offset), loaded, status)
    body.add_widget(button("Search", lambda: search(query.text)))
    query.bind(on_text_validate=lambda *_: search(query.text))
    for example in ("Show expenses last month", "Transactions above ₹1,000", "Find my largest payment this month"):
        def choose(example=example):
            query.text = example
            search(example)
        body.add_widget(button(example, choose, True))
    body.add_widget(status)
    body.add_widget(results)
    more = button("Load more", lambda: search(state["query"], state["offset"]) if state["offset"] is not None else None, True)
    more.disabled = True
    body.add_widget(more)
    def clear_search(*_):
        query.text = status.text = ""
        results.clear_widgets()
        state.update(query="", offset=None)
        more.disabled = True
    search_screen.bind(on_leave=clear_search)
    nav(outer)

    sessions, outer, body = make("active_sessions", "Active sessions")
    body.add_widget(label("Review authenticated demo sessions and revoke access. Device names are not tracked.", 76))
    session_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    session_list.bind(minimum_height=session_list.setter("height"))
    session_status = label("", 56)
    body.add_widget(session_list)
    body.add_widget(session_status)
    def show_sessions(data):
        session_list.clear_widgets()
        for item in data["items"]:
            expires = datetime.fromtimestamp(item["expires_at"], timezone.utc).strftime("%d %b %Y, %H:%M UTC")
            card = GlassCard(label("Current session" if item["current"] else "Other session", 36, "H6", align="left"),
                             label("Expires: " + expires, 44, "Caption", align="left"))
            if not item["current"]:
                card.add_widget(button("Revoke this session", lambda sid=item["id"]: review_revoke(sid), True))
            session_list.add_widget(card)
        if not data["items"]:
            session_status.text = "No active sessions."
    def load_sessions():
        session_list.clear_widgets()
        run(manager.auth_client.active_sessions, show_sessions, session_status)
    sessions.bind(on_pre_enter=lambda *_: load_sessions())
    sessions.bind(on_leave=lambda *_: (session_list.clear_widgets(), setattr(session_status, "text", "")))
    body.add_widget(button("Refresh sessions", load_sessions, True))
    body.add_widget(button("Sign out all sessions", lambda: review_revoke(None), True))
    nav(outer)
    _, _, confirm_body = make("session_revoke", "Confirm session revocation")
    confirmation = label("", 88)
    confirm_status = label("", 60)
    confirm_body.add_widget(GlassCard(confirmation))
    confirm_body.add_widget(confirm_status)
    chosen = {"id": None, "token": None}
    def review_revoke(sid):
        chosen.update(id=sid, token=manager.auth_client.access)
        confirmation.text = "Sign out from every session, including this device?" if sid is None else "Revoke access for the selected other session?"
        confirm_status.text = ""
        go("session_revoke")
    def confirm_revoke():
        if manager.dashboard_busy or chosen["token"] != manager.auth_client.access:
            return
        sid = chosen["id"]
        if sid is None:
            run(manager.auth_client.revoke_all_sessions, lambda _: sign_out(), confirm_status)
        else:
            run(lambda: manager.auth_client.revoke_session(sid), lambda _: go("active_sessions"), confirm_status)
    confirm_body.add_widget(button("Confirm revocation", confirm_revoke))
    confirm_body.add_widget(button("Cancel", lambda: go("active_sessions"), True))

    invoice, outer, body = make("invoice_preview", "Demo invoice preview")
    body.add_widget(label("Calculate an invoice only. No merchant account, saved invoice, tax advice or payment is created.", 80))
    lines_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    lines_box.bind(minimum_height=lines_box.setter("height"))
    body.add_widget(lines_box)
    lines = []
    def add_line():
        if len(lines) >= 10:
            invoice_status.text = "This preview supports up to 10 items."
            return
        description, quantity, price = field("Demo item or service"), field("Quantity", numeric=True), field("Unit price INR")
        quantity.text = "1"
        card = GlassCard(description, quantity, price)
        record = (description, quantity, price, card)
        def remove():
            if len(lines) > 1:
                lines.remove(record)
                lines_box.remove_widget(card)
        card.add_widget(button("Remove item", remove, True))
        lines.append(record)
        lines_box.add_widget(card)
    body.add_widget(button("Add line item", add_line, True))
    discount, tax = field("Discount INR"), field("Simulated tax rate %")
    discount.text = "0"
    tax.text = "0"
    body.add_widget(GlassCard(discount, tax))
    invoice_status = label("", 64)
    preview = label("", 150, "H6", align="left")
    def minor(value, maximum):
        try:
            number = Decimal(value.strip()) * 100
        except InvalidOperation:
            raise ValueError("Enter a valid decimal amount.") from None
        if not number.is_finite() or number < 0 or number > maximum or number != number.to_integral_value():
            raise ValueError("Use a non-negative amount with at most two decimal places, within limits.")
        return int(number)
    def calculate():
        if manager.dashboard_busy:
            return
        try:
            payload = []
            for description, quantity, price, _ in lines:
                name = description.text.strip()
                count = int(quantity.text)
                if not 1 <= len(name) <= 120 or not 1 <= count <= 1000:
                    raise ValueError("Enter a description and a quantity from 1 to 1000.")
                payload.append({"description": name, "quantity": count, "unit_price_minor": minor(price.text, 100_000_000)})
            rebate, basis = minor(discount.text, 100_000_000), minor(tax.text, 10_000)
        except (ValueError, InvalidOperation) as exc:
            invoice_status.text = str(exc)
            return
        preview.text = ""
        def loaded(data):
            preview.text = "\n".join((
                "Subtotal: " + inr(data["subtotal_minor"]),
                "Discount: " + inr(data["discount_minor"]),
                "Taxable: " + inr(data["taxable_minor"]),
                "Demo tax: " + inr(data["tax_minor"]),
                "Total: " + inr(data["total_minor"]),
            ))
        run(lambda: manager.auth_client.invoice_preview(payload, rebate, basis), loaded, invoice_status)
    body.add_widget(button("Calculate preview", calculate))
    body.add_widget(invoice_status)
    body.add_widget(GlassCard(preview))
    add_line()
    def clear_invoice(*_):
        lines_box.clear_widgets()
        lines.clear()
        preview.text = invoice_status.text = ""
        discount.text = tax.text = "0"
        add_line()
    invoice.bind(on_leave=clear_invoice)
    nav(outer)
