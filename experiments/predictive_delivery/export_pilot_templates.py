"""Read-only export of the explicitly tagged synthetic historical batch.
Run in authorized Cloud Shell, never with a production write credential in CI.
Only pseudonymous template IDs, rounded coordinates and estimated leg durations leave Firestore.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

TAG = "capstone-historical-oct-dec-2026-v1"


def geo(obj):
    lat, lon = float(obj["latitude"]), float(obj["longitude"])
    if not (-12.30 <= lat <= -11.80 and -77.20 <= lon <= -76.80):
        raise ValueError("Coordinates outside expected synthetic Lima region")
    return {"lat": round(lat,5), "lon": round(lon,5)}


def distance(a,b):
    return math.hypot(a["lat"]-b["lat"], (a["lon"]-b["lon"])*math.cos(math.radians(a["lat"]))) * 111.2


def adapt(route):
    if route.get("synthetic_batch") != TAG or route.get("synthetic_history_import") is not True:
        raise ValueError("Not explicitly tagged synthetic historical route")
    start=geo(route["depot"])
    points={s["id"]:geo(s["geo"]) for s in route["stop_snapshots"]}
    ids=route["ordered_order_ids"]
    if len(ids)<2 or len(set(ids))!=len(ids) or set(ids)!=set(points):
        raise ValueError("Invalid ordered stops")
    points=[points[i] for i in ids]
    # Stored optimized_seconds is aggregate, not per-leg. Allocate as a proxy,
    # not as measured ORS travel time. Historical route includes a return leg
    # if the planner does; the aggregate is not assumed to be delivery-only.
    seconds=float(route["optimized_seconds"])
    if not math.isfinite(seconds) or seconds<=0:
        raise ValueError("Invalid aggregate duration")
    lengths=[max(.05,distance(a,b)) for a,b in zip([start]+points[:-1],points)]
    # Use independent geometric travel estimates, avoiding unsupported assumptions
    # about the aggregate duration's return leg or service-time definition.
    stops=[dict(p,planned_minutes=max(1.,d/22*60),planned_service_minutes=2.) for p,d in zip(points,lengths)]
    return {"route_id":"pilot-synthetic-"+hashlib.sha256(route["id"].encode()).hexdigest()[:16],
            "start":start,"stops":stops}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    from google.cloud import firestore
    from google.cloud.firestore_v1.base_query import FieldFilter
    db=firestore.Client(project="proyectopersonal-480420",database="smartroute")
    query=db.collection("routes").where(filter=FieldFilter("synthetic_batch","==",TAG))
    routes=[]
    for snap in query.stream():
        data=snap.to_dict()
        data["id"]=snap.id
        routes.append(adapt(data))
    routes.sort(key=lambda r:r["route_id"])
    if len(routes)<6 or len({r["route_id"] for r in routes})!=len(routes):
        raise RuntimeError("Insufficient or duplicate synthetic routes")
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x") as f:
        json.dump(routes,f,indent=2)
    print(f"Exported {len(routes)} synthetic templates, {sum(len(r['stops']) for r in routes)} stops; Firestore unchanged.")


if __name__=="__main__":
    main()
