#!/usr/bin/env python3
"""Provision existing Google/Firebase users as SmartRoute DRIVER in named Firestore.

Dry run by default; --apply only after preflight. No Firebase Auth user creation.
No IAM role changes. Never writes to the (default) Firestore database.
"""
import argparse
import sys
from datetime import datetime, timezone

PROJECT = "proyectopersonal-480420"
DATABASE = "smartroute"

def main():
    parser = argparse.ArgumentParser(description="SmartRoute staging DRIVER onboarding (existing Firebase users only).")
    parser.add_argument("--driver", metavar=("EMAIL", "NAME"), action="append", nargs=2,
                        required=True, help="Existing Firebase Google account and display name; repeatable")
    parser.add_argument("--apply", action="store_true", help="Apply after full preflight; default read-only")
    args = parser.parse_args()

    from firebase_admin import auth, initialize_app
    from google.cloud import firestore

    app = initialize_app(options={"projectId": PROJECT}, name="smartroute-driver-provisioning")
    db = firestore.Client(project=PROJECT, database=DATABASE)
    print(f"Target: project={PROJECT} database={DATABASE} mode={'APPLY' if args.apply else 'DRY RUN'}")

    identities = []
    seen = set()
    errors = []
    for email, name in args.driver:
        email = email.strip().lower()
        name = name.strip()
        if not email or not name or "@" not in email or email in seen or len(name) > 120:
            errors.append(f"Invalid or duplicate driver argument: {email!r}")
            continue
        seen.add(email)
        try:
            identity = auth.get_user_by_email(email, app=app)
        except auth.UserNotFoundError:
            errors.append(f"Not in Firebase Authentication: {email}. Sign in with Google to SmartRoute first, then rerun.")
            continue
        if identity.disabled:
            errors.append(f"Firebase account disabled: {email}")
            continue
        if not identity.email or identity.email.lower() != email:
            errors.append(f"Email lookup mismatch: {email}")
            continue
        uid = identity.uid
        if not uid or "/" in uid:
            errors.append(f"Invalid UID returned for {email}")
            continue

        user_ref = db.collection("users").document(uid)
        driver_ref = db.collection("drivers").document(uid)
        reservation_ref = db.collection("driver_assignments").document(uid)
        u, d, reserved = user_ref.get(), driver_ref.get(), reservation_ref.get()
        user = u.to_dict() if u.exists else None
        driver = d.to_dict() if d.exists else None
        if user and (user.get("role") != "DRIVER" or user.get("active") is not True):
            errors.append(f"Existing users/{{uid}} has conflicting role/inactive state for {email}; no changes.")
            continue
        if driver and (driver.get("uid") != uid or driver.get("active") is not True):
            errors.append(f"Existing drivers/{{uid}} has conflicting identity/inactive state for {email}; no changes.")
            continue
        if driver and driver.get("available") is not True:
            errors.append(f"Driver currently unavailable for {email}; no forced reset.")
            continue
        if reserved.exists:
            errors.append(f"Driver has an assignment for {email}; no automatic reset.")
            continue
        identities.append((email, name, uid, user_ref, driver_ref, bool(user), bool(driver)))
        print(f"READY {email} UID={uid} users={'EXISTS' if user else 'CREATE'} drivers={'EXISTS' if driver else 'CREATE'}")

    if errors:
        for error in errors:
            print(f"BLOCKED: {error}", file=sys.stderr)
        print("No changes applied. Resolve issues and rerun.", file=sys.stderr)
        return 2
    if not args.apply:
        print("DRY RUN PASS. No writes performed. Re-run with --apply to create missing profiles.")
        return 0

    @firestore.transactional
    def apply_profiles(tx):
        # Atomic preflight: read all references before any transaction write.
        states = []
        for email, name, uid, uref, dref, _, _ in identities:
            u = uref.get(transaction=tx)
            d = dref.get(transaction=tx)
            reservation = db.collection("driver_assignments").document(uid).get(transaction=tx)
            user = u.to_dict() if u.exists else None
            driver = d.to_dict() if d.exists else None
            if (user and (user.get("role") != "DRIVER" or user.get("active") is not True)
                or driver and (driver.get("uid") != uid or driver.get("active") is not True
                               or driver.get("available") is not True)
                or reservation.exists):
                raise RuntimeError(f"Concurrent identity, role, availability or reservation change for {email}; aborted")
            states.append((name, uid, uref, dref, user, driver))
        now = datetime.now(timezone.utc)
        for name, uid, uref, dref, user, driver in states:
            if user is None:
                tx.create(uref, {"role": "DRIVER", "active": True, "created_at": now})
            if driver is None:
                tx.create(dref, {"uid": uid, "display_name": name,
                                 "active": True, "available": True,
                                 "created_at": now, "updated_at": now})
        return states

    states = apply_profiles(db.transaction())
    for name, uid, uref, dref, _, _ in states:
        u = uref.get().to_dict() or {}
        d = dref.get().to_dict() or {}
        if not (u.get("role") == "DRIVER" and u.get("active") is True
                and d.get("uid") == uid and d.get("active") is True
                and d.get("available") is True):
            raise RuntimeError(f"Post-write verification failed for UID={uid}")
        print(f"PASS UID={uid}: users role=DRIVER active=true; drivers available=true")
    print("Onboarding completed in named Firestore 'smartroute'. Assign routes separately from operator web.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
