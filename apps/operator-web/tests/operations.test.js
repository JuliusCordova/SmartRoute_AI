import test from "node:test";
import assert from "node:assert/strict";
import {filterOrders,filterRoutes,summarizeOperations,summarizeDrivers,rankDrivers,summarizeDriverTotals,filterRoutesByDriver,fetchPaged,projectRouteIndicators,limaWallTime,validatePeriod,filterByCreatedAt,recentDaysPeriod} from "../src/operations.js";

const orders=[
  {id:"a",address_label:"Av. Arequipa",status:"PENDING"},
  {id:"b",address_label:"Miraflores",status:"DELIVERED",route_id:"r1"},
  {id:"c",address_label:"Av. Arequipa Sur",status:"FAILED",route_id:"r2"},
  {id:"d",address_label:"Los Olivos",status:"ASSIGNED"},
  {id:"e",address_label:"Lince",status:"IN_TRANSIT"},
];
const routes=[
  {id:"r1",status:"COMPLETED",baseline_seconds:2400,optimized_seconds:1800},
  {id:"r2",status:"PLANNED",baseline_seconds:1200,optimized_seconds:900},
  {id:"r3",status:"ACTIVE",baseline_seconds:0,optimized_seconds:0},
];
test("US-004 filtra por cada estado sin alterar la fuente",()=>{
  for(const state of ["PENDING","DELIVERED","FAILED","ASSIGNED","IN_TRANSIT"])
    assert.equal(filterOrders(orders,state).length,1);
  assert.equal(filterOrders(orders,"ALL").length,5);
  assert.equal(orders.length,5);
});
test("US-004 combina estado, dirección e ID, no depende de mayúsculas",()=>{
  assert.deepEqual(filterOrders(orders,"FAILED","arequipa").map(o=>o.id),["c"]);
  assert.deepEqual(filterOrders(orders,"ALL","R1").map(o=>o.id),["b"]);
  assert.equal(filterOrders(orders,"DELIVERED","arequipa").length,0);
});
test("dashboard respeta conteos y no inventa porcentaje sin resueltos",()=>{
  const s=summarizeOperations(orders,routes);
  assert.equal(s.ordersByState.PENDING,1);
  assert.equal(s.delivered,1);assert.equal(s.failed,1);assert.equal(s.deliveryRate,50);
  assert.equal(s.routesByState.COMPLETED,1);
  assert.equal(s.estimatedRoutes,2);
  assert.equal(s.estimatedImprovement,25);
  assert.equal(summarizeOperations([],[]).deliveryRate,null);
  assert.equal(summarizeOperations([],[]).estimatedImprovement,null);
  assert.equal(filterRoutes(routes,"COMPLETED").length,1);
});
test("paginación recorre cursores y expone límite de cobertura",async()=>{
  const a=await fetchPaged(async(_,cursor)=>cursor?{items:[{id:"2"}],next_cursor:null}:{items:[{id:"1"}],next_cursor:"1"}, {maxPages:2});
  assert.deepEqual(a.items.map(x=>x.id),["1","2"]);assert.equal(a.truncated,false);
  const b=await fetchPaged(async()=>({items:[{id:"x"}],next_cursor:"more"}),{maxPages:1});
  assert.equal(b.truncated,true);
});
test("detecta repetición de cursor y no la interpreta como cobertura total",async()=>{
  await assert.rejects(()=>fetchPaged(async()=>({items:[],next_cursor:"same"}),{maxPages:3}),/repetido/);
});

import {distributionCenterReady,distributionCenterPayload} from "../src/distributionCenter.js";
const inLima=(lat,lng)=>lat>=-12.3&&lat<=-11.8&&lng>=-77.2&&lng<=-76.8;
test("Centro de distribución: exige selección y confirmación cuando corresponde",()=>{
  const approximate={label:"Av. de prueba, Lima",latitude:-12.1,longitude:-77.03,precision:"approximate"};
  assert.equal(distributionCenterReady(null,true,"Centro QA",inLima),false);
  assert.equal(distributionCenterReady(approximate,false,"Centro QA",inLima),false);
  assert.equal(distributionCenterReady(approximate,true,"   ",inLima),false);
  assert.equal(distributionCenterReady(approximate,true,"Centro QA",inLima),true);
});
test("Centro de distribución: rechaza puntos externos sin inventar ubicación",()=>{
  const invalid={label:"Fuera del piloto",latitude:-10.1,longitude:-75.2,precision:"precise"};
  assert.equal(distributionCenterReady(invalid,true,"Centro QA",inLima),false);
});
test("Centro de distribución: envía coordenadas seleccionadas, sin alterar origen histórico",()=>{
  const selected={label:"Centro QA",latitude:-12.1,longitude:-77.03,precision:"precise"};
  assert.deepEqual(distributionCenterPayload(selected),{latitude:-12.1,longitude:-77.03});
  assert.throws(()=>distributionCenterPayload(null),/no seleccionado/);
});

