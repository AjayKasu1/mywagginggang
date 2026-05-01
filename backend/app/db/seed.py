"""Seed the database with the real walker + dog roster, plus a realistic
spread of historical walks and today's 12 scheduled walks.

Idempotent: running it again will not duplicate data.
"""
from __future__ import annotations

import random
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.roster import ROSTER, WALKERS
from app.db.session import SessionLocal
from app.models import (
    Customer,
    Dog,
    Payment,
    RecurringWalk,
    User,
    Walk,
    Walker,
)
from app.models.user import UserRole
from app.models.walk import PaymentStatus, WalkServiceType, WalkStatus

NY = timezone(timedelta(hours=-4))  # close enough for seed data


def _zone_for(address: str) -> str:
    a = address.lower()
    if "river terrace" in a or "south end" in a or "north end" in a or "albany" in a:
        return "BPC"
    if "chambers" in a or "warren" in a or "greenwich" in a or "white" in a:
        return "Tribeca"
    if "washington" in a or "dey" in a:
        return "FiDi"
    return "Tribeca"


def _price_for(duration_min: int) -> Decimal:
    return {30: Decimal("25.00"), 45: Decimal("32.00"), 60: Decimal("40.00"), 90: Decimal("55.00")}.get(
        duration_min, Decimal("25.00")
    )


