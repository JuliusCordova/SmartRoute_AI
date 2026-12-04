/** Pure, read-only projections for the operator center. */
export const ORDER_STATES = ["ALL", "PENDING", "ASSIGNED", "IN_TRANSIT", "DELIVERED", "FAILED"];
export const ROUTE_STATES = ["ALL", "PLANNED", "ACTIVE", "COMPLETED", "CANCELLED"];
export const stateLabel = {
  ALL:"Todos", PENDING:"Pendientes", ASSIGNED:"Asignados", IN_TRANSIT:"En camino",
  DELIVERED:"Entregados", FAILED:"No entregados", PLANNED:"Planificadas",
  ACTIVE:"En recorrido", COMPLETED:"Finalizadas", CANCELLED:"Canceladas",
};
export function filterOrders(orders, state="ALL", query="") {
  const term = String(query).trim().toLocaleLowerCase("es-PE");
  return orders.filter(o =>
    (state === "ALL" || o.status === state) &&
    (!term || [o.id, o.address_label, o.route_id].some(x => String(x || "").toLocaleLowerCase("es-PE").includes(term)))
  );
}
export function filterRoutes(routes, state="ALL") {
  return routes.filter(r => state === "ALL" || r.status === state);
}
export function summarizeOperations(orders, routes) {
  const ordersByState = Object.fromEntries(ORDER_STATES.filter(s=>s!=="ALL").map(s=>[s,0]));
  const routesByState = Object.fromEntries(ROUTE_STATES.filter(s=>s!=="ALL").map(s=>[s,0]));
  orders.forEach(o=>{if(Object.hasOwn(ordersByState,o.status))ordersByState[o.status]++;});
  routes.forEach(r=>{if(Object.hasOwn(routesByState,r.status))routesByState[r.status]++;});
  const resolved = ordersByState.DELIVERED + ordersByState.FAILED;
  const eligible = routes.filter(r=>Number.isFinite(r.baseline_seconds) && Number.isFinite(r.optimized_seconds) && r.baseline_seconds>0);
  const baseline = eligible.reduce((n,r)=>n+r.baseline_seconds,0);
  const optimized = eligible.reduce((n,r)=>n+r.optimized_seconds,0);
  return {
    ordersByState, routesByState, orderCount:orders.length, routeCount:routes.length,
    resolved, delivered:ordersByState.DELIVERED, failed:ordersByState.FAILED,
    deliveryRate:resolved ? 100*ordersByState.DELIVERED/resolved : null,
    estimatedImprovement:baseline>0 ? 100*(baseline-optimized)/baseline : null,
    estimatedRoutes:eligible.length,
  };
}
/** US-011: estimates use exact seconds/meters from persisted route records.
 * No GPS-derived duration, punctuality or savings are inferred.
 */
export function projectRouteIndicators(routes) {
  return routes.map(route => {
    const baselineSeconds = route.baseline_seconds;
    const optimizedSeconds = route.optimized_seconds;
    const baselineMeters = route.baseline_meters;
    const optimizedMeters = route.optimized_meters;
    const validTimes = Number.isFinite(baselineSeconds) && Number.isFinite(optimizedSeconds)
      && baselineSeconds > 0 && optimizedSeconds >= 0;
    const validDistances = Number.isFinite(baselineMeters) && Number.isFinite(optimizedMeters)
      && baselineMeters > 0 && optimizedMeters >= 0;
    return {
      id: route.id, status: route.status, stopCount: Array.isArray(route.order_ids) ? route.order_ids.length : 0,
      baselineSeconds:validTimes ? baselineSeconds : null,
      optimizedSeconds:validTimes ? optimizedSeconds : null,
      baselineMeters:validDistances ? baselineMeters : null,
      optimizedMeters:validDistances ? optimizedMeters : null,
      timeImprovement:validTimes ? 100*(baselineSeconds-optimizedSeconds)/baselineSeconds : null,
      distanceImprovement:validDistances ? 100*(baselineMeters-optimizedMeters)/baselineMeters : null,
      dataOrigin:"estimated",
      // No observed driving times are present in the read-only route list.
      observedDuration:null,
    };
  });
}

