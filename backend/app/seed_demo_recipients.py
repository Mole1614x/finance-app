"""Idempotent local-only fixture setup; never reset existing balances."""
import secrets
from uuid import UUID, uuid4, uuid5
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.auth import DEMO_RECIPIENTS, DemoPhone, User, engine, hasher
from backend.app.ledger import Account, STARTING_MINOR, lock_owner, owned_accounts, post_pair

NAMESPACE = UUID("9f041b85-79a3-40ea-a49e-48bc725a3615")

def seed(db):
    for phone, (email, name) in DEMO_RECIPIENTS.items():
        owner = str(uuid5(NAMESPACE, email))
        user = db.get(User, owner)
        alias = db.scalar(select(DemoPhone).where(DemoPhone.phone == phone))
        if alias and alias.user_id != owner:
            raise RuntimeError("Reserved demo number conflicts with existing data; no overwrite.")
        if not user:
            if db.scalar(select(User).where(User.email == email)):
                raise RuntimeError("Reserved demo email conflicts with existing data; no overwrite.")
            # A random, undisclosed password makes fixtures pay-only via the app.
            user = User(id=owner, email=email, display_name=name,
                        password_hash=hasher.hash(secrets.token_urlsafe(48)))
            db.add(user)
            db.flush()
        elif user.email != email:
            raise RuntimeError("Reserved demo user conflicts with existing data.")
        if not alias:
            db.add(DemoPhone(user_id=owner, phone=phone))
            db.flush()
        lock_owner(db, owner)
        if not owned_accounts(db, owner, include_funding=True):
            accounts = {kind: Account(id=str(uuid4()), owner_id=owner, kind=kind, balance_minor=0)
                        for kind in ("checking", "savings", "funding")}
            db.add_all(accounts.values())
            db.flush()
            post_pair(db, owner, accounts["funding"], accounts["checking"],
                      STARTING_MINOR, "opening", "opening")
    db.commit()

if __name__ == "__main__":
    with Session(engine()) as db:
        seed(db)
    print("Demo recipients ready: 9000000001 and 9000000002")
