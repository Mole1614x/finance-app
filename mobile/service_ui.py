"""Reference-stage bills: separate category, provider, details and outcome screens."""
from copy import copy
from uuid import uuid4
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.core.clipboard import Clipboard
try:
    from . import theme
    from .onboarding_ui import label, button, field
    from .dashboard_data import inr
    from .ui_components import GlassCard, PaymentTile, ActionRow, success_badge, ProcessingRing
except ImportError:
    import theme
    from onboarding_ui import label, button, field
    from dashboard_data import inr
    from ui_components import GlassCard, PaymentTile, ActionRow, success_badge, ProcessingRing

def install_service_screens(manager, make, nav, go, run):
    screen, outer, body = make("services", "Pay bills")
    body.add_widget(label("Simulated providers only", 28, "Caption"))
    categories = GridLayout(cols=4, spacing=dp(8), size_hint_y=None)
    categories.bind(minimum_height=categories.setter("height"))
    body.add_widget(categories)
    status = label("", 48)
    body.add_widget(status)
    products = []
    draft = {}
    selection = {"category": None, "product": None}

    _, provider_outer, provider_body = make("service_providers", "Select biller")
    search = field("Search demo provider")
    provider_body.add_widget(GlassCard(search))
    providers = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    providers.bind(minimum_height=providers.setter("height"))
    provider_body.add_widget(providers)
    provider_body.add_widget(button("Back to categories", lambda: go("services"), True))
    nav(provider_outer)

    _, detail_outer, detail_body = make("service_product", "Bill details")
    detail = label("", 100, "H6")
    detail_body.add_widget(GlassCard(detail))
    detail_body.add_widget(button("Continue", lambda: go("service_details")))
    detail_body.add_widget(button("Choose another provider", lambda: go("service_providers"), True))
    nav(detail_outer)

    _, entry_outer, entry_body = make("service_details", "Enter details")
    entry_body.add_widget(label("Demo catalog bill: no real consumer number is required.", 64))
    entry_body.add_widget(GlassCard(label("Consumer reference", 32, "Caption"), label("DEMO ONLY", 48, "H6")))
    entry_body.add_widget(button("Fetch demo bill", lambda: show_bill()))
    entry_body.add_widget(button("Back", lambda: go("service_product"), True))
    nav(entry_outer)

    _, bill_outer, bill_body = make("service_bill", "Bill details")
    bill_summary = label("", 108, "H5")
    bill_body.add_widget(GlassCard(bill_summary))
    bill_body.add_widget(button("Review payment", lambda: prepare(selection["product"])))
    bill_body.add_widget(button("Back", lambda: go("service_details"), True))
    nav(bill_outer)

    _, confirm_outer, confirm_body = make("service_confirm", "Confirm payment")
    summary = label("", 144, "H4")
    message = label("", 68)
    confirm_body.add_widget(GlassCard(summary))
    confirm_body.add_widget(message)

    _, _, process_body = make("service_processing", "Confirm payment")
    process_amount = label("", 94, "H3")
    process_body.add_widget(ProcessingRing(process_amount))
    process_body.add_widget(label("Processing payment…", 72, "H5", theme.PRIMARY))
    process_status = label("", 80)
    process_body.add_widget(process_status)
    process_body.add_widget(label("Do not submit another purchase while this reference is unresolved.", 76))

    _, _, success_body = make("service_success", "Payment successful")
    receipt = label("", 150, "H6")
    success_body.add_widget(success_badge())
    success_body.add_widget(GlassCard(receipt))
    success_body.add_widget(button("Copy demo receipt", lambda: Clipboard.copy(receipt.text), True))
    success_body.add_widget(button("Done", lambda: go("home")))

    _, _, failed_body = make("service_failed", "Payment not confirmed")
    failed_body.add_widget(success_badge(failed=True))
    failed_body.add_widget(label("Payment not confirmed", 64, "H5", theme.ERROR))
    failed_summary = label("", 96, "H5")
    failed_reason = label("", 100)
    failed_body.add_widget(GlassCard(failed_summary, failed_reason))
    failed_body.add_widget(label("The outcome may be uncertain. Retry only with the same reference. Do not create a duplicate payment.", 100))
    failed_body.add_widget(button("Retry same payment", lambda: execute()))

    def product_text(p):
        due = ("\nPaid" if p["paid"] else "\nDue " + p["due_date"]) if p["kind"] == "bill" else ""
        return p["provider"] + "\n" + inr(p["amount_minor"]) + due

    def choose_product(p):
        selection["product"] = p
        detail.text = product_text(p)
        go("service_product")

    def show_bill():
        p = selection["product"]
        if p:
            bill_summary.text = product_text(p) + "\nConsumer: DEMO ONLY"
            go("service_bill")

    def render_providers(*_):
        providers.clear_widgets()
        query = search.text.strip().casefold()
        for p in products:
            if p["category"] != selection["category"] or query not in p["provider"].casefold():
                continue
            providers.add_widget(GlassCard(ActionRow(p["provider"], "receipt", lambda p=p: choose_product(p), inr(p["amount_minor"]) + (" · Paid" if p["paid"] else ""))))
        if not providers.children:
            providers.add_widget(label("No matching demo providers.", 48))
    search.bind(text=render_providers)

    def choose_category(category):
        if draft.get("attempted") and draft.get("token") == manager.auth_client.access:
            go("service_failed")
            return
        selection["category"] = category
        search.text = ""
        render_providers()
        go("service_providers")

    def prepare(p):
        if not p:
            return
        if draft.get("attempted") and draft.get("token") == manager.auth_client.access:
            go("service_failed")
            return
        if p["paid"]:
            bill_summary.text = product_text(p) + "\nAlready paid. No new purchase."
            return
        draft.clear()
        draft.update(product=p, key=str(uuid4()), token=manager.auth_client.access, attempted=False)
        summary.text = product_text(p) + "\nDemo cashback: " + inr(p["cashback_minor"])
        message.text = "Simulated purchase only"
        go("service_confirm")

    def on_error(_, value):
        if manager.current == "service_processing" and value and value != "Loading..." and not manager.dashboard_busy:
            failed_reason.text = value
            failed_summary.text = process_amount.text
            go("service_failed")
    process_status.bind(text=on_error)

    def execute():
        if manager.dashboard_busy or not draft or draft.get("token") != manager.auth_client.access:
            return
        client = copy(manager.auth_client)
        product, key = draft["product"], draft["key"]
        draft["attempted"] = True
        process_amount.text = inr(product["amount_minor"])
        process_status.text = ""
        go("service_processing")
        def complete(data):
            draft.clear()
            receipt.text = "Amount paid\n" + inr(data["amount_minor"]) + "\nTo: " + product["provider"] + "\nCashback: " + inr(data["cashback_minor"]) + "\nReference: " + data["id"]
            go("service_success")
        run(lambda: client.purchase_service(product["sku"], product["bill_cycle"], key), complete, process_status)

    def back():
        if draft.get("attempted"):
            go("service_failed")
            return
        draft.clear()
        go("service_bill")

    confirm_body.add_widget(button("Pay now", execute))
    confirm_body.add_widget(button("Back", back, True))

    def show(data):
        products[:] = data["items"]
        categories.clear_widgets()
        icons = {"electricity":"flash", "water":"water", "gas":"fire", "broadband":"wifi", "dth":"television", "mobile":"cellphone"}
        for category in sorted({p["category"] for p in products}):
            categories.add_widget(PaymentTile(category.title(), icons.get(category.casefold(), "receipt"), lambda c=category: choose_category(c), branded=True))
        if not products:
            status.text = "No demo products available."
    def load():
        selection.update(category=None, product=None)
        products.clear()
        categories.clear_widgets()
        run(manager.auth_client.service_catalog, show, status)
    screen.bind(on_pre_enter=lambda *_: load())
    body.add_widget(button("Refresh catalog", load, True))
    body.add_widget(button("Service orders", lambda: go("service_orders"), True))
    body.add_widget(button("Offers & rewards", lambda: go("promotions"), True))
    nav(outer)

    orders, outer, body = make("service_orders", "Service order history")
    orders_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    orders_box.bind(minimum_height=orders_box.setter("height"))
    body.add_widget(orders_box)
    order_status = label("", 60)
    body.add_widget(order_status)
    def show_orders(data):
        orders_box.clear_widgets()
        for item in data["items"]:
            orders_box.add_widget(GlassCard(label(item["provider"] + "\n" + inr(item["amount_minor"]) + " | Completed\nCashback " + inr(item["cashback_minor"]), 90, align="left")))
        if not data["items"]:
            order_status.text = "No demo purchases yet."
    def load_orders():
        orders_box.clear_widgets()
        run(manager.auth_client.service_orders, show_orders, order_status)
    orders.bind(on_pre_enter=lambda *_: load_orders())
    orders.bind(on_leave=lambda *_: orders_box.clear_widgets())
    body.add_widget(button("Refresh", load_orders, True))
    body.add_widget(button("Back", lambda: go("services"), True))
    nav(outer)

    offers, offer_outer, offer_body = make("promotions", "Offers & rewards")
    rewards, reward_outer, reward_body = make("rewards", "Offers & rewards")
    def tabs(body, active):
        row = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        row.add_widget(button("Offers", lambda: go("promotions"), active != "offers"))
        row.add_widget(button("Rewards", lambda: go("rewards"), active != "rewards"))
        body.add_widget(GlassCard(row))
    tabs(offer_body, "offers")
    tabs(reward_body, "rewards")
    offer = label("", 92, "H6", align="left")
    offer_status = label("", 52)
    offer_body.add_widget(GlassCard(label("Demo cashback offer", 34, "Caption", theme.PRIMARY, align="left"), offer))
    offer_body.add_widget(offer_status)
    _, offer_detail_outer, offer_detail_body = make("offer_detail", "Offer details")
    offer_detail = label("", 100, "H5")
    offer_detail_body.add_widget(GlassCard(label("Demo cashback", 44, "H6", theme.PRIMARY), offer_detail,
        label("Cashback is credited only after an eligible completed demo service purchase. No scratch card or real-money redemption.", 88)))
    offer_detail_body.add_widget(button("Explore eligible demo bills", lambda: go("services")))
    offer_detail_body.add_widget(button("Back to offers", lambda: go("promotions"), True))
    offer_body.add_widget(button("View details", lambda: (setattr(offer_detail, "text", offer.text), go("offer_detail")), True))
    nav(offer_detail_outer)
    def load_offer():
        offer.text = ""
        run(manager.auth_client.rewards, lambda data: setattr(offer, "text", data["offer"]), offer_status)
    offers.bind(on_pre_enter=lambda *_: load_offer())
    offer_body.add_widget(button("Refresh", load_offer, True))
    nav(offer_outer)
    earned = label("", 100, "H4")
    reward_status = label("", 60)
    reward_body.add_widget(GlassCard(label("Lifetime demo cashback", 36, "Caption"), earned,
                                    label("Credited to checking. No scratch cards or redeemable balance.", 58)))
    reward_body.add_widget(reward_status)
    reward_tiles = GridLayout(cols=2, spacing=dp(10), size_hint_y=None)
    reward_tiles.bind(minimum_height=reward_tiles.setter("height"))
    reward_body.add_widget(label("Earned rewards", 34, "H6", align="left"))
    reward_body.add_widget(reward_tiles)
    _, reward_detail_outer, reward_detail_body = make("reward_detail", "Reward details")
    reward_detail = label("", 112, "H5")
    reward_detail_body.add_widget(GlassCard(reward_detail))
    reward_detail_body.add_widget(button("Back to rewards", lambda: go("rewards"), True))
    nav(reward_detail_outer)
    def open_reward(item):
        reward_detail.text = "Cashback credited\n" + inr(item["cashback_minor"]) + "\n" + item["provider"]
        go("reward_detail")
    def show_reward_orders(data):
        reward_tiles.clear_widgets()
        for item in data["items"]:
            if item["cashback_minor"] > 0:
                reward_tiles.add_widget(GlassCard(PaymentTile(inr(item["cashback_minor"]), "gift-outline", lambda item=item: open_reward(item), branded=True)))
        if not reward_tiles.children:
            reward_tiles.add_widget(GlassCard(label("No earned rewards yet.", 72, "Caption")))
    def load_rewards():
        earned.text = ""
        reward_tiles.clear_widgets()
        def loaded(data):
            earned.text = inr(data["earned_minor"])
            run(manager.auth_client.service_orders, show_reward_orders, reward_status)
        run(manager.auth_client.rewards, loaded, reward_status)
    rewards.bind(on_pre_enter=lambda *_: load_rewards())
    reward_body.add_widget(button("Refresh", load_rewards, True))
    nav(reward_outer)