test("US-011: métricas de tiempo y distancia conservan valores exactos y origen estimado",()=>{
  const result=projectRouteIndicators([{
    id:"r-proto",status:"COMPLETED",order_ids:["a","b"],
    baseline_seconds:1927,optimized_seconds:1503,
    baseline_meters:18550,optimized_meters:15260,
  }]);
  assert.equal(result.length,1);
  assert.equal(result[0].stopCount,2);
  assert.equal(result[0].baselineSeconds,1927);
  assert.equal(result[0].optimizedSeconds,1503);
  assert.ok(Math.abs(result[0].timeImprovement - 100*424/1927)<1e-9);
  assert.ok(Math.abs(result[0].distanceImprovement - 100*3290/18550)<1e-9);
  assert.equal(result[0].dataOrigin,"estimated");
  assert.equal(result[0].observedDuration,null);
});
test("US-011: no inventa KPI cuando no hay matriz válida",()=>{
  const result=projectRouteIndicators([{id:"incomplete",status:"ACTIVE",order_ids:[],baseline_seconds:0,optimized_seconds:0,baseline_meters:null,optimized_meters:null}])[0];
  assert.equal(result.timeImprovement,null);
  assert.equal(result.distanceImprovement,null);
  assert.equal(result.baselineSeconds,null);
  assert.equal(result.observedDuration,null);
});
test("US-011: no modifica el arreglo de rutas recibido",()=>{
  const before=Object.freeze({id:"test",status:"ACTIVE",order_ids:Object.freeze(["a"]),baseline_seconds:90,optimized_seconds:100,baseline_meters:100,optimized_meters:110});
  const rows=Object.freeze([before]);
  assert.equal(projectRouteIndicators(rows)[0].timeImprovement, -11.11111111111111);
  assert.deepEqual(rows,[before]);
});

test("fecha/hora en America/Lima incluye límites y respeta UTC",()=>{
  const events=[
    {id:"before",created_at:"2026-11-28T14:59:59Z"},
    {id:"start",created_at:"2026-11-28T15:00:00Z"},
    {id:"end",created_at:"2026-11-28T15:59:59Z"},
    {id:"after",created_at:"2026-11-28T16:00:00Z"},
    {id:"missing"},{id:"bad",created_at:"cualquiera"},
  ];
  assert.equal(limaWallTime("2026-11-28T15:00:00Z"),"2026-11-28T10:00");
  assert.deepEqual(filterByCreatedAt(events,"2026-11-28T10:00","2026-11-28T10:59").map(x=>x.id),["start","end"]);
  assert.equal(filterByCreatedAt(events).length,6);
  assert.deepEqual(filterByCreatedAt(events,"2026-11-28T10:00","").map(x=>x.id),["start","end","after"]);
  assert.deepEqual(filterByCreatedAt(events,"","2026-11-28T09:59").map(x=>x.id),["before"]);
});
test("filtro de registro es inmutable, independiente de estados y no inventa fechas",()=>{
  const rows=Object.freeze([{id:"a",status:"ACTIVE",created_at:"2026-11-28T15:30:00Z"},{id:"b",status:"COMPLETED",created_at:null}]);
  const within=filterByCreatedAt(rows,"2026-11-28T10:00","2026-11-28T11:00");
  assert.deepEqual(within.map(x=>x.id),["a"]);
  assert.deepEqual(filterRoutes(within,"ACTIVE").map(x=>x.id),["a"]);
  assert.equal(rows.length,2);
  assert.equal(validatePeriod("2026-11-28T11:00","2026-11-28T10:00") !== null,true);
  assert.equal(validatePeriod("2026-11-28T10:00","2026-11-28T11:00"),null);
  assert.deepEqual(filterByCreatedAt(rows,"2026-11-28T11:00","2026-11-28T10:00"),[]);
});

