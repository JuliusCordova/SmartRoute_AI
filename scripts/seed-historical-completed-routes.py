#!/usr/bin/env python3
"""SmartRoute staging: selected, clearly labelled synthetic historical scenarios.

PLAN (default): call real ORS matrix via compute_preview; retain only scenarios
where the computed estimated time saving is strictly above --min-gain.
Writes a local JSON plan only; no Firestore mutations.

APPLY: load a completed plan, verify 100 routes x 5 orders, and atomically
create each simulated COMPLETED route with its DELIVERED orders. Driver live
reservation and last-route data are never touched. Re-run is idempotent.

This is a *selected favorable simulation*, NOT an observed saving or realistic
unbiased sample of delivery outcomes.
"""
import argparse
import json
import os
import random
import re
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

PROJECT="proyectopersonal-480420"
DATABASE="smartroute"
TAG="capstone-historical-oct-dec-2026-v1"
LIMA=ZoneInfo("America/Lima")
DRIVERS=(
    ("Oliver","c3aztz7I57NFa2Qd9sTa37JBp393"),
    ("Jorge","9g7fa0VdVKNKkMWcHUGZjZMgeb13"),
)
# Five order deliveries per route; all labels unambiguously fictitious.
DAYS=[date(2026,10,1)+timedelta(days=(i*30)//40) for i in range(40)]
DAYS += [date(2026,11,1)+timedelta(days=(i*30)//40) for i in range(40)]
DAYS += [date(2026,12,1)+timedelta(days=(i*3)//20) for i in range(20)]

def uid(text):
    return str(uuid5(NAMESPACE_URL, f"smartroute:{TAG}:{text}"))

def schedule(index):
    day=DAYS[index]
    # 07:00, 09:00, 11:00, 13:00 local; completed within that day.
    hour=7+2*(index%4)
    creation=datetime.combine(day,time(hour,0),LIMA)
    return (creation, creation+timedelta(minutes=10),
            creation+timedelta(minutes=25), creation+timedelta(minutes=105))

def database():
    from google.cloud import firestore
    return firestore.Client(project=PROJECT,database=DATABASE)

def active_centers(db):
    centers=[]
    for snap in db.collection("distribution_centers").stream():
        d=snap.to_dict() or {}
        geo=d.get("geo") or {}
        if d.get("active") is True and all(isinstance(geo.get(k),(int,float)) for k in ("latitude","longitude")):
            lat,lon=geo["latitude"],geo["longitude"]
            if -12.30<=lat<=-11.80 and -77.20<=lon<=-76.80:
                centers.append({"id":snap.id,"name":d.get("name") or "Sede sintética",
                                "geo":{"latitude":lat,"longitude":lon},
                                "version":d.get("version")})
    if not centers:
        raise RuntimeError("No active Lima distribution centers with valid geo")
    return sorted(centers,key=lambda x:x["id"])

def existing_address_reference(db):
    """Use existing Firestore address patterns; do not copy any address verbatim."""
    samples=[]
    for snap in db.collection("orders").stream():
        order=snap.to_dict() or {}
        if order.get("synthetic_batch")==TAG:
            continue
        label=order.get("address_label")
        geo=order.get("geo") or {}
        if (isinstance(label,str) and 5<=len(label)<=175 and isinstance(geo,dict)
            and all(isinstance(geo.get(k),(float,int)) for k in ("latitude","longitude"))
            and -12.30<=geo["latitude"]<=-11.80 and -77.20<=geo["longitude"]<=-76.80):
            samples.append({"label":label,"geo":geo})
    if not samples:
        raise RuntimeError("No valid existing order addresses found for reference")
    return samples


def synthetic_address(label, route_index, stop_index):
    """Preserve street/district convention, but use a new fictitious street number."""
    clean=" ".join(label.split())
    clean=re.split(r"\\b(?:dpto\\.?|depto\\.?|interior|piso|referencia|contacto)\\b",
                   clean, maxsplit=1, flags=re.IGNORECASE)[0].strip(" ,-")
    number=180+((route_index*71+stop_index*139)%3700)
    if re.search(r"\\b\\d{1,5}\\b",clean):
        clean=re.sub(r"\\b\\d{1,5}\\b",str(number),clean,count=1)
    else:
        clean=clean+", N° "+str(number)
    return (clean+" · Simulada")[:200]


def validate_drivers(db):
    for name,who in DRIVERS:
        u=db.collection("users").document(who).get()
        d=db.collection("drivers").document(who).get()
        if not u.exists or not d.exists or (u.to_dict() or {}).get("role")!="DRIVER" or (u.to_dict() or {}).get("active") is not True or (d.to_dict() or {}).get("uid")!=who:
            raise RuntimeError(f"Driver identity invalid: {name}")

def plan_one(index,centers,address_reference,min_gain,target_gain,max_attempts):
    # Imports deliberately delayed until planning needs OR-Tools/ORS.
    from app.route_preview import StopPoint, PreviewRequest, compute_preview
    from fastapi import HTTPException
    who=DRIVERS[index%2][1]
    center=centers[index%len(centers)]
    dep=center["geo"]
    route_id=uid(f"route:{index:03d}")
    order_ids=[uid(f"order:{index:03d}:{n}") for n in range(5)]
    rng=random.Random(f"{TAG}:{index}")
    nearby=sorted(address_reference,
        key=lambda x:(x["geo"]["latitude"]-dep["latitude"])**2
                    +(x["geo"]["longitude"]-dep["longitude"])**2)
    nearby=nearby[:max(5,min(20,len(nearby)))]
    fallback = None
    for attempt in range(max_attempts):
        points=[]
        addresses=[]
        for n in range(5):
            seed=nearby[rng.randrange(len(nearby))]
            lat=seed["geo"]["latitude"]+rng.uniform(-0.007,0.007)
            lon=seed["geo"]["longitude"]+rng.uniform(-0.007,0.007)
            lat=max(-12.29,min(-11.81,lat))
            lon=max(-77.19,min(-76.81,lon))
            points.append({"latitude":round(lat,6),"longitude":round(lon,6)})
            addresses.append(synthetic_address(seed["label"],index,n))
        try:
            result=compute_preview(PreviewRequest(
                depot=StopPoint(id="__depot__",**dep),
                stops=[StopPoint(id=oid,**geo) for oid,geo in zip(order_ids,points)]))
        except (HTTPException, ValueError):
            continue
        if result.improvement_pct <= min_gain:
            continue
        creation,assigned,started,completed=schedule(index)
        candidate = {"index":index,"driver_uid":who,"route_id":route_id,
                "center":center,"order_ids":order_ids,"points":points,"addresses":addresses,
                "ordered_order_ids":result.ordered_order_ids,
                "baseline_seconds":result.baseline_seconds,
                "optimized_seconds":result.optimized_seconds,
                "baseline_meters":result.baseline_meters,
                "optimized_meters":result.optimized_meters,
                "improvement_pct":result.improvement_pct,
                "matrix_fingerprint":result.matrix_fingerprint,
                "matrix_provider":result.matrix_provider,
                "warnings":result.warnings,
                "created_at":creation.isoformat(),"assigned_at":assigned.isoformat(),
                "started_at":started.isoformat(),"completed_at":completed.isoformat()}
        if result.improvement_pct >= target_gain:
            return candidate
        if fallback is None or result.improvement_pct > fallback["improvement_pct"]:
            fallback = candidate
    if fallback is not None:
        return fallback
    raise RuntimeError(f"Route {index+1} could not reach >{min_gain}% estimated gain in {max_attempts} real ORS attempts. Nothing was fabricated.")

def verify_plan(plan,min_gain):
    assert plan.get("tag")==TAG and plan.get("project")==PROJECT and plan.get("database")==DATABASE
    records=plan.get("routes") or []
    assert len(records)==100 and {r["index"] for r in records}==set(range(100))
    assert len({r["route_id"] for r in records})==100
    ids=[oid for r in records for oid in r["order_ids"]]
    assert len(ids)==500 and len(set(ids))==500
    for r in records:
        assert len(r["order_ids"])==len(r["points"])==len(r["addresses"])==len(r["ordered_order_ids"])==5
        assert set(r["ordered_order_ids"])==set(r["order_ids"])
        assert r["improvement_pct"]>min_gain and r["optimized_seconds"]<r["baseline_seconds"]
        assert r["matrix_provider"]=="openrouteservice"
        assert r["driver_uid"]==DRIVERS[r["index"]%2][1]
        assert all(datetime.fromisoformat(r[k]).tzinfo for k in ("created_at","assigned_at","started_at","completed_at"))
    return records

def plan(args,db):
    if not os.getenv("ORS_API_KEY"):
        raise RuntimeError("ORS_API_KEY not set in Cloud Shell. Do not paste API keys into the chat or repository.")
    validate_drivers(db)
    centers=active_centers(db)
    reference=existing_address_reference(db)
    print(f"Existing address references: {len(reference)}; new addresses are synthetic.")
    p=Path(args.plan)
    if p.exists():
        data=json.loads(p.read_text())
        if data.get("tag")!=TAG or data.get("project")!=PROJECT or data.get("database")!=DATABASE or data.get("min_gain")!=args.min_gain or data.get("target_gain")!=args.target_gain:
            raise RuntimeError("Existing plan belongs to a different scenario; use another --plan filename")
    else:
        data={"tag":TAG,"project":PROJECT,"database":DATABASE,"min_gain":args.min_gain,"target_gain":args.target_gain,"routes":[]}
    records={r["index"]:r for r in data["routes"]}
    new_count=0
    for i in range(100):
        if i in records: continue
        if args.max_new>0 and new_count>=args.max_new:
            break
        item=plan_one(i,centers,reference,args.min_gain,args.target_gain,args.attempts)
        records[i]=item
        new_count+=1
        data["routes"]=[records[j] for j in sorted(records)]
        p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
        print(f"PLANNED {len(records):3}/100 route={item['route_id']} driver={DRIVERS[i%2][0]} gain_estimated={item['improvement_pct']:.2f}%")
    print(f"Plan saved: {p} routes={len(records)}/100. Firestore UNCHANGED.")
    if len(records)==100:
        verify_plan(data,args.min_gain)
        reached=sum(r["improvement_pct"]>=args.target_gain for r in records.values())
        base=sum(r["baseline_seconds"] for r in records.values())
        opt=sum(r["optimized_seconds"] for r in records.values())
        print(f"PLAN READY: 100 routes, 500 orders; >= {args.target_gain}%: {reached}/100; weighted time saving estimated: {100*(base-opt)/base:.2f}%")
        print("Favorable selected simulation, not observed operational saving. Use --apply only after review.")

def apply(args,db):
    from google.cloud import firestore
    p=Path(args.plan)
    data=json.loads(p.read_text())
    records=verify_plan(data,args.min_gain)
    validate_drivers(db)
    # Preflight ALL known IDs to detect unrelated collisions before writing.
    for r in records:
        refs=[db.collection("routes").document(r["route_id"])]
        refs += [db.collection("orders").document(oid) for oid in r["order_ids"]]
        existing=[ref.get() for ref in refs]
        if any(s.exists for s in existing):
            if not all(s.exists and (s.to_dict() or {}).get("synthetic_batch")==TAG for s in existing):
                raise RuntimeError(f"Collision/partial record at route index {r['index']}; no writes made")
    print("Preflight PASS: 100 unique synthetic scenario IDs, no unrelated records.")
    if not args.confirm_write:
        print("DRY RUN PASS: add --confirm-write to create history; no writes performed.")
        return
    for r in records:
        rid=r["route_id"]
        route_ref=db.collection("routes").document(rid)
        order_refs=[db.collection("orders").document(oid) for oid in r["order_ids"]]
        now=lambda k:datetime.fromisoformat(r[k])
        points=dict(zip(r["order_ids"],r["points"]))
        addresses=dict(zip(r["order_ids"],r["addresses"]))
        route={
            "id":rid,"route_type":"OPTIMIZED","status":"COMPLETED",
            "driver_id":r["driver_uid"],"assigned_by":f"synthetic:{TAG}",
            "created_by":f"synthetic:{TAG}","depot":r["center"]["geo"],
            "distribution_center_id":r["center"]["id"],
            "distribution_center_name":r["center"]["name"],
            "order_ids":r["order_ids"],"baseline_order_ids":r["order_ids"],
            "ordered_order_ids":r["ordered_order_ids"],
            "baseline_seconds":r["baseline_seconds"],"optimized_seconds":r["optimized_seconds"],
            "baseline_meters":r["baseline_meters"],"optimized_meters":r["optimized_meters"],
            "improvement_pct":r["improvement_pct"],"matrix_fingerprint":r["matrix_fingerprint"],
            "matrix_provider":"openrouteservice","data_origin":"estimated",
            "warnings":[*r["warnings"],"Synthetic selected favorable training data; no real deliveries or observed savings"],
            "created_at":now("created_at"),"assigned_at":now("assigned_at"),
            "started_at":now("started_at"),"completed_at":now("completed_at"),
            "updated_at":now("completed_at"),"version":9,
            "completed_summary":{"delivered":5,"failed":0,"total":5},
            "stop_snapshots":[{"id":oid,"address_label":addresses[oid],"geo":points[oid]}
                             for oid in r["order_ids"]],
            "synthetic_batch":TAG,"synthetic_history_import":True,
        }
        orders=[{"id":oid,"created_by":f"synthetic:{TAG}","address_label":addresses[oid],
                 "geo":points[oid],"status":"DELIVERED","route_id":rid,
                 "created_at":now("created_at"),"updated_at":now("completed_at"),
                 "resolved_at":now("completed_at"),"resolved_by":r["driver_uid"],
                 "due_at":None,"version":4,"data_origin":"synthetic",
                 "synthetic_batch":TAG,"synthetic_history_import":True}
                for oid in r["order_ids"]]
        @firestore.transactional
        def insert(tx):
            snaps=[ref.get(transaction=tx) for ref in [route_ref,*order_refs]]
            if all(s.exists for s in snaps):
                if all((s.to_dict() or {}).get("synthetic_batch")==TAG for s in snaps):
                    return "EXISTS"
                raise RuntimeError(f"Unrelated existing records: {rid}")
            if any(s.exists for s in snaps):
                raise RuntimeError(f"Partial existing records: {rid}")
            tx.create(route_ref,route)
            for ref,order in zip(order_refs,orders):
                tx.create(ref,order)
            return "CREATED"
        outcome=insert(db.transaction())
        print(f"{r['index']+1:03d}/100 {outcome}: {rid} driver={DRIVERS[r['index']%2][0]}")
    print("Completed. Validate counts/read endpoints from Web V2.1; no driver_assignments or user state altered.")

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--plan",default="/tmp/smartroute-historical-oct-dec-2026-v1.json")
    a.add_argument("--min-gain",type=float,default=16.0)
    a.add_argument("--target-gain",type=float,default=20.0,help="Preferred estimated gain threshold")
    a.add_argument("--attempts",type=int,default=15,help="Max real ORS attempts per route")
    a.add_argument("--max-new",type=int,default=5,help="New planning calls per invocation (0=all); resumable")
    a.add_argument("--resume-count",type=int,default=0,help=argparse.SUPPRESS)
    a.add_argument("--apply",action="store_true",help="Verify plan and Firestore; read-only unless --confirm-write")
    a.add_argument("--confirm-write",action="store_true",help="Explicitly write synthetic historical records")
    args=a.parse_args()
    if args.min_gain<16 or args.min_gain>=100: raise RuntimeError("Minimum must be >=16 and <100")
    if args.target_gain<=args.min_gain or args.target_gain>=100: raise RuntimeError("Target must exceed minimum and be <100")
    if args.confirm_write and not args.apply: raise RuntimeError("--confirm-write requires --apply")
    os.environ["GOOGLE_CLOUD_PROJECT"]=PROJECT
    os.environ["FIRESTORE_DATABASE_ID"]=DATABASE
    db=database()
    if args.apply: apply(args,db)
    else: plan(args,db)

if __name__=="__main__":
    try:main()
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}",file=sys.stderr)
        sys.exit(1)