def seed(db: Session, *, reset: bool = False, only_if_empty: bool = True) -> None:
    """Seed the database.

    By default (only_if_empty=True) this is a no-op when any users already exist —
    safe to call on every container start in production. Pass --reset to wipe
    and re-seed (dev only).
    """
    if only_if_empty and not reset and db.query(User).count() > 0:
        print("[seed] database already seeded, skipping")
        return
    if reset:
        from sqlalchemy import text
        is_sqlite = db.bind.dialect.name == "sqlite"
        for tbl in ("payments", "walks", "recurring_walks", "dogs", "customers", "walkers", "users", "notifications", "audit_logs"):
            if is_sqlite:
                db.execute(text(f"DELETE FROM {tbl}"))
            else:
                db.execute(text(f"TRUNCATE {tbl} RESTART IDENTITY CASCADE"))
        db.commit()

    # --- admin user
    admin = db.query(User).filter_by(email=settings.seed_admin_email).first()
    if not admin:
        admin = User(
            email=settings.seed_admin_email,
            password_hash=hash_password(settings.seed_admin_password),
            full_name="Owner",
            role=UserRole.admin,
            phone="+15555550100",
        )
        db.add(admin)
        db.flush()

    # --- walkers
    walker_objs: dict[str, Walker] = {}
    for name, email, color, zones in WALKERS:
        u = db.query(User).filter_by(email=email).first()
        if not u:
            u = User(
                email=email,
                password_hash=hash_password("walker"),
                full_name=name,
                role=UserRole.walker,
                phone="+15555550" + f"{abs(hash(email)) % 1000:03d}",
            )
            db.add(u)
            db.flush()
            w = Walker(
                user_id=u.id,
                display_name=name,
                color=color,
                zones=zones,
                weekly_schedule={d: {"start": "08:00", "end": "18:00"} for d in ["mon", "tue", "wed", "thu", "fri", "sat"]},
                daily_capacity=10,
                hourly_rate=Decimal("35.00"),
            )
            db.add(w)
            db.flush()
        else:
            w = db.query(Walker).filter_by(user_id=u.id).first()
        walker_objs[name] = w

    # --- customers + dogs (one customer per dog or per shared address)
    # group by address+apt so littermates (Bear/Gofer, Eddie/Zane, Mochi/Pebbles, Beau/Ollie) share a customer
    by_household: dict[tuple[str, str], Customer] = {}
    dogs: list[Dog] = []
    for dog_name, address, apt, duration, notes, flags in ROSTER:
        key = (address, apt)
        cust = by_household.get(key)
        if not cust:
            cust = db.query(Customer).filter_by(address=address, apt=apt).first()
        if not cust:
            cust_name = f"{dog_name}'s family"
            cust = Customer(
                name=cust_name,
                phone="+15555" + f"{abs(hash(key)) % 1000000:06d}",
                email=f"{dog_name.lower().replace(' ', '')}@example.com",
                address=address,
                apt=apt,
                zone=_zone_for(address),
                payment_method_default=random.choice(["card", "card", "cash", "zelle"]),
            )
            db.add(cust)
            db.flush()
            by_household[key] = cust

        d = db.query(Dog).filter_by(customer_id=cust.id, name=dog_name).first()
        if not d:
            d = Dog(
                customer_id=cust.id,
                name=dog_name,
                notes=notes,
                behavior_flags=flags,
            )
            db.add(d)
            db.flush()
        dogs.append(d)

    # default duration map (used for today's walks)
    duration_lookup = {dog_name: dur for dog_name, _, _, dur, _, _ in ROSTER}

    # --- recurring patterns: roughly half of dogs get a Mon/Wed/Fri pattern
    walker_list = list(walker_objs.values())
    rng = random.Random(42)
    for d in dogs:
        if rng.random() < 0.55:
            existing = db.query(RecurringWalk).filter_by(dog_id=d.id).first()
            if existing:
                continue
            assigned_walker = rng.choice(walker_list)
            db.add(
                RecurringWalk(
                    customer_id=d.customer_id,
                    dog_id=d.id,
                    walker_id=assigned_walker.id,
                    weekday_pattern=rng.choice([
                        ["mon", "wed", "fri"],
                        ["tue", "thu"],
                        ["mon", "tue", "wed", "thu", "fri"],
                    ]),
                    time_of_day=rng.choice(["10:00", "11:00", "12:30", "14:00", "15:30"]),
                    duration_min=duration_lookup.get(d.name, 30),
                    price=_price_for(duration_lookup.get(d.name, 30)),
                )
            )

    # --- historical walks: 60 across last 14 days
    now = datetime.now(NY).replace(microsecond=0, second=0)
    for i in range(60):
        d = rng.choice(dogs)
        days_ago = rng.randint(1, 14)
        start = (now - timedelta(days=days_ago)).replace(hour=rng.randint(9, 16), minute=rng.choice([0, 30]))
        dur = duration_lookup.get(d.name, 30)
        walker = rng.choice(walker_list)
        method = rng.choice(["card", "card", "cash"])
        pay_status = PaymentStatus.paid if rng.random() < 0.85 else PaymentStatus.unpaid
        walk = Walk(
            customer_id=d.customer_id,
            dog_id=d.id,
            walker_id=walker.id,
            scheduled_start=start,
            duration_min=dur,
            service_type=WalkServiceType.walk,
            status=WalkStatus.completed,
            price=_price_for(dur),
            payment_method=method,
            payment_status=pay_status,
            started_at=start,
            completed_at=start + timedelta(minutes=dur),
            ai_summary=f"{d.name} had a great {dur}-min walk and behaved well on leash.",
        )
        db.add(walk)
        db.flush()
        db.add(
            Payment(
                walk_id=walk.id,
                method=method,
                amount=walk.price,
                status="paid" if pay_status == PaymentStatus.paid else "unpaid",
                paid_at=walk.completed_at if pay_status == PaymentStatus.paid else None,
            )
        )

    # --- today's 12 scheduled walks: take first 12 dogs from roster, slot them
    today = now.replace(hour=0, minute=0)
    todays_dogs = dogs[:12]
    slot_hours = [9, 10, 11, 11, 12, 13, 13, 14, 15, 15, 16, 17]
    for idx, d in enumerate(todays_dogs):
        start = today + timedelta(hours=slot_hours[idx], minutes=0 if idx % 2 == 0 else 30)
        dur = duration_lookup.get(d.name, 30)
        walker = walker_list[idx % len(walker_list)]
        existing = (
            db.query(Walk)
            .filter(Walk.dog_id == d.id, Walk.scheduled_start == start)
            .first()
        )
        if existing:
            continue
        db.add(
            Walk(
                customer_id=d.customer_id,
                dog_id=d.id,
                walker_id=walker.id,
                scheduled_start=start,
                duration_min=dur,
                service_type=WalkServiceType.walk,
                status=WalkStatus.scheduled,
                price=_price_for(dur),
                payment_method=d.customer.payment_method_default if d.customer else "card",
                payment_status=PaymentStatus.unpaid,
                route_order=idx,
            )
        )

    db.commit()
    print(
        f"[seed] users={db.query(User).count()} walkers={db.query(Walker).count()} "
        f"customers={db.query(Customer).count()} dogs={db.query(Dog).count()} "
        f"walks={db.query(Walk).count()} recurring={db.query(RecurringWalk).count()}"
    )


def main() -> None:
    import sys

    reset = "--reset" in sys.argv
    with SessionLocal() as db:
        seed(db, reset=reset)


if __name__ == "__main__":
    main()