test("períodos rápidos 7/15/30/90 rellenan hora Lima y límites calendario",()=>{
  const now=new Date("2026-11-29T01:05:00Z"); // 28 nov 20:05 en Lima
  assert.deepEqual(recentDaysPeriod(7,now),{from:"2026-11-22T00:00",to:"2026-11-28T20:05"});
  assert.deepEqual(recentDaysPeriod(15,now),{from:"2026-11-14T00:00",to:"2026-11-28T20:05"});
  assert.deepEqual(recentDaysPeriod(30,now),{from:"2026-10-30T00:00",to:"2026-11-28T20:05"});
  assert.deepEqual(recentDaysPeriod(90,now),{from:"2026-08-31T00:00",to:"2026-11-28T20:05"});
  assert.throws(()=>recentDaysPeriod(6,now),RangeError);
  const sample=[
    {id:"inside",created_at:"2026-11-22T05:00:00Z"},
    {id:"before",created_at:"2026-11-22T04:59:59Z"},
  ];
  const {from,to}=recentDaysPeriod(7,now);
  assert.deepEqual(filterByCreatedAt(sample,from,to).map(x=>x.id),["inside"]);
});

test("repartidores: relaciona pedidos por ruta y calcula efectividad individual",()=>{
  const records=[
    {id:"o1",route_id:"r1",status:"DELIVERED",address_label:"Simulada 1",data_origin:"synthetic"},
    {id:"o2",route_id:"r1",status:"FAILED",address_label:"Simulada 2",data_origin:"synthetic"},
    {id:"o3",route_id:"r2",status:"DELIVERED",address_label:"Simulada 3",data_origin:"synthetic"},
    {id:"o4",route_id:"r3",status:"ASSIGNED",address_label:"Simulada 4"},
  ];
  const routeRecords=[
    {id:"r1",driver_id:"u1",status:"COMPLETED",order_ids:["o1","o2"],baseline_seconds:1000,optimized_seconds:700,synthetic_history_import:true},
    {id:"r2",driver_id:"u2",status:"COMPLETED",order_ids:["o3"],baseline_seconds:1000,optimized_seconds:800,synthetic_history_import:true},
    {id:"r3",driver_id:"u2",status:"PLANNED",order_ids:["o4"],baseline_seconds:900,optimized_seconds:600},
    {id:"r4",driver_id:null,status:"PLANNED",order_ids:[]},
  ];
  const stats=summarizeDrivers(records,routeRecords);
  const one=stats.find(s=>s.driverId==="u1"),two=stats.find(s=>s.driverId==="u2");
  assert.equal(stats.length,2);
  assert.equal(one.delivered,1);assert.equal(one.failed,1);
  assert.equal(one.effectiveness,50);
  assert.equal(one.assignedOrders,2);
  assert.equal(one.deliveriesPerCompletedRoute,1);
  assert.equal(one.estimatedRouteImprovement,30);
  assert.equal(two.delivered,1);assert.equal(two.unresolved,1);
  assert.equal(two.effectiveness,100);
  assert.equal(two.fulfillment,50);
  assert.equal(two.plannedRoutes,1);assert.equal(two.completedRoutes,1);
  assert.equal(two.syntheticRoutes,1);
  assert.equal(records.length,4);assert.equal(routeRecords.length,4);
});
test("repartidores: no atribuye pedidos de otra ruta ni inventa datos faltantes",()=>{
  const records=[{id:"o",route_id:"r-other",status:"DELIVERED"}];
  const result=summarizeDrivers(records,[{id:"r",driver_id:"u",status:"COMPLETED",ordered_order_ids:["o","missing"]}])[0];
  assert.equal(result.assignedOrders,2);
  assert.equal(result.unavailableOrders,2);
  assert.equal(result.delivered,0);
  assert.equal(result.effectiveness,null);
  assert.equal(result.fulfillment,null);
  assert.equal(result.estimatedRouteImprovement,null);
});
test("repartidores: cero rutas significa ninguna métrica",()=>{
  assert.deepEqual(summarizeDrivers([],[]),[]);
  const only=summarizeDrivers([],[{id:"r",driver_id:"u",status:"PLANNED",order_ids:[]}])[0];
  assert.equal(only.effectiveness,null);
  assert.equal(only.deliveriesPerCompletedRoute,null);
  assert.equal(only.estimatedRouteImprovement,null);
});

