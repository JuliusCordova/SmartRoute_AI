#!/usr/bin/env python3
"""Read-only audit before staging synthetic-data backfill.

Never writes. Uses the named Firestore database `smartroute` exclusively.
"""
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo
from google.cloud import firestore

PROJECT = "proyectopersonal-480420"
DB = "smartroute"
LIMA = ZoneInfo("America/Lima")
DRIVERS = {
    "Oliver": "c3aztz7I57NFa2Qd9sTa37JBp393",
    "Jorge": "9g7fa0VdVKNKkMWcHUGZjZMgeb13",
}

def month(value):
    if isinstance(value, datetime):
        return value.astimezone(LIMA).strftime("%Y-%m")
    return "sin_fecha"

def main():
    db = firestore.Client(project=PROJECT, database=DB)
    print(f"READ ONLY | project={PROJECT} | firestore={DB}")
    summaries = {}
    for collection in ("orders", "routes", "distribution_centers"):
        counts, months = Counter(), Counter()
        records = list(db.collection(collection).stream())
        for snap in records:
            d = snap.to_dict() or {}
            if collection == "routes" and d.get("route_type") != "OPTIMIZED":
                counts["LEGACY/OTHER"] += 1
            else:
                counts[str(d.get("status", "?"))] += 1
            months[month(d.get("created_at"))] += 1
        print(f"\n{collection}: total={len(records)} status={dict(counts)} created_month={dict(sorted(months.items()))}")
        summaries[collection] = records
    print("\nDriver read-only status:")
    for name, uid in DRIVERS.items():
        u = db.collection("users").document(uid).get()
        d = db.collection("drivers").document(uid).get()
        a = db.collection("driver_assignments").document(uid).get()
        user = u.to_dict() if u.exists else {}
        driver = d.to_dict() if d.exists else {}
        assignment = a.to_dict() if a.exists else {}
        print(f"  {name}: role={user.get('role')} active={user.get('active')} "
              f"available={driver.get('available')} occupancy={assignment.get('status', 'none')}")
    print("\nActive distribution centers (no names or addresses):")
    for snap in summaries["distribution_centers"]:
        d = snap.to_dict() or {}
        geo = d.get("geo") or {}
        print(f"  id={snap.id} active={d.get('active')} geo_valid={isinstance(geo,dict) and 'latitude' in geo and 'longitude' in geo}")
    print("\nHistorical route assignment by driver/status (all routes):")
    per_driver=Counter()
    for snap in summaries["routes"]:
        d=snap.to_dict() or {}
        if d.get("driver_id") in DRIVERS.values():
            name=next(k for k,v in DRIVERS.items() if v==d["driver_id"])
            per_driver[(name, str(d.get("status")), month(d.get("created_at")))] += 1
    for (name,status,m),n in sorted(per_driver.items()):
        print(f"  {name} {status} {m}: {n}")
    print("\nAudit completed: no writes performed.")

if __name__ == "__main__":
    main()
