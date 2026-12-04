"""US-011: reserve one DRIVER for one optimized PLANNED route atomically.

This adapter has no public API registration yet; deploy only after emulator,
auth, gateway and contract tests. Firestore client targets named database via
firestore_config.firestore_client.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json

from google.cloud import firestore
from .driver_assignment import AssignDriverRequest, DriverRoute, DriverStop, DriverSummary, DriverPage
from .firestore_config import firestore_client
from .optimized_routes import OptimizedRoute


class DriverAssignmentConflict(Exception):
    """Stale version, occupied driver, or route already assigned."""


class DriverAssignmentMissing(Exception):
    """Route or DRIVER identity record does not exist."""


def _request_hash(payload: AssignDriverRequest) -> str:
    body = {"driver_id": payload.driver_id,
            "expected_version": payload.expected_version}
    return sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


class FirestoreDriverAssignmentRepository:
    def __init__(self, db=None):
        self.db = db if db is not None else firestore_client()

    def list_available(self, *, limit: int, after: str | None = None) -> DriverPage:
        """Bounded scan, validated against both Firebase role and occupancy.

        Legacy driver records are never trusted as identity evidence.
        Query is strictly read-only and does not reserve a candidate.
        The assign transaction is still authoritative.
        """
        if not 1 <= limit <= 20:
            raise ValueError("Invalid limit")
        drivers = self.db.collection("drivers")
        query = drivers.order_by("__name__")
        if after:
            if "/" in after or len(after) > 128:
                raise ValueError("Invalid cursor")
            prior = drivers.document(after).get()
            if not prior.exists:
                raise ValueError("Invalid cursor")
            query = query.start_after(prior)
        candidates = list(query.limit(101).stream())
        result = []
        scanned = 0
        for candidate in candidates[:100]:
            scanned += 1
            d = candidate.to_dict() or {}
            uid = candidate.id
            if (d.get("uid") != uid or d.get("active") is not True
                or d.get("available") is not True):
                continue
            profile = self.db.collection("users").document(uid).get()
            if not profile.exists:
                continue
            identity = profile.to_dict() or {}
            if identity.get("role") != "DRIVER" or identity.get("active") is not True:
                continue
            if self.db.collection("driver_assignments").document(uid).get().exists:
                continue
            name = d.get("display_name")
            if not isinstance(name, str) or not name.strip():
                continue
            result.append(DriverSummary(
                uid=uid, display_name=name.strip(), active=True, available=True))
            if len(result) >= limit:
                break
        # The cursor represents the last scanned driver, not the last accepted
        # candidate: skipped/inactive profiles cannot stall pagination.
        more = scanned < len(candidates)
        cursor = candidates[scanned - 1].id if more and scanned else None
        return DriverPage(items=result, next_cursor=cursor)

    def list_directory(self, *, limit: int, after: str | None = None) -> DriverPage:
        """Read-only OPERATOR directory. Includes occupied and inactive DRIVER
        profiles, never relying on availability as the historical lookup gate.
        Cursor walks the bounded drivers collection by document ID.
        """
        if not 1 <= limit <= 20:
            raise ValueError("Invalid limit")
        drivers = self.db.collection("drivers")
        query = drivers.order_by("__name__")
        if after:
            if "/" in after or len(after) > 128 or after in (".", ".."):
                raise ValueError("Invalid cursor")
            prior = drivers.document(after).get()
            if not prior.exists:
                raise ValueError("Invalid cursor")
            query = query.start_after(prior)
        candidates = list(query.limit(101).stream())
        result = []
        scanned = 0
        for candidate in candidates[:100]:
            scanned += 1
            data = candidate.to_dict() or {}
            uid = candidate.id
            if data.get("uid") != uid:
                continue
            profile = self.db.collection("users").document(uid).get()
            if not profile.exists:
                continue
            user = profile.to_dict() or {}
            if user.get("role") != "DRIVER":
                continue
            name = data.get("display_name") or user.get("display_name")
            if not isinstance(name, str) or not name.strip():
                name = "Repartidor " + uid[:8]
            if len(name.strip()) > 120:
                name = name.strip()[:120]
            active = data.get("active") is True and user.get("active") is True
            available = (active and data.get("available") is True and
                         not self.db.collection("driver_assignments").document(uid).get().exists)
            result.append(DriverSummary(uid=uid, display_name=name.strip(),
                                        active=active, available=available))
            if len(result) >= limit:
                break
        more = scanned < len(candidates)
        cursor = candidates[scanned - 1].id if more and scanned else None
        return DriverPage(items=result, next_cursor=cursor)

    def assign(self, route_id: str, payload: AssignDriverRequest, *,
               operator_uid: str) -> OptimizedRoute:
        if not route_id or len(route_id) > 128 or "/" in route_id:
            raise DriverAssignmentMissing("Route not found")
        route_ref = self.db.collection("routes").document(route_id)
        user_ref = self.db.collection("users").document(payload.driver_id)
        driver_ref = self.db.collection("drivers").document(payload.driver_id)
        occupancy_ref = self.db.collection("driver_assignments").document(payload.driver_id)
        fingerprint = _request_hash(payload)
        key = str(payload.idempotency_key)

        @firestore.transactional
        def _commit(tx):
            # Read all references before ANY write: Firestore requirement.
            route_snap = route_ref.get(transaction=tx)
            user_snap = user_ref.get(transaction=tx)
            driver_snap = driver_ref.get(transaction=tx)
            occupancy_snap = occupancy_ref.get(transaction=tx)

            if not route_snap.exists:
                raise DriverAssignmentMissing("Route not found")
            route = route_snap.to_dict() or {}
            if route.get("route_type") != "OPTIMIZED":
                raise DriverAssignmentConflict("Not an optimized route")

            # Retry is allowed only for the same caller, key AND payload.
            if route.get("assignment_idempotency_key") == key:
                if (route.get("assignment_request_hash") != fingerprint
                    or route.get("assigned_by") != operator_uid):
                    raise DriverAssignmentConflict("Idempotency key reused")
                return OptimizedRoute.model_validate(route)

            if route.get("driver_id") is not None:
                raise DriverAssignmentConflict("Route already assigned")
            if route.get("status") != "PLANNED":
                raise DriverAssignmentConflict("Only PLANNED routes can be assigned")
            if route.get("version") != payload.expected_version:
                raise DriverAssignmentConflict("Route version changed")
            if not user_snap.exists or not driver_snap.exists:
                raise DriverAssignmentMissing("Driver profile not found")

            user = user_snap.to_dict() or {}
            driver = driver_snap.to_dict() or {}
            if (user.get("role") != "DRIVER" or user.get("active") is not True
                or driver.get("active") is not True
                or driver.get("available") is not True
                or driver.get("uid") != payload.driver_id):
                raise DriverAssignmentConflict("Driver inactive, invalid or unavailable")
            if occupancy_snap.exists:
                raise DriverAssignmentConflict("Driver already reserved")

            now = datetime.now(timezone.utc)
            next_version = payload.expected_version + 1
            tx.update(route_ref, {
                "driver_id": payload.driver_id,
                "assigned_by": operator_uid,
                "assigned_at": now,
                "updated_at": now,
                "version": next_version,
                "assignment_idempotency_key": key,
                "assignment_request_hash": fingerprint,
            })
            tx.create(occupancy_ref, {
                "driver_id": payload.driver_id,
                "route_id": route_id,
                "status": "RESERVED",
                "version": 1,
                "created_at": now,
                "updated_at": now,
            })
            return OptimizedRoute.model_validate({
                **route,
                "driver_id": payload.driver_id,
                "assigned_by": operator_uid,
                "assigned_at": now,
                "updated_at": now,
                "version": next_version,
            })

        return _commit(self.db.transaction())


    def own_route(self, *, driver_uid: str) -> DriverRoute | None:
        """Project a driver's assigned route; after completion show final receipt.

        The UID comes exclusively from Firebase authentication. Stops preserve the
        original visit order, while the status is read from authoritative orders.
        """
        if not driver_uid or "/" in driver_uid or len(driver_uid) > 128:
            raise DriverAssignmentConflict("Invalid driver identity")
        occupancy = self.db.collection("driver_assignments").document(driver_uid).get()
        if occupancy.exists:
            booking = occupancy.to_dict() or {}
            if (booking.get("driver_id") != driver_uid
                or booking.get("status") not in ("RESERVED", "ACTIVE")):
                raise DriverAssignmentConflict("Invalid driver reservation")
            route_id = booking.get("route_id")
            expected_statuses = ("PLANNED", "ACTIVE")
        else:
            history = self.db.collection("driver_last_routes").document(driver_uid).get()
            if not history.exists:
                return None
            previous = history.to_dict() or {}
            if previous.get("driver_id") != driver_uid:
                raise DriverAssignmentConflict("Invalid completed route history")
            route_id = previous.get("route_id")
            expected_statuses = ("COMPLETED",)

        if not isinstance(route_id, str) or not route_id or "/" in route_id or len(route_id) > 128:
            raise DriverAssignmentConflict("Invalid route reference")
        snap = self.db.collection("routes").document(route_id).get()
        if not snap.exists:
            raise DriverAssignmentConflict("Assigned route is unavailable")
        route = snap.to_dict() or {}
        if (route.get("driver_id") != driver_uid
            or route.get("route_type") != "OPTIMIZED"
            or route.get("status") not in expected_statuses):
            raise DriverAssignmentConflict("Assigned route is not accessible")

        ordered_ids = route.get("ordered_order_ids") or []
        if (not 1 <= len(ordered_ids) <= 10
            or len(set(ordered_ids)) != len(ordered_ids)
            or any(not isinstance(oid, str) or "/" in oid for oid in ordered_ids)):
            raise DriverAssignmentConflict("Invalid saved route stops")
        snapshots = route.get("stop_snapshots") or []
        by_id = {
            x["id"]: x for x in snapshots
            if isinstance(x, dict) and isinstance(x.get("id"), str)
        }
        stops = []
        for index, oid in enumerate(ordered_ids, start=1):
            order_snap = self.db.collection("orders").document(oid).get()
            if not order_snap.exists:
                raise DriverAssignmentConflict("Assigned stop not found")
            order = order_snap.to_dict() or {}
            if order.get("route_id") != route_id:
                raise DriverAssignmentConflict("Stop does not belong to route")
            snapshot = by_id.get(oid) or {}
            try:
                stops.append(DriverStop(
                    sequence=index, order_id=oid,
                    address_label=snapshot.get("address_label") or order["address_label"],
                    geo=snapshot.get("geo") or order["geo"],
                    status=order["status"],
                ))
            except (KeyError, ValueError, TypeError) as exc:
                raise DriverAssignmentConflict("Invalid stop data") from exc
        try:
            return DriverRoute(
                id=route_id, status=route["status"], version=route["version"],
                depot=route["depot"], stops=stops,
                optimized_seconds=route["optimized_seconds"],
                optimized_meters=route["optimized_meters"],
                assigned_at=route.get("assigned_at"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            raise DriverAssignmentConflict("Invalid assigned route data") from exc
