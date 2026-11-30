"""Payment screens using existing native UI primitives; no live payment rails."""
from copy import copy
from sqlite3 import Error as SQLiteError
from kivymd.app import MDApp
from uuid import uuid4
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.popup import Popup
from kivy.core.clipboard import Clipboard
try:
    from .onboarding_ui import label, button, field
    from .dashboard_data import inr
    from .payment_data import parse_amount, parse_identifier, parse_recipient
    from .pending_payment import PendingStore
    from .camera_ui import DemoScanner
    from .qr_decode import decode_gallery_file
    from .ui_components import success_badge, ActionRow, GlassCard, brand_surface, DemoPinPad, ProcessingRing
except ImportError:
    from onboarding_ui import label, button, field
    from dashboard_data import inr
    from payment_data import parse_amount, parse_identifier, parse_recipient
    from pending_payment import PendingStore
    from camera_ui import DemoScanner
    from qr_decode import decode_gallery_file
    from ui_components import success_badge, ActionRow, GlassCard, brand_surface, DemoPinPad, ProcessingRing

class QRDisplay(Widget):
    def __init__(self, **kwargs):
        super().__init__(size_hint_y=None, height=dp(240), **kwargs)
        self.matrix = []
        self.bind(pos=self.draw, size=self.draw)

    def show(self, matrix):
        self.matrix = matrix
        self.draw()

    def draw(self, *_):
        self.canvas.clear()
        if not self.matrix:
            return
        n = len(self.matrix)
        step = int(min(self.width, self.height) / n)
        if not step:
            return
        side = n * step
        x, y = round(self.center_x-side/2), round(self.center_y-side/2)
        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(pos=(x, y), size=(side, side))
            Color(0, 0, 0, 1)
            for row, values in enumerate(self.matrix):
                for col, dark in enumerate(values):
                    if dark:
                        Rectangle(pos=(x+col*step, y+(n-1-row)*step), size=(step, step))

