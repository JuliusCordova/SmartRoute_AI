import pytest
from export_pilot_templates import adapt, TAG


def fixture():
    return {"id":"raw-route-id","synthetic_batch":TAG,"synthetic_history_import":True,
            "depot":{"latitude":-12.05,"longitude":-77.04},"optimized_seconds":1000,
            "driver_id":"do-not-export","ordered_order_ids":["b","a"],
            "stop_snapshots":[{"id":"a","geo":{"latitude":-12.07,"longitude":-77.02},"address_label":"omit"},
                              {"id":"b","geo":{"latitude":-12.06,"longitude":-77.03}}]}


def test_export_allowlist_and_order():
    result=adapt(fixture())
    assert set(result)=={"route_id","start","stops"}
    assert result["route_id"]!="raw-route-id"
    assert result["stops"][0]["lat"]==-12.06
    assert all(set(s)=={"lat","lon","planned_minutes","planned_service_minutes"} for s in result["stops"])


def test_reject_untagged_and_inconsistent_routes():
    r=fixture()
    r["synthetic_history_import"]=False
    with pytest.raises(ValueError):
        adapt(r)
    r=fixture()
    r["ordered_order_ids"]=["a","a"]
    with pytest.raises(ValueError):
        adapt(r)