test("Top 10: escala con cualquier cantidad de repartidores y respeta el ranking",()=>{
  const rows=Array.from({length:15},(_,i)=>({
    driverId:"driver-"+i,resolved:30+i,delivered:30+i,failed:0,
    effectiveness:80+i,completedRoutes:15-i,deliveriesPerCompletedRoute:i/2,
  }));
  const top=rankDrivers(rows,"effectiveness");
  assert.equal(top.length,10);
  assert.equal(top[0].driverId,"driver-14");
  assert.equal(top[9].driverId,"driver-5");
  assert.equal(rankDrivers(rows,"delivered")[0].driverId,"driver-14");
  assert.equal(rankDrivers(rows,"completedRoutes")[0].driverId,"driver-0");
  assert.equal(rankDrivers(rows,"perRoute")[0].driverId,"driver-14");
});
test("Top 10 de efectividad excluye muestras pequeñas y no altera los datos",()=>{
  const rows=[
    {driverId:"a",resolved:2,delivered:2,effectiveness:100},
    {driverId:"b",resolved:30,delivered:28,effectiveness:93.33},
    {driverId:"c",resolved:25,delivered:25,effectiveness:100},
  ];
  assert.deepEqual(rankDrivers(rows,"effectiveness").map(x=>x.driverId),["c","b"]);
  assert.equal(rows[0].driverId,"a");
  assert.throws(()=>rankDrivers(rows,"desconocido"),RangeError);
});
test("Agregado global pondera por pedidos y no promedia porcentajes por repartidor",()=>{
  const result=summarizeDriverTotals([
    {routes:2,completedRoutes:2,delivered:10,failed:0,unavailableOrders:0},
    {routes:1,completedRoutes:1,delivered:1,failed:9,unavailableOrders:0},
  ]);
  assert.equal(result.drivers,2);assert.equal(result.completedRoutes,3);
  assert.equal(result.resolved,20);assert.equal(result.delivered,11);
  assert.equal(result.effectiveness,55);
  assert.equal(summarizeDriverTotals([]).effectiveness,null);
});

test("Rutas: filtros de conductor, asignación y estado son acumulativos",()=>{
  const rows=[
    {id:"r-a",driver_id:"uid-a",status:"PLANNED",distribution_center_name:"Sede Norte"},
    {id:"r-b",driver_id:"uid-b",status:"COMPLETED",distribution_center_name:"Sede Sur"},
    {id:"r-c",driver_id:null,status:"PLANNED",distribution_center_name:"Sede Norte"},
    {id:"r-d",status:"CANCELLED",distribution_center_name:"Centro"},
  ];
  const names=[{uid:"uid-a",display_name:"Lucía Mendoza"},{uid:"uid-b",display_name:"Jorge de la Cruz"}];
  assert.deepEqual(filterRoutesByDriver(rows,{assignment:"ASSIGNED"}).map(x=>x.id),["r-a","r-b"]);
  assert.deepEqual(filterRoutesByDriver(rows,{assignment:"UNASSIGNED"}).map(x=>x.id),["r-c","r-d"]);
  assert.deepEqual(filterRoutesByDriver(rows,{state:"PLANNED",assignment:"UNASSIGNED"}).map(x=>x.id),["r-c"]);
  assert.deepEqual(filterRoutesByDriver(rows,{state:"COMPLETED",driverId:"uid-b",assignment:"ASSIGNED"}).map(x=>x.id),["r-b"]);
  assert.deepEqual(filterRoutesByDriver(rows,{query:"Lucía"},names).map(x=>x.id),["r-a"]);
  assert.deepEqual(filterRoutesByDriver(rows,{query:"UID-B"},names).map(x=>x.id),["r-b"]);
  assert.deepEqual(filterRoutesByDriver(rows,{query:"sur"},names).map(x=>x.id),["r-b"]);
  assert.deepEqual(filterRoutesByDriver(rows,{state:"COMPLETED",driverId:"uid-a"}),[]);
  assert.equal(rows.length,4);
});
test("Rutas: búsqueda sin catálogo permite UID; reserva no se infiere de driver_id",()=>{
  const r={id:"route",driver_id:"conductor-xyz",status:"COMPLETED"};
  assert.deepEqual(filterRoutesByDriver([r],{query:"conductor-xyz"}),[r]);
  assert.deepEqual(filterRoutesByDriver([r],{assignment:"ASSIGNED"}),[r]);
});


test("Paginación histórica: 500 rutas y 100 páginas de capacidad", async()=>{
  const rows=Array.from({length:500},(_,i)=>({id:String(i)}));
  const result=await fetchPaged(async(limit,cursor)=>{
    const start=cursor===null?0:Number(cursor);
    const end=Math.min(start+limit,rows.length);
    return {items:rows.slice(start,end),next_cursor:end<rows.length?String(end):null};
  },{limit:20,maxPages:100});
  assert.equal(result.items.length,500);
  assert.equal(result.truncated,false);
  assert.equal(new Set(result.items.map(x=>x.id)).size,500);
});
test("Paginación histórica: advierte cuando excede capacidad",async()=>{
  const result=await fetchPaged(async(limit,cursor)=>{
    const start=cursor===null?0:Number(cursor);
    return {items:Array.from({length:limit},(_,i)=>({id:String(start+i)})),next_cursor:String(start+limit)};
  },{limit:20,maxPages:100});
  assert.equal(result.items.length,2000);
  assert.equal(result.truncated,true);
});