/** Pagination is explicit so client-side filters never masquerade as server-side aggregate counts. */
export async function fetchPaged(fetchPage,{limit=50,maxPages=10}={}) {
  const items=[];
  let cursor=null, truncated=false;
  for(let page=0;page<maxPages;page++){
    const response=await fetchPage(limit,cursor);
    if(!response || !Array.isArray(response.items)) throw new Error("Respuesta de paginación inválida");
    items.push(...response.items);
    if(!response.next_cursor) return {items,truncated:false};
    if(response.next_cursor===cursor) throw new Error("Cursor de paginación repetido");
    cursor=response.next_cursor;
    truncated=true;
  }
  return {items,truncated};
}

/**
 * UI-only period filter. Input values are minute-precision wall times in Lima
 * (America/Lima, UTC-05:00). Only creation timestamps are available in the
 * current orders and optimized-routes API; no delivery/scheduled time is inferred.
 * Invalid/missing timestamps never become "today".
 */
export function limaWallTime(iso) {
  if (!iso || !Number.isFinite(Date.parse(iso))) return null;
  const fields = new Intl.DateTimeFormat("en-CA",{
    timeZone:"America/Lima",year:"numeric",month:"2-digit",day:"2-digit",
    hour:"2-digit",minute:"2-digit",hourCycle:"h23",
  }).formatToParts(new Date(iso));
  const get=t=>fields.find(x=>x.type===t)?.value;
  return `${get("year")}-${get("month")}-${get("day")}T${get("hour")}:${get("minute")}`;
}
export function validatePeriod(from="",to="") {
  const valid=x=>!x || (/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(x) &&
    Number.isFinite(Date.parse(x+"-05:00")) &&
    new Date(x+"-05:00").toISOString().slice(0,16) !== ""); 
  if(!valid(from)||!valid(to)) return "Fecha u hora inválida.";
  if(from && to && from>to) return "La fecha inicial debe ser anterior o igual a la final.";
  return null;
}
export function filterByCreatedAt(items,from="",to="") {
  if(!from && !to) return items;
  if(validatePeriod(from,to)) return [];
  return items.filter(item=>{
    const t=limaWallTime(item.created_at);
    return t !== null && (!from || t>=from) && (!to || t<=to);
  });
}

/** Rolling calendar-day presets in Peru, inclusive of today and ending now.
 * "Últimos 7 días" = today + six preceding calendar days (midnight Lima).
 * Dates are recalculated on selection; no server contract is changed.
 */
export function recentDaysPeriod(days, now=new Date()) {
  if(![7,15,30,90].includes(days)) throw new RangeError("Período rápido no admitido.");
  if(!(now instanceof Date) || !Number.isFinite(now.getTime())) throw new TypeError("Fecha actual inválida.");
  const to=limaWallTime(now.toISOString());
  const firstDay=new Date(now.getTime()-(days-1)*86400000);
  const from=limaWallTime(firstDay.toISOString()).slice(0,10)+"T00:00";
  return {from,to};
}

/**
 * Driver performance is based on authoritative route -> order relationships.
 * Route creation date determines the reporting period. Orders on those routes
 * are included regardless of their own creation date to avoid mismatched denominators.
 * No driving productivity, real durations or punctuality are inferred.
 */