def install_payment_screens(manager, make, nav, go, run):
    send, outer, body = make("send", "Send money")
    body.add_widget(label("Demo payment • no real funds", 24, "Caption"))
    recipient = field("To: demo mobile number or ARTH ID")
    amount = field("Enter amount (INR)")
    send_status = label("", 36)
    body.add_widget(label("Choose a recipient", 36, "H6", align="left"))
    target_header = GlassCard(label("Pay to", 30, "Subtitle1", align="left"), recipient)
    body.add_widget(target_header)
    def open_contact(number):
        if manager.dashboard_busy or not manager.auth_client.access:
            return
        recipient.text = number
        amount.text = ""
        go("send")
    manager.open_demo_contact = open_contact
    amount_screen, amount_outer, amount_body = make("send_amount", "Enter amount")
    recipient_banner = label("", 76, "H6", "#FFFFFF")
    brand_surface(recipient_banner, 20)
    amount_body.add_widget(recipient_banner)
    amount_status = label("", 42)
    amount_body.add_widget(label("Enter amount", 36, "Subtitle1"))
    amount_preview = label("₹0.00", 68, "H3", "#19243A")
    amount_card = GlassCard(amount_preview, amount)
    amount_body.add_widget(amount_card)
    def preview(*_):
        try:
            amount_preview.text = inr(parse_amount(amount.text))
        except ValueError:
            amount_preview.text = "₹0.00"
    amount.bind(text=preview)
    body.add_widget(send_status)
    keypad = GridLayout(cols=3, spacing=dp(8), size_hint_y=None)
    keypad.bind(minimum_height=keypad.setter("height"))
    def digit(value):
        if value == "⌫":
            amount.text = amount.text[:-1]
        elif value != "." or "." not in amount.text:
            if len(amount.text) < 10:
                amount.text += value
    for value in ("1","2","3","4","5","6","7","8","9",".","0","⌫"):
        keypad.add_widget(button(value, lambda key=value: digit(key), True, keypad=True))
    amount_body.add_widget(GlassCard(keypad))

    amount_body.add_widget(amount_status)
    amount_body.add_widget(button("Review transfer", lambda: prepare()))
    amount_body.add_widget(button("Change recipient", lambda: go("send"), True))
    def select_recipient():
        if manager.dashboard_busy:
            return
        try:
            parse_recipient(recipient.text)
        except ValueError as exc:
            send_status.text = str(exc)
            return
        recipient_banner.text = "Pay to\n" + recipient.text.strip()
        amount_status.text = ""
        go("send_amount")
    body.add_widget(button("Continue to amount", select_recipient))
    body.add_widget(label("Choose a demo contact", 36, "Subtitle1", align="left"))
    body.add_widget(ActionRow("Demo Receiver One", "account-circle-outline", lambda: setattr(recipient, "text", "9000000001"), "9000000001"))
    body.add_widget(ActionRow("Demo Receiver Two", "account-circle-outline", lambda: setattr(recipient, "text", "9000000002"), "9000000002"))
    contact_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
    contact_list.bind(minimum_height=contact_list.setter("height"))
    body.add_widget(contact_list)
    def show_contacts(data):
        contact_list.clear_widgets()
        if not data["contacts"]:
            contact_list.add_widget(label("No recent phone contacts."))
        for contact in data["contacts"]:
            phone = contact["phone"]
            contact_list.add_widget(button(contact["display_name"] + " • " + phone,
                lambda value=phone: setattr(recipient, "text", value), True))
    body.add_widget(button("Recent contacts", lambda: run(manager.auth_client.recent_contacts, show_contacts, send_status), True))

    # The overview board includes two UPI-entry states; keep identifier entry
    # and explicit review separate without advertising real UPI integration.
    id_entry, id_outer, id_body = make("send_id_entry", "Enter ARTH payment ID")
    id_input = field("ARTH demo ID")
    id_status = label("", 48)
    id_body.add_widget(label("Enter the recipient's demo payment ID.", 48, align="left"))
    id_body.add_widget(GlassCard(id_input))
    id_body.add_widget(id_status)
    _, id_review_outer, id_review_body = make("send_id_review", "Review recipient")
    id_preview = label("", 100, "H6")
    id_review_body.add_widget(GlassCard(id_preview))
    id_review_body.add_widget(label("Confirm the displayed demo recipient before entering the amount.", 56))
    checked_id = {"value": ""}
    def review_id():
        try:
            value = parse_identifier(id_input.text)
        except ValueError as exc:
            id_status.text = str(exc)
            return
        def resolved(data):
            checked_id["value"] = data["payment_id"]
            id_preview.text = (data.get("display_name") or "Demo recipient") + "\n" + data["payment_id"]
            go("send_id_review")
        run(lambda: manager.auth_client.resolve_payment(value), resolved, id_status)
    def choose_id():
        if checked_id["value"]:
            recipient.text = checked_id["value"]
            select_recipient()
    id_body.add_widget(button("Verify demo ID", review_id))
    id_body.add_widget(button("Back to contacts", lambda: go("send"), True))
    id_review_body.add_widget(button("Continue to amount", choose_id))
    id_review_body.add_widget(button("Edit ID", lambda: go("send_id_entry"), True))
    body.add_widget(button("Enter ARTH payment ID", lambda: go("send_id_entry"), True))
    id_entry.bind(on_pre_enter=lambda *_: (setattr(id_status, "text", ""), checked_id.update(value="")))
    nav(id_outer)
    nav(id_review_outer)

    draft = {}
    confirmation, confirm_outer, confirm_body = make("payment_confirm", "Confirm payment")
    summary = label("", 112, "H5")
    confirm_status = label("", 84)
    confirm_body.add_widget(GlassCard(label("Transfer details", 34, "Subtitle1", align="left"), summary))
    confirm_body.add_widget(confirm_status)
    success, success_outer, success_body = make("payment_success", "Payment successful")
    success_copy = label("", 128, "H6")
    success_body.add_widget(success_badge())
    success_body.add_widget(label("Payment successful", 48, "H5"))
    success_body.add_widget(GlassCard(success_copy))
    success_body.add_widget(button("Make another payment", lambda: go("send")))
    success_body.add_widget(button("Copy demo receipt", lambda: Clipboard.copy(success_copy.text) if success_copy.text else None, True))
    success_body.add_widget(button("Done", lambda: go("home"), True))
    nav(success_outer)

    _, _, processing_body = make("payment_processing", "Confirm payment")
    processing_amount = label("", 80, "H3")
    processing_status = label("", 80)
    processing_body.add_widget(ProcessingRing(processing_amount))
    processing_body.add_widget(label("Processing payment…", 64, "H5"))
    processing_body.add_widget(processing_status)
    processing_body.add_widget(label("Do not submit another payment until this reference is resolved.", 60, "Caption"))

    _, _, failed_body = make("payment_failed", "Payment not confirmed")
    failed_summary = label("", 108, "H5")
    failed_status = label("", 84)
    failed_body.add_widget(success_badge(failed=True))
    failed_body.add_widget(label("Payment not confirmed", 52, "H5"))
    failed_body.add_widget(GlassCard(failed_summary))
    failed_body.add_widget(failed_status)
    failed_body.add_widget(label("The outcome may be uncertain. Check or retry only the same reference.", 68))
    failed_body.add_widget(button("Retry same payment", lambda: execute()))
    failed_body.add_widget(button("Check payment status", lambda: recover(False, failed_status), True))
    failed_body.add_widget(button("Cancel pending reference", lambda: recover(True, failed_status), True))
    failed_body.add_widget(button("Review reference", lambda: go("payment_confirm"), True))

    def processing_error(_, value):
        if manager.current == "payment_processing" and value and value != "Loading..." and not manager.dashboard_busy:
            failed_summary.text = summary.text
            failed_status.text = value
            go("payment_failed")
    processing_status.bind(text=processing_error)

    def store():
        return PendingStore(MDApp.get_running_app().user_data_dir)

    def storage_error():
        return "Cannot access private recovery storage. No new transfer was submitted."

    def load_pending(client):
        owner = client.profile()["id"]
        return owner, store().get(client.base, owner)

    def open_pending(owner, record, token):
        draft.clear()
        draft.update(identifier=record["recipient"], amount=record["amount_minor"],
                     key=record["request_key"], owner=owner, token=token, attempted=True)
        summary.text = inr(draft["amount"]) + "\nTo " + draft["identifier"]
        confirm_status.text = "Recovered reference. Check status, retry the same payment, or cancel safely."
        go("payment_confirm")

    def restore():
        if manager.dashboard_busy:
            return
        draft.clear()
        client = copy(manager.auth_client)
        def operation():
            try:
                return load_pending(client)
            except (OSError, SQLiteError, ValueError):
                raise ValueError(storage_error()) from None
        def ready(value):
            owner, record = value
            if record:
                open_pending(owner, record, client.access)
        run(operation, ready, send_status)

    def prepare():
        if manager.dashboard_busy:
            return
        try:
            (kind, ident), minor = parse_recipient(recipient.text), parse_amount(amount.text)
        except ValueError as exc:
            amount_status.text = str(exc)
            return
        client = copy(manager.auth_client)
        def operation():
            try:
                owner, record = load_pending(client)
            except (OSError, SQLiteError, ValueError):
                raise ValueError(storage_error()) from None
            if record:
                return owner, record, None
            return owner, None, (client.resolve_phone(ident) if kind == "phone" else client.resolve_payment(ident))
        def ready(value):
            owner, record, data = value
            if record:
                open_pending(owner, record, client.access)
                return
            draft.clear()
            draft.update(identifier=data["payment_id"], amount=minor, owner=owner,
                         key=str(uuid4()), token=client.access, attempted=False, recipient_name=data.get("display_name"))
            target = (data["display_name"] + " (" + data["phone"] + ")") if "phone" in data else data["payment_id"]
            summary.text = inr(minor) + "\nTo " + target
            confirm_status.text = "Confirm simulated transfer."
            go("payment_confirm")
        run(operation, ready, amount_status)

    def valid():
        return bool(draft and draft.get("token") == manager.auth_client.access and not manager.dashboard_busy)

    def clear_known(client, saved):
        try:
            store().clear(client.base, saved["owner"], saved["key"])
            return True
        except (OSError, SQLiteError, ValueError):
            return False

    def completed(data, cleared):
        name = draft.get("recipient_name")
        success_copy.text = "Amount paid\n" + inr(data["amount_minor"]) + "\nTo: " + (name or draft["identifier"]) + "\nARTH ID: " + draft["identifier"] + "\nReference: " + data["id"] + "\nSimulated transfer"
        if not cleared:
            success_copy.text += "\nLocal reference retained; check status again before another payment."
        draft.clear()
        recipient.text = amount.text = ""
        go("payment_success")

    def execute():
        if not valid():
            return
        client = copy(manager.auth_client)
        saved = dict(draft)
        def operation():
            try:
                # Commit the original key locally before any network mutation.
                store().reserve(client.base, saved["owner"], saved["key"], saved["identifier"], saved["amount"])
            except (OSError, SQLiteError, ValueError):
                raise ValueError(storage_error()) from None
            data = client.send_payment(saved["identifier"], saved["amount"], saved["key"])
            return data, clear_known(client, saved)
        draft["attempted"] = True
        processing_amount.text = inr(saved["amount"])
        processing_status.text = ""
        go("payment_processing")
        run(operation, lambda result: completed(*result), processing_status)

    def recover(cancel=False, status=None):
        status = confirm_status if status is None else status
        if not valid() or not draft.get("attempted"):
            status.text = "No attempted payment to recover."
            return
        client = copy(manager.auth_client)
        saved = dict(draft)
        def operation():
            result = (client.cancel_payment if cancel else client.recover_payment)(saved["key"])
            if result["status"] == "completed":
                receipt = result["receipt"]
                if receipt["amount_minor"] != saved["amount"] or receipt["recipient_payment_id"] != saved["identifier"]:
                    raise ValueError("Reference mismatch. Local record retained.")
            cleared = clear_known(client, saved) if result["status"] in ("completed", "cancelled") else False
            return result, cleared
        def checked(value):
            result, cleared = value
            if result["status"] == "completed":
                completed(result["receipt"], cleared)
            elif result["status"] == "cancelled":
                if cleared:
                    draft.clear()
                    recipient.text = amount.text = ""
                    go("send")
                    send_status.text = "Payment reference cancelled. No funds moved."
                else:
                    status.text = "Cancelled on server; local cleanup failed. Check status again."
            else:
                status.text = "Outcome unknown. Retry the same reference or cancel it on the server."
        run(operation, checked, status)

    def back():
        if manager.dashboard_busy:
            return
        draft.clear()
        go("send")

    send.bind(on_pre_enter=lambda *_: restore())
    send.bind(on_leave=lambda *_: contact_list.clear_widgets())
    body.add_widget(button("Recover pending payment", restore, True))
    body.add_widget(button("Back", lambda: go("home"), True))
    nav(outer)
    nav(amount_outer)
    pin, _, pin_body = make("payment_pin", "Enter demo PIN")
    pin_body.add_widget(label("Use demo PIN 1234. Never enter a real UPI PIN.", 44))
    def finish_payment_pin():
        if valid():
            execute()
    pin_pad = DemoPinPad(finish_payment_pin, "Confirm PIN & pay")
    pin_body.add_widget(pin_pad)
    pin_body.add_widget(button("Back to confirmation", lambda: go("payment_confirm"), True))
    pin.bind(on_leave=pin_pad.reset)
    def confirm_or_retry():
        if valid():
            if draft.get("attempted"):
                execute()
            else:
                go("payment_pin")
    confirm_body.add_widget(button("Confirm / retry same payment", confirm_or_retry))
    confirm_body.add_widget(button("Check payment status", recover, True))
    confirm_body.add_widget(button("Back", back, True))
    confirm_body.add_widget(label("Cancellation prevents a future send with this key; an already committed payment cannot be reversed.", 80))
    confirm_body.add_widget(button("Cancel pending reference", lambda: recover(True), True))

    receive, outer, body = make("receive", "Receive demo money")
    qr = QRDisplay()
    identifier = label("", 90)
    receive_status = label("", 60)
    body.add_widget(GlassCard(label("Your ARTH demo QR", 38, "H6"), qr, identifier))
    body.add_widget(receive_status)
    def show(data):
        qr.show(data["qr_matrix"])
        identifier.text = data["payment_id"]
    def load():
        qr.show([])
        identifier.text = ""
        run(manager.auth_client.receive_payment, show, receive_status)
    receive.bind(on_pre_enter=lambda *_: load())
    def copy_identifier():
        if identifier.text.startswith("arth-demo:"):
            Clipboard.copy(identifier.text)
            receive_status.text = "Demo identifier copied."
    body.add_widget(button("Copy payment identifier", copy_identifier, True))
    body.add_widget(button("Refresh QR", load, True))
    receive.bind(on_leave=lambda *_: (qr.show([]), setattr(identifier, "text", "")))
    body.add_widget(button("Back", lambda: go("home"), True))
    nav(outer)

    scan, outer, body = make("scan", "Scan QR code")
    brand_surface(outer, 0)
    body.add_widget(label("Point your camera at an ARTH demo QR", 48, "Subtitle1", "#FFFFFF"))
    payload = field("Decoded QR text")
    scan_status = label("", 60, "Body1", "#FFFFFF")
    body.add_widget(GlassCard(payload))
    body.add_widget(scan_status)
    def use_payload():
        try:
            recipient.text = parse_identifier(payload.text)
            payload.text = ""
            go("send")
        except ValueError as exc:
            scan_status.text = str(exc)
    def scanned(value):
        payload.text = value
        scan_status.text = "ARTH identifier detected. Choose Use QR identifier to continue."
    scanner = DemoScanner(scanned, lambda message: setattr(scan_status, "text", message))
    manager.stop_demo_camera = scanner.stop
    scan_title = label("Scan ARTH QR", 44, "H6", "#FFFFFF")
    brand_surface(scan_title, 16)
    scanner_frame = GlassCard(scan_title, scanner)
    body.add_widget(scanner_frame, index=len(body.children)-1)
    def start_optional_camera():
        if not getattr(manager, "demo_camera_enabled", True):
            scan_status.text = "Camera disabled during onboarding. Enable optional camera to continue, or paste an ARTH ID."
            return
        scanner.start()
    def enable_optional_camera():
        manager.demo_camera_enabled = True
        scan_status.text = "Optional camera enabled. Tap Start camera to request access."
    body.add_widget(button("Start camera", start_optional_camera))
    body.add_widget(button("Enable optional camera", enable_optional_camera, True))
    body.add_widget(button("Stop camera", scanner.stop, True))

    def choose_qr_image():
        from pathlib import Path

        chooser = FileChooserListView(
            path=str(Path.home()),
            filters=[lambda _, name: Path(name).suffix.lower() in {".png", ".jpg", ".jpeg"}],
        )
        actions = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        content = BoxLayout(orientation="vertical", spacing=dp(8))
        content.add_widget(chooser)
        content.add_widget(actions)
        popup = Popup(title="Choose a QR image", content=content, size_hint=(.94, .85))

        def read_selection():
            if not chooser.selection:
                return
            path = chooser.selection[0]
            scanner.stop()
            payload.text = ""
            popup.dismiss()
            run(lambda: decode_gallery_file(path), scanned, scan_status)

        open_image = button("Read QR", read_selection)
        open_image.disabled = True
        chooser.bind(selection=lambda _, selected: setattr(open_image, "disabled", not selected))
        actions.add_widget(button("Cancel", popup.dismiss, True))
        actions.add_widget(open_image)
        popup.open()

    # Keep image selection above the camera preview, not below the fold.
    gallery_button = button("Choose QR image from gallery", choose_qr_image)
    body.add_widget(gallery_button, index=len(body.children)-2)
    scan.bind(on_pre_leave=lambda *_: scanner.stop())
    body.add_widget(button("Use QR identifier", use_payload))
    body.add_widget(button("Back", lambda: go("home"), True))
    nav(outer)