export function summarizeDrivers(orders, routes) {
  const byOrder=new Map(orders.map(o=>[o.id,o]));
  const byDriver=new Map();
  const resolvedStates=new Set(["DELIVERED","FAILED"]);
  for(const route of routes) {
    const driverId=route.driver_id;
    if(typeof driverId!=="string"||!driverId.trim())continue;
    if(!byDriver.has(driverId))byDriver.set(driverId,{
      driverId, routes:0, completedRoutes:0, plannedRoutes:0, activeRoutes:0,
      assignedOrders:0, delivered:0, failed:0, inTransit:0, unresolved:0,
      unavailableOrders:0, baselineSeconds:0, optimizedSeconds:0,
      estimatedRouteCount:0, syntheticRoutes:0, orderRows:[],
    });
    const stat=byDriver.get(driverId);
    stat.routes++;
    if(route.status==="COMPLETED")stat.completedRoutes++;
    if(route.status==="PLANNED")stat.plannedRoutes++;
    if(route.status==="ACTIVE")stat.activeRoutes++;
    if(route.synthetic_history_import===true)stat.syntheticRoutes++;
    if(Number.isFinite(route.baseline_seconds)&&route.baseline_seconds>0&&
      Number.isFinite(route.optimized_seconds)&&route.optimized_seconds>=0){
      stat.baselineSeconds+=route.baseline_seconds;
      stat.optimizedSeconds+=route.optimized_seconds;
      stat.estimatedRouteCount++;
    }
    const ids=Array.isArray(route.ordered_order_ids)&&route.ordered_order_ids.length?
      route.ordered_order_ids:Array.isArray(route.order_ids)?route.order_ids:[];
    for(const id of new Set(ids)) {
      stat.assignedOrders++;
      const order=byOrder.get(id);
      if(!order||order.route_id!==route.id){
        stat.unavailableOrders++;
        continue;
      }
      if(order.status==="DELIVERED")stat.delivered++;
      else if(order.status==="FAILED")stat.failed++;
      else if(order.status==="IN_TRANSIT")stat.inTransit++;
      else stat.unresolved++;
      stat.orderRows.push({id:order.id,routeId:route.id,status:order.status,
        address:order.address_label||"",synthetic:order.data_origin==="synthetic"});
    }
  }
  return [...byDriver.values()].map(s=>{
    const resolved=s.delivered+s.failed;
    return {
      ...s,resolved,
      effectiveness:resolved?100*s.delivered/resolved:null,
      fulfillment:s.assignedOrders&&s.unavailableOrders===0?
        100*s.delivered/s.assignedOrders:null,
      deliveriesPerCompletedRoute:s.completedRoutes?s.delivered/s.completedRoutes:null,
      estimatedRouteImprovement:s.baselineSeconds>0?
        100*(s.baselineSeconds-s.optimizedSeconds)/s.baselineSeconds:null,
    };
  }).sort((a,b)=>b.delivered-a.delivered||a.driverId.localeCompare(b.driverId));
}

/** Rankings across any number of drivers; never compare insufficient samples as leaders. */
export const MIN_RESOLVED_FOR_RANKING=20;
export const DRIVER_RANKING_MODES=["effectiveness","delivered","perRoute","completedRoutes"];
export function rankDrivers(rows,mode="effectiveness",{minResolved=MIN_RESOLVED_FOR_RANKING,limit=10}={}) {
  if(!DRIVER_RANKING_MODES.includes(mode))throw new RangeError("Indicador de ranking no soportado");
  const eligible=rows.filter(d=>
    mode!=="effectiveness"||(Number.isFinite(d.resolved)&&d.resolved>=minResolved&&Number.isFinite(d.effectiveness)));
  const metric=d=>mode==="effectiveness"?d.effectiveness:
    mode==="delivered"?d.delivered:mode==="perRoute"?d.deliveriesPerCompletedRoute:d.completedRoutes;
  return eligible.filter(d=>Number.isFinite(metric(d)))
    .sort((a,b)=>metric(b)-metric(a)||(b.resolved||0)-(a.resolved||0)||
      String(a.driverId).localeCompare(String(b.driverId))).slice(0,limit);
}
export function summarizeDriverTotals(rows) {
  const total=rows.reduce((a,d)=>{
    a.drivers++;a.routes+=d.routes||0;a.completedRoutes+=d.completedRoutes||0;
    a.delivered+=d.delivered||0;a.failed+=d.failed||0;a.unavailableOrders+=d.unavailableOrders||0;
    return a;
  },{drivers:0,routes:0,completedRoutes:0,delivered:0,failed:0,unavailableOrders:0});
  const resolved=total.delivered+total.failed;
  return {...total,resolved,effectiveness:resolved?100*total.delivered/resolved:null};
}

/**
 * Search routes by driver, assignment and workflow status.
 * All filters are cumulative; caller applies the Lima created_at period first.
 * "Assigned" means a route has a driver_id, not an active reservation.
 */
export function filterRoutesByDriver(routes,{state="ALL",assignment="ALL",driverId="ALL",query=""}={},directory=[]) {
  const names=new Map(directory.filter(d=>d?.uid).map(d=>[d.uid,String(d.display_name||d.name||"")]));
  const term=String(query||"").trim().toLocaleLowerCase("es-PE");
  return routes.filter(r=>{
    const uid=typeof r.driver_id==="string"?r.driver_id.trim():"";
    if(state!=="ALL"&&r.status!==state)return false;
    if(assignment==="ASSIGNED"&&!uid)return false;
    if(assignment==="UNASSIGNED"&&uid)return false;
    if(driverId!=="ALL"&&uid!==driverId)return false;
    if(!term)return true;
    return [r.id,uid,names.get(uid),r.distribution_center_name,r.status]
      .some(v=>String(v||"").toLocaleLowerCase("es-PE").includes(term));
  });
}
