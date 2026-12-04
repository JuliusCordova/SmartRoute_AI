import React, {useEffect, useLayoutEffect, useMemo, useRef, useState} from "react";
import {createRoot} from "react-dom/client";
import {initializeApp} from "firebase/app";
import {getAuth, GoogleAuthProvider, signInWithPopup, onAuthStateChanged, signOut} from "firebase/auth";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/700.css";
import "@fontsource/barlow-condensed/600.css";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/ibm-plex-mono/500.css";
import "@fontsource/ibm-plex-mono/600.css";
import "./style.css";
import {ORDER_STATES,ROUTE_STATES,stateLabel,filterOrders,filterRoutes,summarizeOperations,summarizeDrivers,rankDrivers,summarizeDriverTotals,MIN_RESOLVED_FOR_RANKING,filterRoutesByDriver,fetchPaged,projectRouteIndicators,filterByCreatedAt,validatePeriod,limaWallTime,recentDaysPeriod} from "./operations.js";
import {distributionCenterReady,distributionCenterPayload} from "./distributionCenter.js";

const cfg = window.__SMARTROUTE_CONFIG__ || {};
const configured = Boolean(cfg.firebase?.apiKey && cfg.firebase?.appId && cfg.gatewayUrl);
const auth = configured ? getAuth(initializeApp(cfg.firebase)) : null;
const GATEWAY = (cfg.gatewayUrl || "").replace(/\/$/, "");
const CUSTOMER_TRACKING_URL = (cfg.customerTrackingUrl || "").replace(/\/$/, "");
const LIMA = [-12.095, -77.035];
const inside = (lat,lng) => lat>=-12.30&&lat<=-11.80&&lng>=-77.20&&lng<=-76.80;
const mins = v=>Math.round(v/60).toLocaleString("es-PE")+" min";
const km = v=>(v/1000).toLocaleString("es-PE",{maximumFractionDigits:2})+" km";
const hm = v=>{const m=Math.round(v/60);return m>=60?Math.floor(m/60)+" h "+String(m%60).padStart(2,"0")+" min":m+" min";};
const starting = {address_label:"",latitude:null,longitude:null,precision:null};
const initialCenter={label:"Ubicación inicial del centro (preconfigurada)",latitude:-12.095,longitude:-77.035,precision:"legacy"};
const TARGET_PCT = 20; // Meta OE1 del proyecto: −20 % de tiempo por entrega.
const short = id=>String(id||"").slice(0,8);
const one = {PENDING:"Pendiente",ASSIGNED:"Asignado",IN_TRANSIT:"En camino",DELIVERED:"Entregado",FAILED:"No entregado",
  PLANNED:"Planificada",ACTIVE:"En recorrido",COMPLETED:"Finalizada",CANCELLED:"Cancelada"};
const STATE_COLOR = {PENDING:"var(--base)",ASSIGNED:"var(--info)",IN_TRANSIT:"var(--accent)",DELIVERED:"var(--ok)",FAILED:"var(--bad)",
  PLANNED:"var(--info)",ACTIVE:"var(--accent)",COMPLETED:"var(--ok)",CANCELLED:"var(--base)"};
const reducedMotion = ()=>window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
function when(iso){
  if(!iso)return "—";
  const d=new Date(iso), now=new Date();
  const t=d.toLocaleTimeString("es-PE",{hour:"2-digit",minute:"2-digit",hour12:false});
  return d.toDateString()===now.toDateString()?t:d.toLocaleDateString("es-PE",{day:"2-digit",month:"2-digit"})+" "+t;
}

async function api(path, method, token, data){
  const resp=await fetch(GATEWAY+path,{method,headers:{"Authorization":"Bearer "+token, ...(data?{"Content-Type":"application/json"}:{})},body:data?JSON.stringify(data):undefined,cache:"no-store"});
  const body=await resp.json().catch(()=>({}));
  if(!resp.ok) throw new Error(typeof body.detail==="string"?body.detail:"Error HTTP "+resp.status);
  return body;
}

/* ---------- piezas visuales ---------- */
function useCountUp(target, decimals=0){
  const [value,setValue]=useState(target??0);
  const from=useRef(0);
  useEffect(()=>{
    if(target===null||target===undefined||!Number.isFinite(target)){setValue(target);return;}
    if(reducedMotion()){setValue(target);from.current=target;return;}
    const start=performance.now(), a=from.current, dur=900;
    let raf;
    const tick=now=>{
      const p=Math.min(1,(now-start)/dur), e=1-Math.pow(1-p,3);
      setValue(a+(target-a)*e);
      if(p<1)raf=requestAnimationFrame(tick);else from.current=target;
    };
    raf=requestAnimationFrame(tick);
    return ()=>cancelAnimationFrame(raf);
  },[target]);
  if(value===null||value===undefined||!Number.isFinite(value))return "—";
  return value.toLocaleString("es-PE",{minimumFractionDigits:decimals,maximumFractionDigits:decimals});
}

function Segmented({label, options, value, onChange}){
  const wrap=useRef(null);
  const [mark,setMark]=useState(null);
  useLayoutEffect(()=>{
    const el=wrap.current?.querySelector('[aria-pressed="true"]');
    if(el)setMark({left:el.offsetLeft,width:el.offsetWidth,top:el.offsetTop,height:el.offsetHeight});
  },[value,options.map(o=>o.count).join()]);
  return <div className="segmented" role="group" aria-label={label} ref={wrap}>
    {mark&&<span className="seg-mark" aria-hidden="true" style={{transform:`translate(${mark.left}px,${mark.top}px)`,width:mark.width,height:mark.height}}/>}
    {options.map(o=><button type="button" key={o.value} aria-pressed={value===o.value} onClick={()=>onChange(o.value)}>
      {o.color&&<i style={{background:o.color}}/>}{o.label}{o.count!==undefined&&<b>{o.count}</b>}
    </button>)}
  </div>;
}

function Gauge({pct}){
  const has=pct!==null&&Number.isFinite(pct);
  const shown=useCountUp(has?pct:null,1);
  const R=80, C=Math.PI*R, scale=TARGET_PCT*1.5; // la escala llega a 30 % para que la meta quede en dos tercios
  const filled=has?Math.min(pct,scale)/scale:0;
  const [draw,setDraw]=useState(0);
  useEffect(()=>{const t=requestAnimationFrame(()=>setDraw(filled));return ()=>cancelAnimationFrame(t);},[filled]);
  const ang=Math.PI*(1-TARGET_PCT/scale), tx=100+R*Math.cos(ang), ty=100-R*Math.sin(ang);
  return <div className="gauge">
    <svg viewBox="0 0 200 118" role="img" aria-label={has?`Mejora estimada ${pct.toFixed(1)} % frente a la meta de ${TARGET_PCT} %`:"Sin rutas para estimar"}>
      <path d="M20 100 A80 80 0 0 1 180 100" className="g-track"/>
      <path d="M20 100 A80 80 0 0 1 180 100" className="g-fill" style={{strokeDasharray:C,strokeDashoffset:C*(1-draw)}}/>
      <line x1={100+(R-14)*Math.cos(ang)} y1={100-(R-14)*Math.sin(ang)} x2={tx+8*Math.cos(ang)} y2={ty-8*Math.sin(ang)} className="g-target"/>
      <text x={tx+16*Math.cos(ang)} y={ty-16*Math.sin(ang)} className="g-target-label" textAnchor="start">meta {TARGET_PCT} %</text>
    </svg>
    <div className="g-value"><strong>{has?"−"+shown+" %":"—"}</strong><span>tiempo de ruta, estimado</span></div>
  </div>;
}

function Stepper({steps}){
  return <ol className="stepper" aria-label="Avance">{steps.map((s,i)=>
    <li key={s.label} data-n={i+1} className={s.state} aria-current={s.state==="now"?"step":undefined}>{s.label}</li>)}</ol>;
}
function routeSteps(status){
  const order=["PLANNED","ACTIVE","COMPLETED"], at=order.indexOf(status);
  return [{label:"Guardada",state:"done"},
    {label:"Planificada",state:at>0?"done":at===0?"now":""},
    {label:"En recorrido",state:at>1?"done":at===1?"now":""},
    {label:"Finalizada",state:at===2?"done":""}];
}
const Pill=({status})=><span className={"pill st-"+status}>{one[status]||status}</span>;
const BrandMark=({size=32})=><svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
  <rect width="32" height="32" rx="8" fill="var(--accent)"/>
  <path d="M9 23c0-7 14-5 14-12" stroke="#17212B" strokeWidth="3" fill="none" strokeLinecap="round" strokeDasharray="2 5"/>
  <circle cx="9" cy="23" r="3.4" fill="#17212B"/><rect x="19.6" y="7.6" width="6.8" height="6.8" rx="1.6" fill="#17212B"/>
</svg>;

/* ---------- mapa ---------- */
const textNode=t=>{const d=document.createElement("div");d.textContent=t;return d;};
const pinIcon=(text,cls,drop)=>L.divIcon({className:"",html:`<span class="pin ${cls||""}${drop?" drop":""}">${text}</span>`,iconSize:[32,32],iconAnchor:[16,16],popupAnchor:[0,-16]});

const NO_STOPS=[];
function MapPanel({depot,stops=NO_STOPS,baseLine,optLine,optSolid,newPoint,gps,legend,caption,animKey,compact}){
  const ref=useRef(null), map=useRef(null), layers=useRef(null), animated=useRef(null);
  useEffect(()=>{
    if(!ref.current)return;
    const m=L.map(ref.current,{zoomControl:true}).setView(LIMA,12);
    const tile=cfg.tileUrl || "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
    L.tileLayer(tile,{maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(m);
    layers.current=L.layerGroup().addTo(m);map.current=m;
    const t=setTimeout(()=>m.invalidateSize(),120);
    return ()=>{clearTimeout(t);m.remove();map.current=null;layers.current=null;};
  },[]);
  useEffect(()=>{
    const m=map.current, group=layers.current;
    if(!m||!group)return;
    group.clearLayers();
    const fresh=Boolean(animKey)&&animated.current!==animKey&&!reducedMotion();
    const pts=[];
    if(depot&&inside(depot.lat,depot.lng))pts.push([depot.lat,depot.lng]);
    stops.forEach(s=>pts.push([s.lat,s.lng]));
    if(newPoint&&inside(newPoint.lat,newPoint.lng))pts.push([newPoint.lat,newPoint.lng]);
    if(gps)pts.push([gps.latitude,gps.longitude]);
    if(pts.length>1)m.fitBounds(L.latLngBounds(pts).pad(.22),{maxZoom:15,animate:false});
    else if(pts.length===1)m.setView(pts[0],14,{animate:false});
    if(baseLine?.length>1)L.polyline(baseLine,{color:"#64748B",weight:3,dashArray:"7 7",opacity:.9})
      .bindPopup(textNode("Orden de registro · conectores esquemáticos")).addTo(group);
    if(optLine?.length>1){
      const line=L.polyline(optLine,{color:"#E5A219",weight:optSolid?6:4,opacity:.95,dashArray:optSolid?null:"2 6",lineCap:"round",lineJoin:"round"})
        .bindPopup(textNode(optSolid?"Optimizada · trazado vial estimado":"Optimizada · conectores esquemáticos")).addTo(group);
      const el=line.getElement?.();
      if(fresh&&optSolid&&el?.getTotalLength){
        const len=el.getTotalLength();
        el.style.strokeDasharray=String(len);el.style.strokeDashoffset=String(len);
        el.getBoundingClientRect();
        el.style.transition="stroke-dashoffset 1.3s cubic-bezier(.45,0,.2,1)";el.style.strokeDashoffset="0";
        el.addEventListener("transitionend",()=>{el.style.strokeDasharray="";el.style.transition="";},{once:true});
      }
    }
    if(depot&&inside(depot.lat,depot.lng))L.marker([depot.lat,depot.lng],{icon:pinIcon("D","depot",fresh),zIndexOffset:500})
      .bindPopup(textNode(depot.label||"Centro de distribución")).addTo(group);
    stops.forEach((s,i)=>{
      const mk=L.marker([s.lat,s.lng],{icon:pinIcon(s.n??"",s.status||"",fresh)}).bindPopup(textNode((s.n?s.n+". ":"")+s.label)).addTo(group);
      if(fresh){const el=mk.getElement()?.firstChild;if(el)el.style.animationDelay=(300+i*90)+"ms";}
    });
    if(newPoint&&inside(newPoint.lat,newPoint.lng))L.marker([newPoint.lat,newPoint.lng],{icon:pinIcon("+","new",true),zIndexOffset:400})
      .bindPopup(textNode("Nuevo destino por confirmar: "+newPoint.label)).addTo(group);
    if(gps)L.marker([gps.latitude,gps.longitude],{icon:L.divIcon({className:"",html:`<span class="pin gps ${gps.status}"></span>`,iconSize:[20,20],iconAnchor:[10,10]}),zIndexOffset:900})
      .bindPopup(textNode("GPS "+gps.status+" · precisión "+Math.round(gps.accuracy_m)+" m")).addTo(group);
    if(fresh)animated.current=animKey;
  },[depot,stops,baseLine,optLine,optSolid,newPoint,gps,animKey]);
  return <div className={"mapWrap"+(compact?" compact":"")}>
    <div ref={ref} className="map"/>
    {legend&&<div className="map-legend" aria-label="Leyenda del mapa">{legend}</div>}
    {caption&&<span className="map-caption">{caption}</span>}
  </div>;
}
const LegendLines=({solid})=><><span><i className="swatch base"/>Orden de registro</span><span><i className="swatch"/>Optimizada · {solid?"vial estimada":"esquemática"}</span></>;

/* ---------- tablero ---------- */
function Dashboard({orders,routes,coverage,refresh,busy,user,onPickOrderState,onOpenRoute}){
  const [state,setState]=useState("ALL");
  const scope=filterRoutes(routes,state), k=summarizeOperations(orders,scope), all=summarizeOperations(orders,routes);
  const indicators=projectRouteIndicators(scope).slice(0,8);
  const orderStates=["PENDING","ASSIGNED","IN_TRANSIT","DELIVERED","FAILED"];
  const ratio=n=>k.orderCount?((100*n/k.orderCount).toFixed(2)+"%"):"0%";
  const [grown,setGrown]=useState(false);
  useEffect(()=>{const t=requestAnimationFrame(()=>setGrown(true));return ()=>cancelAnimationFrame(t);},[]);
  const nOrders=useCountUp(k.orderCount), nRoutes=useCountUp(k.routeCount), rate=useCountUp(k.deliveryRate,1);
  const maxBase=Math.max(1,...indicators.map(i=>i.baselineSeconds||0));
  return <>
    <div className="grid-kpi">
      <div className="kpi"><span className="lbl">Pedidos</span><span className="val">{nOrders}</span><span className="sub">{k.ordersByState.PENDING} pendientes de planificar</span></div>
      <div className="kpi"><span className="lbl">Rutas</span><span className="val">{nRoutes}</span><span className="sub">{state==="ALL"?"Todas las consultadas":stateLabel[state]}</span></div>
      <div className="kpi"><span className="lbl">Efectividad de entrega</span><span className="val">{k.deliveryRate===null?"—":rate+" %"}</span><span className="sub">{k.delivered} entregados de {k.resolved} resueltos</span></div>
      <div className="kpi hl gauge-card"><span className="lbl">Mejora estimada</span><Gauge pct={k.estimatedImprovement}/><span className="sub">{k.estimatedRoutes} rutas · matriz vial, no observado</span></div>
    </div>
    <div className="grid2 even">
      <section className="card" aria-label="Pedidos por estado">
        <div className="card-head"><h2>Pedidos por estado</h2><span className="small">Clic en un estado para ver esos pedidos</span></div>
        <div className="stacked big" role="group" aria-label="Distribución de pedidos por estado">
          {orderStates.map(st=><button type="button" key={st} title={one[st]+": "+k.ordersByState[st]} aria-label={"Ver pedidos "+stateLabel[st]+": "+k.ordersByState[st]}
            onClick={()=>onPickOrderState(st)} style={{width:grown?ratio(k.ordersByState[st]):"0%",background:STATE_COLOR[st]}}/>)}
        </div>
        <div className="legend-rows">{orderStates.map(st=><button type="button" className="legend-row" key={st} onClick={()=>onPickOrderState(st)}>
          <span><i style={{background:STATE_COLOR[st]}}/>{stateLabel[st]}</span>
          <span className="track"><span style={{width:grown?ratio(k.ordersByState[st]):"0%",background:STATE_COLOR[st]}}/></span>
          <b>{k.ordersByState[st]}</b>
        </button>)}</div>
      </section>
      <section className="card" aria-label="Rutas por estado">
        <div className="card-head"><h2>Rutas</h2><span className="small">Filtra el tablero</span></div>
        <Segmented label="Filtrar rutas del tablero" value={state} onChange={setState}
          options={ROUTE_STATES.map(st=>({value:st,label:stateLabel[st],count:st==="ALL"?all.routeCount:all.routesByState[st],color:st==="ALL"?null:STATE_COLOR[st]}))}/>
        <div className="route-counts">{["PLANNED","ACTIVE","COMPLETED","CANCELLED"].map(st=><div key={st} className={state===st?"on":""}>
          <span>{stateLabel[st]}</span><strong>{k.routesByState[st]}</strong></div>)}</div>
        <p className="small">{k.resolved} pedidos resueltos · {k.delivered} entregados · {k.failed} no entregados.</p>
      </section>
    </div>
    <section className="card" aria-label="Indicadores de rutas US-011">
      <div className="card-head"><div><h2>Rendimiento de las rutas</h2>
        <p className="small">Tiempo y distancia para el mismo conjunto de paradas. Son estimaciones de matriz vial, no desplazamientos observados.</p></div>
        <span className="estimate">{indicators.length} de {scope.length} rutas</span></div>
      {indicators.length?<div className="tbl-wrap"><table className="tbl-anim">
        <thead><tr><th>Ruta</th><th>Estado</th><th>Paradas</th><th>Orden de registro vs. optimizada</th><th>Mejora tiempo</th><th>Distancia</th><th>Mejora distancia</th><th>Origen</th></tr></thead>
        <tbody key={state}>{indicators.map((item,i)=><tr key={item.id} className="clickable" style={{"--i":i}} onClick={()=>onOpenRoute(item.id)} title="Abrir ruta">
          <td><span className="mono">{short(item.id)}</span></td>
          <td><Pill status={item.status}/></td>
          <td className="num">{item.stopCount}</td>
          <td style={{minWidth:220}}>{item.baselineSeconds===null?"Sin dato":<div className="duo-bars">
            <div><i style={{width:(100*item.baselineSeconds/maxBase)+"%"}}/><span>{mins(item.baselineSeconds)}</span></div>
            <div className="opt"><i style={{width:(100*item.optimizedSeconds/maxBase)+"%"}}/><span>{mins(item.optimizedSeconds)}</span></div>
          </div>}</td>
          <td className="num gainc">{item.timeImprovement===null?"—":"−"+item.timeImprovement.toFixed(2)+" %"}</td>
          <td className="num">{item.baselineMeters===null?"Sin dato":`${km(item.baselineMeters)} → ${km(item.optimizedMeters)}`}</td>
          <td className="num gainc">{item.distanceImprovement===null?"—":"−"+item.distanceImprovement.toFixed(2)+" %"}</td>
          <td><span className="estimate">ESTIMADO</span></td>
        </tr>)}</tbody></table></div>
      :<p className="empty">Aún no hay rutas consultadas para este filtro. Actualiza el tablero para ver las métricas disponibles.</p>}
      <p className="fineprint">No se dispone aquí de tiempos observados ni de medición de puntualidad. No se calcula semáforo y los porcentajes no prueban ahorro real.
        {coverage.ordersTruncated||coverage.routesTruncated?" Atención: datos parciales por límite de páginas.":" Vista calculada sobre todas las páginas recuperadas."}</p>
    </section>
    <div className="actions"><button className="btn" disabled={!user||busy} onClick={refresh}>{busy?"Actualizando…":"Actualizar tablero"}</button></div>
  </>;
}


/* Performance computed strictly from route ownership and linked order statuses.
 * Synthetic records are not evidence of observed driver efficiency. */
function DriverPerformance({orders,routes,coverage,onOpenRoute,directory=[],directoryPartial=false}) {
  const [selected,setSelected]=useState("ALL");
  const [query,setQuery]=useState("");
  const [statusFilter,setStatusFilter]=useState("ALL");
  const [rankingMode,setRankingMode]=useState("effectiveness");
  const [compareA,setCompareA]=useState("");
  const [compareB,setCompareB]=useState("");
  const data=summarizeDrivers(orders,routes);
  // Directory names are optional; ranking population always comes from routes.
  const names=new Map(directory.filter(d=>d.uid).map(d=>[d.uid,d.display_name||d.name||""]));
  const label=uid=>names.get(uid)||"Repartidor "+short(uid);
  const totals=summarizeDriverTotals(data);
  const partial=coverage.ordersTruncated||coverage.routesTruncated||data.some(d=>d.unavailableOrders>0);
  const ranked=partial?[]:rankDrivers(data,rankingMode);
  const rankLabels={effectiveness:"Mayor efectividad",delivered:"Más entregas",perRoute:"Entregas por ruta",completedRoutes:"Rutas finalizadas"};
  const rankValue=d=>rankingMode==="effectiveness"?d.effectiveness?.toFixed(1)+" %":
    rankingMode==="delivered"?d.delivered:rankingMode==="perRoute"?d.deliveriesPerCompletedRoute?.toFixed(2):d.completedRoutes;
  const selectedA=data.find(d=>d.driverId===(compareA||data[0]?.driverId));
  const selectedB=data.find(d=>d.driverId===(compareB||data.find(x=>x.driverId!==selectedA?.driverId)?.driverId));
  const shown=selected==="ALL"?data:data.filter(d=>d.driverId===selected);
  const records=shown.flatMap(d=>d.orderRows.map(o=>({...o,driverId:d.driverId})))
    .filter(o=>(statusFilter==="ALL"||o.status===statusFilter)
      &&(!query||[o.id,o.routeId,o.address,label(o.driverId)].some(x=>String(x).toLocaleLowerCase("es-PE").includes(query.toLocaleLowerCase("es-PE")))));
  return <section className="card" aria-label="Rendimiento de repartidores">
    <div className="card-head"><div><h2>Desempeño por repartidor</h2>
      <p className="small">Pedidos vinculados por ruta al conductor. Efectividad = entregados / (entregados + fallidos). El período filtra por fecha de creación de ruta.</p></div>
      <span className="estimate">{data.length} repartidores con rutas</span></div>
    {(partial||directoryPartial)&&<p className="alert bad" role="status">{partial?"Datos incompletos: consulta paginada parcial o pedidos no recuperados. Los indicadores por conductor son provisionales.":"Directorio parcial: algunos nombres de repartidores pueden aparecer por identificador. Los indicadores de rutas y pedidos no se ven afectados."}</p>}

    <div className="grid-kpi">
      <div className="kpi"><span className="lbl">Repartidores con rutas</span><span className="val">{totals.drivers}</span><span className="sub">Todos los vinculados al período</span></div>
      <div className="kpi"><span className="lbl">Pedidos entregados</span><span className="val">{totals.delivered}</span><span className="sub">{totals.failed} fallidos</span></div>
      <div className="kpi"><span className="lbl">Efectividad de flota</span><span className="val">{partial?"—":totals.effectiveness===null?"—":totals.effectiveness.toFixed(1)+" %"}</span><span className="sub">{totals.resolved} pedidos resueltos</span></div>
      <div className="kpi"><span className="lbl">Rutas finalizadas</span><span className="val">{totals.completedRoutes}</span><span className="sub">De {totals.routes} rutas asignadas</span></div>
    </div>
    <section aria-label="Top 10 de repartidores">
      <div className="card-head"><div><h3>Top 10 de repartidores</h3>
        <p className="small">Clasificación por indicador y por período. Selecciona un repartidor para filtrar sus pedidos.</p></div></div>
      <div className="period-controls">
        <label>Indicador <select aria-label="Indicador del Top 10" value={rankingMode} onChange={e=>setRankingMode(e.target.value)}>
          {Object.entries(rankLabels).map(([id,name])=><option value={id} key={id}>{name}</option>)}
        </select></label>
      </div>
      <div className="grid2 even">
        <div className="card" style={{padding:14}}>
          <div className="card-head"><h3>{rankLabels[rankingMode]}</h3><span className="estimate">{ranked.length} clasificados</span></div>
          {ranked.map((d,i)=><button type="button" key={d.driverId} className="legend-row" onClick={()=>setSelected(d.driverId)}>
            <span><b className="mono">{String(i+1).padStart(2,"0")}</b> {label(d.driverId)}</span>
            <span className="track"><span style={{width:(rankingMode==="effectiveness"?(d.effectiveness||0):100*((rankingMode==="delivered"?d.delivered:rankingMode==="perRoute"?d.deliveriesPerCompletedRoute:d.completedRoutes)||0)/Math.max(1,...ranked.map(x=>rankingMode==="delivered"?x.delivered:rankingMode==="perRoute"?x.deliveriesPerCompletedRoute:x.completedRoutes)))+"%",background:"var(--accent)"}}/></span>
            <b>{rankValue(d)}</b>
          </button>)}
          {!ranked.length&&<p className="empty">{partial?"Ranking no disponible hasta completar la cobertura de datos.":"Sin suficientes datos para clasificar repartidores."}</p>}
          <p className="fineprint">{rankingMode==="effectiveness"?"Ranking solo con "+MIN_RESOLVED_FOR_RANKING+" o más pedidos resueltos.": "Ranking por volumen; consulta también efectividad y número de pedidos para interpretarlo."}</p>
        </div>
        <div className="card" style={{padding:14}}>
          <div className="card-head"><h3>Comparar dos repartidores</h3></div>
          <div className="period-controls">
            <label>Repartidor A <select aria-label="Conductor A" value={selectedA?.driverId||""} onChange={e=>{setCompareA(e.target.value);if(e.target.value===selectedB?.driverId)setCompareB("");}}>
              {data.map(d=><option key={d.driverId} value={d.driverId}>{label(d.driverId)}</option>)}
            </select></label>
            <label>Repartidor B <select aria-label="Conductor B" value={selectedB?.driverId||""} onChange={e=>setCompareB(e.target.value)}>
              {data.filter(d=>d.driverId!==selectedA?.driverId).map(d=><option key={d.driverId} value={d.driverId}>{label(d.driverId)}</option>)}
            </select></label>
          </div>
          {[selectedA,selectedB].filter(Boolean).map(d=><div key={d.driverId} className="legend-row">
            <span>{label(d.driverId)}</span>
            <span className="track"><span style={{width:(d.effectiveness||0)+"%",background:"var(--accent)"}}/></span>
            <b>{partial?"—":d.effectiveness===null?"—":d.effectiveness.toFixed(1)+" %"}</b>
          </div>)}
          <p className="fineprint">{partial||!selectedA||!selectedB||selectedA.effectiveness===null||selectedB.effectiveness===null?
          "La comparación requiere dos conductores con pedidos resueltos y cobertura completa.":
          "Diferencia de efectividad (A − B): "+(selectedA.effectiveness-selectedB.effectiveness).toFixed(1)+" puntos porcentuales."}</p>
        </div>
      </div>
    </section>
    <div className="card-head"><h3>Todos los repartidores</h3><span className="small">La tabla no se limita al Top 10</span></div>
    <div className="tbl-wrap"><table className="tbl-anim">
      <thead><tr><th>Repartidor</th><th>Rutas</th><th>Finalizadas</th><th>Pedidos vinculados</th><th>Entregados</th><th>Fallidos</th><th>Pendientes</th><th>Efectividad</th><th>Entregas / ruta finalizada</th><th>Mejora de planificación</th></tr></thead>
      <tbody>{shown.map(d=><tr key={d.driverId}>
        <td><button type="button" className="btn ghost sm" onClick={()=>setSelected(d.driverId)}>{label(d.driverId)}</button></td>
        <td className="num">{d.routes}</td><td className="num">{d.completedRoutes}</td>
        <td className="num">{d.assignedOrders}</td><td className="num">{d.delivered}</td>
        <td className="num">{d.failed}</td>
        <td className="num">{d.inTransit+d.unresolved+d.unavailableOrders}</td>
        <td className="num">{partial?"Parcial":d.effectiveness===null?"—":d.effectiveness.toFixed(1)+" %"}</td>
        <td className="num">{partial?"Parcial":d.deliveriesPerCompletedRoute===null?"—":d.deliveriesPerCompletedRoute.toFixed(1)}</td>
        <td className="num">{d.estimatedRouteImprovement===null?"—":"−"+d.estimatedRouteImprovement.toFixed(1)+" %"} <span className="estimate">estimado</span></td>
      </tr>)}</tbody>
    </table></div>
    {!data.length&&<p className="empty">No hay rutas asignadas a repartidores en este período.</p>}
    <div className="card-head"><h2>Buscar pedidos por repartidor</h2><span className="small">{records.length} coincidencias de registros recuperados</span></div>
    <div className="period-controls">
      <label>Repartidor <select aria-label="Seleccionar repartidor" value={selected} onChange={e=>setSelected(e.target.value)}>
        <option value="ALL">Todos los repartidores</option>{data.map(d=><option key={d.driverId} value={d.driverId}>{label(d.driverId)}</option>)}
      </select></label>
      <label>Estado <select aria-label="Estado del pedido del repartidor" value={statusFilter} onChange={e=>setStatusFilter(e.target.value)}>
        <option value="ALL">Todos</option><option value="DELIVERED">Entregado</option>
        <option value="FAILED">No entregado</option><option value="IN_TRANSIT">En camino</option>
        <option value="ASSIGNED">Asignado</option><option value="PENDING">Pendiente</option>
      </select></label>
      <label>Buscar <input type="search" aria-label="Buscar pedido del repartidor" value={query} onChange={e=>setQuery(e.target.value)} placeholder="ID, dirección o ruta"/></label>
    </div>
    <div className="tbl-wrap tall"><table className="tbl-anim">
      <thead><tr><th>Pedido</th><th>Repartidor</th><th>Dirección</th><th>Estado</th><th>Ruta</th></tr></thead>
      <tbody>{records.map(o=><tr key={o.id}>
        <td className="mono">{short(o.id)}</td><td>{label(o.driverId)}</td>
        <td>{o.address}</td><td><Pill status={o.status}/></td>
        <td><button type="button" className="btn ghost sm mono" onClick={()=>onOpenRoute(o.routeId)}>{short(o.routeId)}</button></td>

      </tr>)}</tbody>
    </table></div>
    {!records.length&&<p className="empty">No hay pedidos que coincidan con los filtros.</p>}
    <p className="fineprint">Los estados de entrega reflejan registros del sistema; no miden velocidad, duración real ni puntualidad. La optimización de rutas es una estimación independiente. El período corresponde a creación de ruta, no a entrega.</p>
  </section>;
}

/* ---------- aplicación ---------- */
function App(){
  const [user,setUser]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(""),[orders,setOrders]=useState([]),[form,setForm]=useState(starting),[depot,setDepot]=useState({latitude:"-12.095",longitude:"-77.035"}),[preview,setPreview]=useState(null),[status,setStatus]=useState("Inicia sesión para consultar pedidos.");
  const [suggestions,setSuggestions]=useState([]),[searchState,setSearchState]=useState(""),[confirmed,setConfirmed]=useState(false),[searching,setSearching]=useState(false);
  const [savedRoutes,setSavedRoutes]=useState([]),[savedRoute,setSavedRoute]=useState(null);
  const [gpsPosition,setGpsPosition]=useState(null),[gpsNotice,setGpsNotice]=useState("");
  const [drivers,setDrivers]=useState([]),[selectedDriver,setSelectedDriver]=useState("");
  const [driverDirectory,setDriverDirectory]=useState([]),[directoryPartial,setDirectoryPartial]=useState(false);
  const [centerName,setCenterName]=useState("Centro de distribución");
  const [centerQuery,setCenterQuery]=useState(initialCenter.label),[centerChoice,setCenterChoice]=useState(initialCenter);
  const [centerSuggestions,setCenterSuggestions]=useState([]),[centerSearchState,setCenterSearchState]=useState(""),[centerSearching,setCenterSearching]=useState(false);
  const [centerConfirmed,setCenterConfirmed]=useState(true);
  const [centers,setCenters]=useState([]),[centerListPartial,setCenterListPartial]=useState(false);
  const [centerCode,setCenterCode]=useState(""),[editingCenter,setEditingCenter]=useState(null);
  const [currentCenterId,setCurrentCenterId]=useState(null),[centerMasterQuery,setCenterMasterQuery]=useState("");
  const [centerMasterNotice,setCenterMasterNotice]=useState("");
  const pendingSaveKey=useRef(null),pendingAssignmentKey=useRef(null);
  const [orderState,setOrderState]=useState("ALL"),[orderSearch,setOrderSearch]=useState("");
  const [routeListState,setRouteListState]=useState("ALL");
  const [routeDriverFilter,setRouteDriverFilter]=useState("ALL");
  const [routeAssignmentFilter,setRouteAssignmentFilter]=useState("ALL");
  const [routeSearch,setRouteSearch]=useState("");
  const [periodFrom,setPeriodFrom]=useState(""),[periodTo,setPeriodTo]=useState("");
  const [periodPreset,setPeriodPreset]=useState("ALL");
  const [trackingLink,setTrackingLink]=useState(null);
  const [trackingNotice,setTrackingNotice]=useState("");
  const [coverage,setCoverage]=useState({ordersTruncated:false,routesTruncated:false});
  const [view,setView]=useState("dashboard");
  const [theme,setTheme]=useState(()=>{try{return localStorage.getItem("sr-theme")||"";}catch{return "";}});
  useEffect(()=>{
    if(theme)document.documentElement.dataset.theme=theme;else delete document.documentElement.dataset.theme;
    try{theme?localStorage.setItem("sr-theme",theme):localStorage.removeItem("sr-theme");}catch{}
  },[theme]);
  const darkNow=theme?theme==="dark":Boolean(window.matchMedia?.("(prefers-color-scheme: dark)").matches);

  useEffect(()=>auth?onAuthStateChanged(auth,u=>{setUser(u);setPreview(null);setOrders([]);setSavedRoutes([]);setSavedRoute(null);setDrivers([]);setSelectedDriver("");setDriverDirectory([]);setDirectoryPartial(false);setCenters([]);setEditingCenter(null);setCurrentCenterId(null);setTrackingLink(null);setTrackingNotice("");pendingSaveKey.current=null;pendingAssignmentKey.current=null;setStatus(u?"Sesión iniciada. Consulta tus pedidos.":"Inicia sesión para consultar pedidos.");},e=>setError(e.code)):undefined,[]);
  useEffect(()=>{
    if(!user||form.latitude!==null||form.address_label.trim().length<3){
      setSuggestions([]);setSearchState("");setSearching(false);return;
    }
    let live=true;
    setSearching(true);setSearchState("Buscando direcciones…");
    const t=setTimeout(async()=>{
      try{
        const tkn=await user.getIdToken();
        const result=await api("/api/v1/geocoding/autocomplete?q="+encodeURIComponent(form.address_label.trim()),"GET",tkn);
        if(live){setSuggestions(result.items||[]);setSearchState(result.notice||(result.items?.length?"Selecciona una dirección de la lista.":"Sin resultados en el área piloto."));}
      }catch(e){if(live){setSuggestions([]);setSearchState("No se pudo buscar: "+e.message);}}
      finally{if(live)setSearching(false);}
    },500);
    return ()=>{live=false;clearTimeout(t);};
  },[form.address_label,form.latitude,user]);
  useEffect(()=>{
    if(!user||centerChoice||centerQuery.trim().length<3){
      setCenterSuggestions([]);setCenterSearchState("");setCenterSearching(false);return;
    }
    let active=true;setCenterSearching(true);setCenterSearchState("Buscando direcciones…");
    const timer=setTimeout(async()=>{
      try{
        const data=await api("/api/v1/geocoding/autocomplete?q="+encodeURIComponent(centerQuery.trim()),"GET",await user.getIdToken());
        if(active){setCenterSuggestions(data.items||[]);setCenterSearchState(data.notice||(data.items?.length?"Selecciona una ubicación.":"Sin coincidencias."));}
      }catch(e){if(active){setCenterSuggestions([]);setCenterSearchState("Error: "+e.message);}}
      finally{if(active)setCenterSearching(false);}
    },500);
    return ()=>{active=false;clearTimeout(timer);};
  },[user,centerQuery,centerChoice]);
  function selectCenter(c){
    if(!inside(c.latitude,c.longitude)){setError("Centro de distribución fuera del área del piloto");return;}
    setCenterChoice({label:c.label,latitude:c.latitude,longitude:c.longitude,precision:c.precision});
    setCurrentCenterId(null);
    setCenterQuery(c.label);setDepot({latitude:String(c.latitude),longitude:String(c.longitude)});
    setCenterConfirmed(c.precision==="precise");setCenterSuggestions([]);setCenterSearchState("");
    setPreview(null);setSavedRoute(null);pendingSaveKey.current=null;
    setStatus(c.precision==="precise"?"Centro de distribución seleccionado.":"Confirma la ubicación aproximada antes de optimizar.");
  }
  function chooseSavedCenter(center){
    if(!center.active)return;
    setCurrentCenterId(center.id);setEditingCenter(null);
    setCenterCode(center.code);setCenterName(center.name);setCenterQuery(center.address_label);
    setCenterChoice({label:center.address_label,latitude:center.geo.latitude,longitude:center.geo.longitude,precision:center.location_precision});
    setDepot({latitude:String(center.geo.latitude),longitude:String(center.geo.longitude)});
    setCenterConfirmed(true);setCenterSuggestions([]);setCenterSearchState("");
    setPreview(null);setSavedRoute(null);pendingSaveKey.current=null;
    setStatus("Sede "+center.code+" seleccionada como origen de futuras rutas.");
  }
  function beginCenterEdit(center){
    setEditingCenter(center);setCurrentCenterId(null);
    setCenterCode(center.code);setCenterName(center.name);
    setCenterQuery(center.address_label);
    setCenterChoice({label:center.address_label,latitude:center.geo.latitude,longitude:center.geo.longitude,precision:center.location_precision});
    setDepot({latitude:String(center.geo.latitude),longitude:String(center.geo.longitude)});
    setCenterConfirmed(true);setCenterSuggestions([]);setCenterSearchState("");
    setPreview(null);setSavedRoute(null);pendingSaveKey.current=null;
    setStatus("Editando sede "+center.code+". Guarda los cambios o cancela.");
  }
  function resetCenterEditor(){
    setEditingCenter(null);setCenterCode("");setCurrentCenterId(null);
    setCenterName("Centro de distribución");setCenterQuery("");setCenterChoice(null);
    setCenterConfirmed(false);setCenterSuggestions([]);setCenterSearchState("");
    setPreview(null);setSavedRoute(null);pendingSaveKey.current=null;
  }
  async function fetchCenters(tkn){
    return fetchPaged((limit,cursor)=>api("/api/v1/distribution-centers?limit="+limit+
      (cursor?"&cursor="+encodeURIComponent(cursor):""),"GET",tkn),{limit:50,maxPages:10});
  }
  useEffect(()=>{
    if(!user)return;
    let live=true;
    user.getIdToken().then(fetchCenters).then(result=>{
      if(live){setCenters(result.items);setCenterListPartial(result.truncated);}
    }).catch(e=>{if(live)setCenterMasterNotice("No se pudo cargar catálogo: "+e.message);});
    return ()=>{live=false;};
  },[user]);
  const refreshCenters=()=>run(async()=>{
    const result=await fetchCenters(await token());
    setCenters(result.items);setCenterListPartial(result.truncated);
    setCenterMasterNotice(result.items.length+" sedes recuperadas."+(result.truncated?" Lista parcial.":""));
  });
  const persistCenter=()=>run(async()=>{
    if(!distributionCenterReady(centerChoice,centerConfirmed,centerName,inside))
      throw new Error("Selecciona y confirma una dirección válida para guardar la sede.");
    if(!/^[A-Za-z0-9][A-Za-z0-9_-]{1,23}$/.test(centerCode.trim()))
      throw new Error("Código: de 2 a 24 letras, dígitos, guiones o guion bajo.");
    const payload={
      code:centerCode.trim().toUpperCase(),name:centerName.trim(),address_label:centerChoice.label,
      geo:distributionCenterPayload(centerChoice),location_precision:centerChoice.precision==="approximate"?"approximate":"precise",
      approximate_confirmed:centerConfirmed,
    };
    const wasEditing=Boolean(editingCenter);
    const tkn=await token();
    const saved=wasEditing
      ?await api("/api/v1/distribution-centers/"+encodeURIComponent(editingCenter.id),"PUT",tkn,{...payload,expected_version:editingCenter.version})
      :await api("/api/v1/distribution-centers","POST",tkn,payload);
    const refreshed=await fetchCenters(tkn);
    setCenters(refreshed.items);setCenterListPartial(refreshed.truncated);
    chooseSavedCenter(saved);
    setCenterMasterNotice("Sede "+saved.code+(wasEditing?" actualizada.":" creada.")+" Ya se puede elegir para planificar.");
  });
  const deactivateCenter=(center)=>run(async()=>{
    if(!window.confirm("¿Desactivar la sede "+center.name+"? Sus rutas guardadas no cambiarán."))return;
    const tkn=await token();
    await api("/api/v1/distribution-centers/"+encodeURIComponent(center.id),"DELETE",tkn,{expected_version:center.version});
    const fresh=await fetchCenters(tkn);setCenters(fresh.items);setCenterListPartial(fresh.truncated);
    if(currentCenterId===center.id||editingCenter?.id===center.id)resetCenterEditor();
    setCenterMasterNotice("Sede desactivada. No puede elegirse para nuevas rutas.");
  });
  function selectAddress(s){
    setForm({address_label:s.label,latitude:s.latitude,longitude:s.longitude,precision:s.precision});
    setSuggestions([]);setSearchState("");setConfirmed(s.precision==="precise");setPreview(null);pendingSaveKey.current=null;
  }
  async function run(fn){setBusy(true);setError("");try{await fn()}catch(e){setError(e.message)}finally{setBusy(false)}}
  async function token(){if(!auth?.currentUser) throw new Error("Inicia sesión primero");return auth.currentUser.getIdToken();}
  async function getAllOrders(tkn) {
    return fetchPaged((limit,cursor)=>api("/api/v1/orders?limit="+limit+(cursor?"&cursor="+encodeURIComponent(cursor):""),"GET",tkn),{limit:50,maxPages:100});
  }
  async function getAllRoutes(tkn) {
    return fetchPaged((limit,cursor)=>api("/api/v1/optimized-routes?limit="+limit+(cursor?"&cursor="+encodeURIComponent(cursor):""),"GET",tkn),{limit:20,maxPages:100});
  }
  async function getDriverDirectory(tkn) {
    return fetchPaged((limit,cursor)=>api("/api/v1/drivers/directory?limit="+limit+
      (cursor?"&cursor="+encodeURIComponent(cursor):""),"GET",tkn),{limit:20,maxPages:100});
  }
  const refreshExecutive=()=>run(async()=>{
    const tkn=await token();
    const [o,r,d]=await Promise.all([getAllOrders(tkn),getAllRoutes(tkn),getDriverDirectory(tkn)]);
    setOrders(o.items.map(x=>({...x,checked:false})));setSavedRoutes(r.items);
    setDriverDirectory(d.items);setDirectoryPartial(d.truncated);
    setCoverage({ordersTruncated:o.truncated,routesTruncated:r.truncated});
    setPreview(null);pendingSaveKey.current=null;
    setStatus("Centro de control actualizado: "+o.items.length+" pedidos y "+r.items.length+" rutas."+(o.truncated||r.truncated?" Consulta parcial.":""));
  });
  useEffect(()=>{
    if(!user)return;
    let live=true;
    (async()=>{
      try{
        const tkn=await user.getIdToken();
        const [o,r,d]=await Promise.all([getAllOrders(tkn),getAllRoutes(tkn),getDriverDirectory(tkn)]);
        if(!live)return;
        setDriverDirectory(d.items);setDirectoryPartial(d.truncated);
        setOrders(o.items.map(x=>({...x,checked:false})));
        setSavedRoutes(r.items);
        setCoverage({ordersTruncated:o.truncated,routesTruncated:r.truncated});
        setStatus("Centro de control conectado: "+o.items.length+" pedidos y "+r.items.length+" rutas recuperadas."+(o.truncated||r.truncated?" Vista parcial.":""));
      }catch(e){if(live)setError("No se pudo cargar el tablero: "+e.message);}
    })();
    return ()=>{live=false};
  },[user]);
  const load=()=>run(async()=>{const x=await getAllOrders(await token());setOrders(x.items.map(o=>({...o,checked:false})));setCoverage(old=>({...old,ordersTruncated:x.truncated}));setPreview(null);pendingSaveKey.current=null;setStatus(x.items.length+" pedidos recuperados de Firestore."+(x.truncated?" Consulta parcial.":""));});
  const create=()=>run(async()=>{
    if(form.latitude===null||form.longitude===null) throw new Error("Selecciona una dirección de las sugerencias antes de guardar");
    const lat=Number(form.latitude),lng=Number(form.longitude);
    if(!inside(lat,lng))throw new Error("ALERTA: destino fuera de la zona del piloto en Lima");
    if(form.precision!=="precise"&&!confirmed)throw new Error("ALERTA: ubicación aproximada; confirma el punto del mapa antes de guardar");
    await api("/api/v1/orders","POST",await token(),{address_label:form.address_label.trim(),geo:{latitude:lat,longitude:lng}});
    setForm(starting);setConfirmed(false);setSuggestions([]);
    const x=await getAllOrders(await token());
    setOrders(x.items.map(o=>({...o,checked:false})));setCoverage(old=>({...old,ordersTruncated:x.truncated}));setPreview(null);pendingSaveKey.current=null;setStatus("Pedido creado y consultado desde Firestore.");
  });
  const optimize=()=>run(async()=>{
    const picked=orders.filter(o=>o.checked);
    if(!picked.length||picked.length>10)throw new Error("Selecciona entre 1 y 10 pedidos");
    if(!currentCenterId||!distributionCenterReady(centerChoice,centerConfirmed,centerName,inside))throw new Error("Elige una sede activa del catálogo antes de optimizar");
    const p=await api("/api/v1/optimization/preview","POST",await token(),{
      depot:{id:"depot",...distributionCenterPayload(centerChoice)},
      stops:picked.map(o=>({id:o.id,latitude:o.geo.latitude,longitude:o.geo.longitude}))
    });
    setPreview(p);setSavedRoute(null);pendingSaveKey.current=crypto.randomUUID();setStatus("Secuencia optimizada con matriz vial. Resultado estimado, no observado.");
  });
  const refreshSaved=()=>run(async()=>{
    const x=await getAllRoutes(await token());
    setSavedRoutes(x.items);setCoverage(old=>({...old,routesTruncated:x.truncated}));
    setStatus(x.items.length+" rutas optimizadas recuperadas de Firestore."+(x.truncated?" Consulta parcial.":""));
  });
  async function showSavedRoute(id){
    const detail=await api("/api/v1/optimized-routes/"+encodeURIComponent(id),"GET",await token());
    setSavedRoute(detail);
    setGpsPosition(null);setGpsNotice("");
    setSelectedDriver("");
    pendingAssignmentKey.current=null;
    setPreview(null);
    setStatus("Ruta "+detail.id.slice(0,8)+" recuperada con "+detail.stops.length+" paradas en secuencia.");
  }
  const loadGps=()=>run(async()=>{
    if(!savedRoute||savedRoute.status!=="ACTIVE")throw new Error("GPS disponible solo en ruta ACTIVE");
    try {
      const gps=await api("/api/v1/routes/"+encodeURIComponent(savedRoute.id)+"/location","GET",await token());
      setGpsPosition(gps);
      setGpsNotice(gps.status==="STALE"?"Última posición caducada (>2 min).":"Última posición registrada (observada).");
    }catch(e){
      setGpsPosition(null);
      if(e.message.includes("404")){setGpsNotice("Aún no existe posición GPS para esta ruta.");return;}
      throw e;
    }
  });
  const loadDrivers=()=>run(async()=>{
    const candidates=await api("/api/v1/drivers?available=true&limit=20","GET",await token());
    setDrivers(candidates.items||[]);
    setSelectedDriver("");
    pendingAssignmentKey.current=null;
    setStatus((candidates.items||[]).length+" conductores disponibles encontrados.");
  });
  const assignDriver=()=>run(async()=>{
    if(!savedRoute||savedRoute.status!=="PLANNED"||savedRoute.driver_id)
      throw new Error("Selecciona una ruta PLANNED sin conductor");
    if(!selectedDriver||!drivers.some(d=>d.uid===selectedDriver))
      throw new Error("Selecciona un conductor disponible");
    if(!pendingAssignmentKey.current) pendingAssignmentKey.current=crypto.randomUUID();
    const id=savedRoute.id;
    const assigned=await api("/api/v1/optimized-routes/"+encodeURIComponent(id)+"/assign-driver",
      "POST",await token(),{
        driver_id:selectedDriver,
        expected_version:savedRoute.version,
        idempotency_key:pendingAssignmentKey.current,
      });
    const tkn=await token();
    const [detail,routes]=await Promise.all([
      api("/api/v1/optimized-routes/"+encodeURIComponent(id),"GET",tkn),
      getAllRoutes(tkn),
    ]);
    setSavedRoute(detail);
    setSavedRoutes(routes.items);setCoverage(old=>({...old,routesTruncated:routes.truncated}));
    setDrivers(old=>old.filter(d=>d.uid!==assigned.driver_id));
    setSelectedDriver("");
    pendingAssignmentKey.current=null;
    setStatus("Conductor asignado a la ruta "+id.slice(0,8)+". Sigue PLANNED hasta iniciar recorrido.");
  });
  const saveOptimized=()=>run(async()=>{
    if(!preview || !pendingSaveKey.current) throw new Error("Primero optimiza los pedidos");
    const picked=orders.filter(o=>o.checked);
    if(!picked.length || picked.length>10) throw new Error("Selecciona de 1 a 10 pedidos");
    if(!currentCenterId||!distributionCenterReady(centerChoice,centerConfirmed,centerName,inside)) throw new Error("Elige una sede activa del catálogo antes de guardar");
    const saved=await api("/api/v1/optimized-routes","POST",await token(),{
      depot:distributionCenterPayload(centerChoice),
      distribution_center_id:currentCenterId,
      order_ids:picked.map(o=>o.id),
      idempotency_key:pendingSaveKey.current,
    });
    setSavedRoute(saved);setPreview(null);pendingSaveKey.current=null;
    const tkn=await token();
    const [ordersResult,routesResult]=await Promise.all([
      getAllOrders(tkn),
      getAllRoutes(tkn),
    ]);
    setOrders(ordersResult.items.map(o=>({...o,checked:false})));
    setSavedRoutes(routesResult.items);setCoverage({ordersTruncated:ordersResult.truncated,routesTruncated:routesResult.truncated});
    setStatus("Ruta "+saved.id.slice(0,8)+" guardada en Firestore como PLANNED. Pedidos reservados.");
    setView("routes");
    try { await showSavedRoute(saved.id); }
    catch { setStatus("Ruta guardada; vuelve a seleccionarla en Rutas guardadas para ver el mapa."); }
  });
  const issueTrackingLink=order=>run(async()=>{
    // Operator Firebase identity is required at the gateway and API.
    setTrackingLink(null);setTrackingNotice("");
    if(!CUSTOMER_TRACKING_URL)throw new Error("La URL web del cliente no está configurada");
    const result=await api("/api/v1/orders/"+encodeURIComponent(order.id)+"/tracking-link","POST",await token());
    if(typeof result.token!=="string" || !/^[A-Za-z0-9_-]{32,256}$/.test(result.token))
      throw new Error("El servidor no devolvió un enlace válido");
    setTrackingLink({orderId:order.id, token:result.token, expiresAt:result.expires_at,
      url:CUSTOMER_TRACKING_URL+"/#/t/"+result.token});
    setTrackingNotice("Enlace generado solo para este pedido. Compártelo únicamente con su destinatario.");
  });
  const revokeTrackingLink=()=>run(async()=>{
    if(!trackingLink)return;
    await api("/api/v1/orders/tracking-link/revoke","POST",await token(),{token:trackingLink.token});
    setTrackingLink(null);setTrackingNotice("Enlace revocado. Ya no permite consultar el pedido.");
  });
  const copyTrackingLink=async()=>{
    if(!trackingLink)return;
    try{await navigator.clipboard.writeText(trackingLink.url);setTrackingNotice("Enlace copiado. Compártelo únicamente con el destinatario.");}
    catch{setTrackingNotice("Copia el enlace desde el campo de texto.");}
  };
  function toggleOrder(o,checked){
    if(busy||o.status!=="PENDING")return;
    setOrders(old=>old.map(x=>x.id===o.id?{...x,checked}:x));setPreview(null);pendingSaveKey.current=null;
  }
  const openRoute=id=>{setView("routes");run(()=>showSavedRoute(id));};
  const pickOrderState=st=>{setOrderState(st);setOrderSearch("");setView("orders");};

  const selected=orders.filter(o=>o.checked);
  const selectPeriodPreset=value=>{
    setPeriodPreset(value);
    if(value==="ALL"){setPeriodFrom("");setPeriodTo("");return;}
    if(value==="CUSTOM")return;
    const {from,to}=recentDaysPeriod(Number(value));
    setPeriodFrom(from);setPeriodTo(to);
  };
  const periodError=validatePeriod(periodFrom,periodTo);
  const periodOrders=filterByCreatedAt(orders,periodFrom,periodTo);
  const periodRoutes=filterByCreatedAt(savedRoutes,periodFrom,periodTo);
  const periodActive=Boolean(periodFrom||periodTo);
  const missingOrderDates=periodActive?orders.filter(o=>!limaWallTime(o.created_at)).length:0;
  const missingRouteDates=periodActive?savedRoutes.filter(r=>!limaWallTime(r.created_at)).length:0;
  const visibleOrders=filterOrders(periodOrders,orderState,orderSearch);
  const routeDriverNames=new Map(driverDirectory.filter(d=>d.uid).map(d=>[d.uid,d.display_name||d.name||""]));
  const routeDriverChoices=[...new Set(periodRoutes.map(r=>r.driver_id).filter(Boolean))].sort((a,b)=>
    String(routeDriverNames.get(a)||a).localeCompare(String(routeDriverNames.get(b)||b),"es-PE"));
  const visibleRoutes=filterRoutesByDriver(periodRoutes,{
    state:routeListState,assignment:routeAssignmentFilter,
    driverId:routeDriverFilter,query:routeSearch
  },driverDirectory);
  const orderById=useMemo(()=>Object.fromEntries(orders.map(o=>[o.id,o])),[orders]);
  const summary=summarizeOperations(periodOrders,periodRoutes);
  const activeCenters=centers.filter(c=>c.active);
  const centerReady=Boolean(currentCenterId)&&distributionCenterReady(centerChoice,centerConfirmed,centerName,inside);
  const depotPoint=useMemo(()=>({lat:Number(depot.latitude),lng:Number(depot.longitude),label:centerName.trim()||"Centro de distribución"}),[depot,centerName]);

  // Mapa del planificador: base en orden de registro y, si existe, la secuencia optimizada.
  const plannerMap=useMemo(()=>{
    const valid=selected.filter(o=>inside(o.geo.latitude,o.geo.longitude));
    const d=[depotPoint.lat,depotPoint.lng];
    const pos=Object.fromEntries(valid.map(o=>[o.id,[o.geo.latitude,o.geo.longitude]]));
    const seq=preview?Object.fromEntries(preview.ordered_order_ids.map((id,i)=>[id,i+1])):Object.fromEntries(valid.map((o,i)=>[o.id,i+1]));
    const stops=valid.map(o=>({lat:o.geo.latitude,lng:o.geo.longitude,label:o.address_label,n:seq[o.id]}));
    const baseLine=valid.length?[d,...valid.map(o=>pos[o.id]),d]:null;
    let optLine=null, optSolid=false;
    if(preview){
      if(preview.route_geometry?.length){optLine=preview.route_geometry.map(([lng,lat])=>[lat,lng]);optSolid=true;}
      else optLine=[d,...preview.ordered_order_ids.map(id=>pos[id]).filter(Boolean),d];
    }
    return {stops,baseLine,optLine,optSolid,animKey:preview?preview.matrix_fingerprint+preview.ordered_order_ids.join():null};
  },[selected.map(o=>o.id).join(),preview,depotPoint]);

  const routeMap=useMemo(()=>{
    if(!savedRoute)return null;
    const d=[savedRoute.depot.latitude,savedRoute.depot.longitude];
    const byId=Object.fromEntries((savedRoute.stops||[]).map(s=>[s.id,[s.geo.latitude,s.geo.longitude]]));
    const stops=(savedRoute.stops||[]).map(s=>({lat:s.geo.latitude,lng:s.geo.longitude,label:s.address_label,n:s.sequence,status:orderById[s.id]?.status}));
    const base=(savedRoute.baseline_order_ids||[]).map(id=>byId[id]).filter(Boolean);
    const solid=Boolean(savedRoute.route_geometry?.length);
    const optLine=solid?savedRoute.route_geometry.map(([lng,lat])=>[lat,lng]):(stops.length?[d,...stops.map(s=>[s.lat,s.lng]),d]:null);
    return {depot:{lat:d[0],lng:d[1],label:savedRoute.distribution_center_name||"Centro de distribución de la ruta"},stops,
      baseLine:base.length?[d,...base,d]:null,optLine,optSolid:solid,animKey:savedRoute.id};
  },[savedRoute,orderById]);

  const orderMapPoint=useMemo(()=>form.latitude===null?null:{lat:form.latitude,lng:form.longitude,label:form.address_label},[form]);

  const nav=[
    ["dashboard","Indicadores",null],
    ["orders","Pedidos",summary.ordersByState.PENDING||null],
    ["drivers","Repartidores",null],
    ["planner","Planificar ruta",selected.length||null],
    ["routes","Rutas guardadas",savedRoutes.length||null],
    ["centers","Sedes",activeCenters.length||null],
  ];
  const heads={
    dashboard:["Operación · Lima Metropolitana","Indicadores del piloto"],
    orders:["Operación · Lima Metropolitana","Pedidos"],
    drivers:["Operación · Lima Metropolitana","Desempeño de repartidores"],
    planner:["Planificación"+(currentCenterId?" · "+centerName:""),"Nueva ruta"],
    routes:savedRoute?["Rutas guardadas · "+(savedRoute.distribution_center_name||"sin sede"),"Ruta "+short(savedRoute.id)]:["Planificación","Rutas guardadas"],
    centers:["Configuración","Sedes de distribución"],
  };

  if(!user) return <div className="login">
    <section className="login-sign">
      <div className="brand"><BrandMark size={40}/><b>SmartRoute <span>AI</span></b></div>
      <div><h1>Rutas de última milla con menos vueltas.</h1>
        <p>Consola del operador para el piloto en Lima: registra pedidos, compara el orden de registro con la ruta optimizada y asigna conductores.</p></div>
      <svg className="login-road" viewBox="0 0 800 120" preserveAspectRatio="none" aria-hidden="true">
        <path d="M-20 90 C 200 20, 420 120, 820 40" stroke="var(--accent)" strokeWidth="6" fill="none" strokeLinecap="round"/>
      </svg>
    </section>
    <section className="login-box">
      <h2>Inicia sesión</h2>
      <p className="small">Usa la cuenta de Google habilitada con rol de operador. Los pedidos del piloto son sintéticos.</p>
      {!configured&&<div className="alert bad" role="alert"><div><b>Falta configuración.</b> El frontend aún no tiene configuración Firebase/gateway. Revisa las variables del servicio Cloud Run.</div></div>}
      {error&&<div className="alert bad" role="alert"><div>{error}</div></div>}
      <button className="btn gbtn block" onClick={()=>run(()=>signInWithPopup(auth,new GoogleAuthProvider()))} disabled={!configured||busy}>
        <svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.5 0 6.6 1.2 9 3.6l6.7-6.7C35.6 2.4 30.2 0 24 0 14.6 0 6.6 5.4 2.6 13.3l7.8 6C12.3 13.6 17.6 9.5 24 9.5z"/><path fill="#4285F4" d="M46.5 24.5c0-1.6-.1-3.1-.4-4.5H24v9h12.7c-.6 3-2.3 5.5-4.8 7.2l7.5 5.8c4.4-4 7.1-10 7.1-17.5z"/><path fill="#FBBC05" d="M10.4 28.7A14.5 14.5 0 0 1 9.5 24c0-1.6.3-3.2.9-4.7l-7.8-6A24 24 0 0 0 0 24c0 3.9.9 7.5 2.6 10.7l7.8-6z"/><path fill="#34A853" d="M24 48c6.5 0 11.9-2.1 15.9-5.8l-7.5-5.8c-2.1 1.4-4.9 2.3-8.4 2.3-6.4 0-11.7-4.1-13.6-9.8l-7.8 6C6.6 42.6 14.6 48 24 48z"/></svg>
        {busy?"Abriendo Google…":"Entrar con Google"}</button>
      <p className="fineprint">API v1 vía gateway privado · Cloud Run us-central1. Las cifras de ruta son estimaciones de matriz vial.</p>
    </section>
  </div>;

  return <div className="console">
    <aside className="side">
      <div className="brand"><BrandMark/><b>SmartRoute <span>AI</span></b></div>
      <div className="who"><b>{user.displayName||user.email}</b><span>{user.displayName?user.email:"Sesión Google"}</span></div>
      <nav aria-label="Secciones">{nav.map(([id,label,badge])=><button key={id} aria-current={view===id?"page":undefined}
        onClick={()=>{setView(id);if(id==="routes"&&view==="routes")setSavedRoute(null);}}>
        <span>{label}</span>{badge!==null&&<span className="badge">{badge}</span>}</button>)}</nav>
      <div className="foot">
        <button className="btn" onClick={()=>setTheme(darkNow?"light":"dark")}>{darkNow?"Usar tema claro":"Usar tema oscuro"}</button>
        <button className="btn" onClick={()=>run(()=>signOut(auth))}>Cerrar sesión</button>
        <span>API v1 vía gateway privado · Cloud Run us-central1</span>
      </div>
    </aside>

    <main className="work">
      <div className="work-head">
        <div><div className="crumbs">{heads[view][0]}</div><h1>{heads[view][1]}</h1></div>
        <div className="head-tools">
          {view==="planner"&&<Stepper steps={[
            {label:"Sede",state:currentCenterId?"done":"now"},
            {label:"Paradas",state:selected.length>=1&&selected.length<=10?"done":currentCenterId?"now":""},
            {label:"Optimizar",state:preview?"done":selected.length?"now":""},
            {label:"Guardar",state:preview?"now":""}]}/>}
          {view==="routes"&&savedRoute&&(savedRoute.status==="CANCELLED"?<Pill status="CANCELLED"/>:<Stepper steps={routeSteps(savedRoute.status)}/>)}
          <span className="origin">Datos sintéticos</span>
        </div>
      </div>
      {error&&<div className="alert bad" role="alert"><div><b>No se completó la acción.</b> {error}</div></div>}
      <p className="statusline" role="status">{status}</p>

      {["dashboard","orders","routes","drivers"].includes(view)&&<section className="card period-filter" aria-label="Filtrar por fecha y hora de registro">
        <div className="card-head"><h2>Fecha y hora</h2><span className="small">Registro de pedido / creación de ruta · hora de Lima (UTC−5)</span></div>
        <div className="period-controls">
          <label>Período
            <select aria-label="Período rápido" value={periodPreset} onChange={e=>selectPeriodPreset(e.target.value)}>
              <option value="ALL">Todas las fechas</option>
              <option value="7">Últimos 7 días</option>
              <option value="15">Últimos 15 días</option>
              <option value="30">Últimos 30 días</option>
              <option value="90">Últimos 90 días</option>
              <option value="CUSTOM">Personalizado</option>
            </select>
          </label>
          <label>Desde <input type="datetime-local" aria-label="Desde (hora Lima)" value={periodFrom} onChange={e=>{setPeriodFrom(e.target.value);setPeriodPreset("CUSTOM");}}/></label>
          <label>Hasta <input type="datetime-local" aria-label="Hasta (hora Lima)" value={periodTo} onChange={e=>{setPeriodTo(e.target.value);setPeriodPreset("CUSTOM");}}/></label>
          <button type="button" className="btn sm" onClick={()=>selectPeriodPreset("ALL")} disabled={!periodActive}>Limpiar</button>
        </div>
        {periodError&&<p className="alert bad" role="alert">{periodError}</p>}
        {periodActive&&!periodError&&<p className="fineprint" role="status">Período aplicado: {periodOrders.length} pedidos y {periodRoutes.length} rutas de los registros recuperados. {(coverage.ordersTruncated||coverage.routesTruncated)?"ADVERTENCIA: consulta paginada parcial; el filtro no garantiza cobertura histórica completa. ":""}{(missingOrderDates||missingRouteDates)?`${missingOrderDates} pedidos y ${missingRouteDates} rutas sin fecha válida, excluidos. `:""}No se filtra por hora de entrega ni hora programada.</p>}
      </section>}

      {view==="dashboard"&&<Dashboard orders={periodOrders} routes={periodRoutes} coverage={coverage} refresh={refreshExecutive} busy={busy} user={user}
        onPickOrderState={pickOrderState} onOpenRoute={openRoute}/>}

      {view==="drivers"&&<DriverPerformance orders={orders} routes={periodRoutes} coverage={coverage} onOpenRoute={openRoute} directory={driverDirectory} directoryPartial={directoryPartial}/>}

      {view==="orders"&&<div className="grid2 wide">
        <section className="card" aria-label="Pedidos">
          <div className="card-head"><h2>Pedidos en Firestore</h2><button className="btn sm" onClick={load} disabled={busy}>Actualizar</button></div>
          <Segmented label="Filtrar pedidos por estado" value={orderState} onChange={setOrderState}
            options={ORDER_STATES.map(st=>({value:st,label:stateLabel[st],count:st==="ALL"?periodOrders.length:summary.ordersByState[st],color:st==="ALL"?null:STATE_COLOR[st]}))}/>
          <div className="searchbar">
            <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" strokeWidth="2"/><path d="m20 20-4-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/></svg>
            <input type="search" aria-label="Buscar pedidos" placeholder="Buscar por dirección, código de pedido o ruta" value={orderSearch} onChange={e=>setOrderSearch(e.target.value)}/>
            <span className="count" role="status"><b>{visibleOrders.length}</b> de {periodOrders.length}{coverage.ordersTruncated?" · parcial":""}</span>
          </div>
          {visibleOrders.length?<div className="tbl-wrap tall"><table className="tbl-anim">
            <thead><tr><th><span className="sr-only">Seleccionar</span></th><th>Pedido</th><th>Dirección</th><th>Estado</th><th>Ruta</th><th>Registro</th><th><span className="sr-only">Acciones</span></th></tr></thead>
            <tbody key={orderState+"|"+orderSearch+"|"+periodFrom+"|"+periodTo}>{visibleOrders.map((o,i)=><tr key={o.id} style={{"--i":Math.min(i,14)}}
              className={(o.checked?"selected ":"")+(o.status==="PENDING"?"clickable":"")} onClick={e=>{if(e.target.closest("button,input"))return;toggleOrder(o,!o.checked);}}>
              <td><input type="checkbox" aria-label={"Seleccionar pedido "+short(o.id)} checked={o.checked} disabled={busy||o.status!=="PENDING"} onChange={e=>toggleOrder(o,e.target.checked)}/></td>
              <td><span className="mono">{short(o.id)}</span></td>
              <td><span className="addr">{o.address_label}</span></td>
              <td><Pill status={o.status}/></td>
              <td>{o.route_id?<button className="btn ghost sm mono" onClick={()=>openRoute(o.route_id)}>{short(o.route_id)}</button>:"—"}</td>
              <td className="num">{when(o.created_at)}</td>
              <td><button type="button" className="btn sm" disabled={busy||!CUSTOMER_TRACKING_URL} onClick={()=>issueTrackingLink(o)} title="Solo pedidos sintéticos; requiere habilitación de US-016 en API y gateway">Crear enlace</button></td>
            </tr>)}</tbody></table></div>
          :<p className="empty">{periodOrders.length?"No hay pedidos con este filtro.":"No hay pedidos en el período seleccionado o no se han cargado registros. Pulsa Actualizar."}</p>}
          <div className="actions"><span className="small">{selected.length} seleccionados para planificar</span>
            <button className="btn primary sm" disabled={!selected.length} onClick={()=>setView("planner")}>Planificar con {selected.length||"los"} seleccionados</button></div>
        </section>
        <div className="col sticky">
          {(trackingNotice||trackingLink)&&<section className="share" aria-label="Enlace temporal de seguimiento">
            {trackingLink&&<><strong>Seguimiento · pedido {short(trackingLink.orderId)}</strong>
              <p className="small">Enlace privado temporal. Caduca: {trackingLink.expiresAt?new Date(trackingLink.expiresAt).toLocaleString("es-PE"):"según el servidor"}.</p>
              <input type="text" aria-label="Enlace de seguimiento del destinatario" readOnly value={trackingLink.url} onFocus={e=>e.target.select()}/>
              <div className="actions"><button type="button" className="btn sm primary" disabled={busy} onClick={copyTrackingLink}>Copiar enlace</button>
                <button type="button" className="btn sm danger" disabled={busy} onClick={revokeTrackingLink}>Revocar enlace</button></div></>}
            {trackingNotice&&<p className="small" role="status">{trackingNotice}</p>}
            {trackingLink&&<p className="fineprint">Permite consultar el estado del pedido sin iniciar sesión. No lo publiques.</p>}
          </section>}
          <section className="card">
            <h2>Nuevo pedido</h2>
            <form onSubmit={e=>{e.preventDefault();create()}} className="form">
              <div className="field"><label htmlFor="address-search">Dirección de entrega</label>
                <input id="address-search" required minLength={3} maxLength={120} autoComplete="off" value={form.address_label}
                  onChange={e=>{setForm({address_label:e.target.value,latitude:null,longitude:null,precision:null});setConfirmed(false);setSuggestions([]);}}
                  placeholder="Ej. Av. Arequipa 1200, Lima" role="combobox" aria-autocomplete="list" aria-expanded={suggestions.length>0} aria-controls="address-options"/>
                <span className="hint">Escribe al menos 3 letras y elige una sugerencia (búsqueda limitada a Lima).</span></div>
              {searching&&<span className="small">Buscando…</span>}
              {suggestions.length>0&&<div id="address-options" className="suggestions" role="listbox" aria-label="Direcciones encontradas">
                {suggestions.map(s=><button type="button" role="option" aria-selected="false" key={s.id} className="suggestion" onClick={()=>selectAddress(s)}>
                  <span>{s.label}</span><small>{s.precision==="precise"?"Número identificado":"Ubicación aproximada"}</small></button>)}
              </div>}
              {!form.precision&&searchState&&!searching&&<p className="small" role="status">{searchState}</p>}
              {form.latitude!==null&&<div className={"location "+(form.precision==="precise"?"ok":"warn")} role="status">
                <strong>{form.precision==="precise"?"Dirección seleccionada":"Ubicación aproximada"}</strong>
                <span className="mono">{form.latitude.toFixed(5)}, {form.longitude.toFixed(5)}</span>
                {form.precision!=="precise"&&<label className="check"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)}/>Confirmo que el punto es válido para la entrega ficticia</label>}
              </div>}
              <MapPanel compact depot={currentCenterId?depotPoint:null} newPoint={orderMapPoint} caption={orderMapPoint?"Punto por confirmar":"Elige una sugerencia para fijar el punto"}/>
              <button className="btn primary" type="submit" disabled={busy||form.latitude===null||(form.precision!=="precise"&&!confirmed)}>Registrar pedido</button>
            </form>
          </section>
        </div>
      </div>}

      {view==="planner"&&<div className="grid2">
        <div className="col">
          <MapPanel depot={depotPoint} stops={plannerMap.stops} baseLine={plannerMap.baseLine} optLine={plannerMap.optLine} optSolid={plannerMap.optSolid} animKey={plannerMap.animKey}
            legend={preview?<LegendLines solid={plannerMap.optSolid}/>:null}
            caption={preview?"Comparación base vs. optimizada · ambas secuencias estimadas":"Orden de registro · conectores esquemáticos"}/>
          {preview?<>
            <div className="compare">
              <div className="metric"><span className="lbl"><i className="swatch base"/>Orden de registro</span><span className="val">{hm(preview.baseline_seconds)}</span><span className="sub">{km(preview.baseline_meters)} · {preview.baseline_seconds} s exactos</span></div>
              <div className="metric hl"><span className="lbl"><i className="swatch"/>Optimizado (OR-Tools)</span><span className="val">{hm(preview.optimized_seconds)}</span><span className="sub">{km(preview.optimized_meters)} · {preview.optimized_seconds} s exactos</span></div>
            </div>
            <div className="gain"><strong>−{preview.improvement_pct.toFixed(2)} %</strong><span>Mejora estimada de tiempo, calculada con segundos exactos sobre la misma matriz. No es un tiempo observado.</span></div>
            <p className="fineprint">Fuente: {preview.matrix_provider} · huella <span className="mono">{preview.matrix_fingerprint.slice(0,12)}…</span>{preview.warnings?.length?" · "+preview.warnings.join(". "):""}. Al guardar, el servidor vuelve a calcular y valida los pedidos; las métricas guardadas pueden diferir de la previsualización.</p>
          </>:<p className="empty">Elige una sede y entre 1 y 10 pedidos pendientes, luego optimiza para comparar recorridos. No se genera ninguna cifra sin datos de la matriz vial.</p>}
          <div className="actions">
            <button className="btn primary" disabled={busy||selected.length<1||selected.length>10||!centerReady} onClick={optimize}>{busy?"Procesando…":preview?"Volver a optimizar":"Optimizar con OR-Tools"}</button>
            {preview&&<button className="btn" disabled={busy||!centerReady} onClick={saveOptimized}>Guardar ruta optimizada</button>}
          </div>
          <p className="fineprint">Matrices obtenidas desde openrouteservice en el backend. La previsualización no reserva pedidos; al guardar se crea una ruta PLANNED.</p>
        </div>
        <div className="col sticky">
          <section className="card">
            <div className="field"><label htmlFor="planner-center">Sede de salida y retorno</label>
              <select id="planner-center" value={currentCenterId||""} disabled={busy} onChange={e=>{const c=activeCenters.find(x=>x.id===e.target.value);if(c)chooseSavedCenter(c);}}>
                <option value="">{activeCenters.length?"Elige una sede activa":"No hay sedes activas"}</option>
                {activeCenters.map(c=><option key={c.id} value={c.id}>{c.code} · {c.name}</option>)}
              </select>
              <span className="hint">{currentCenterId?centerChoice?.label:<>Un vehículo, sale y vuelve a la sede. <button type="button" className="btn ghost sm" onClick={()=>setView("centers")}>Gestionar sedes</button></>}</span></div>
          </section>
          <section className="card">
            <div className="card-head"><h2>{preview?"Paradas (orden optimizado)":"Pedidos pendientes"}</h2>
              <span className="small">{preview?preview.ordered_order_ids.length+" paradas":selected.length+" de 10"}</span></div>
            {preview?<>
              <ol className="stoplist stops-scroll">
                <li className="stop depot"><span className="seq">D</span><div><div className="addr">{centerName}</div><div className="meta">Salida</div></div></li>
                {preview.ordered_order_ids.map((id,i)=>{const o=orderById[id];return <li className="stop" key={id}><span className="seq">{i+1}</span>
                  <div><div className="addr">{o?.address_label||id}</div><div className="meta">Registrado {when(o?.created_at)}</div></div><span className="mono small">{short(id)}</span></li>;})}
                <li className="stop depot"><span className="seq">D</span><div><div className="addr">{centerName}</div><div className="meta">Retorno</div></div></li>
              </ol>
              <button className="btn ghost" onClick={()=>{setPreview(null);pendingSaveKey.current=null;}}>Cambiar la selección</button>
            </>:(()=>{const pend=orders.filter(o=>o.status==="PENDING");const order=Object.fromEntries(selected.map((o,i)=>[o.id,i+1]));
              return pend.length?<ul className="stoplist stops-scroll">{pend.map(o=>{const on=Boolean(o.checked), full=!on&&selected.length>=10;
                return <li key={o.id}><label className={"stop pick"+(on?" on":"")+(full?" disabled":"")}>
                  <input type="checkbox" className="sr-only" checked={on} disabled={busy||full} onChange={e=>toggleOrder(o,e.target.checked)}/>
                  <span className="seq">{on?order[o.id]:""}</span>
                  <div><div className="addr">{o.address_label}</div><div className="meta">Registrado {when(o.created_at)}</div></div><span className="mono small">{short(o.id)}</span></label></li>;})}</ul>
              :<p className="empty">No hay pedidos pendientes. Regístralos en Pedidos.</p>;})()}
          </section>
        </div>
      </div>}

      {view==="routes"&&!savedRoute&&<section className="card">
        <div className="card-head"><h2>Rutas optimizadas</h2><button className="btn sm" disabled={busy} onClick={refreshSaved}>Actualizar rutas</button></div>
        <Segmented label="Filtrar rutas por estado" value={routeListState} onChange={setRouteListState}
          options={ROUTE_STATES.map(st=>({value:st,label:stateLabel[st],count:st==="ALL"?periodRoutes.length:summary.routesByState[st],color:st==="ALL"?null:STATE_COLOR[st]}))}/>
        <div className="period-controls" aria-label="Filtros de búsqueda de rutas">
          <label>Repartidor
            <select aria-label="Filtrar rutas por repartidor" value={routeDriverFilter}
              onChange={e=>setRouteDriverFilter(e.target.value)}>
              <option value="ALL">Todos los repartidores</option>
              {routeDriverChoices.map(uid=><option key={uid} value={uid}>{routeDriverNames.get(uid)||"Repartidor "+short(uid)}</option>)}
            </select>
          </label>
          <label>Asignación
            <select aria-label="Filtrar rutas por asignación" value={routeAssignmentFilter}
              onChange={e=>setRouteAssignmentFilter(e.target.value)}>
              <option value="ALL">Todas las rutas</option>
              <option value="ASSIGNED">Asignadas a conductor</option>
              <option value="UNASSIGNED">Sin asignar</option>
            </select>
          </label>
          <label>Buscar
            <input type="search" aria-label="Buscar ruta, repartidor o sede" value={routeSearch}
              onChange={e=>setRouteSearch(e.target.value)} placeholder="Conductor, UID, ruta o sede"/>
          </label>
          <button type="button" className="btn sm" onClick={()=>{
            setRouteListState("ALL");setRouteDriverFilter("ALL");setRouteAssignmentFilter("ALL");setRouteSearch("");
          }} disabled={routeListState==="ALL"&&routeDriverFilter==="ALL"&&routeAssignmentFilter==="ALL"&&!routeSearch}>
            Limpiar filtros
          </button>
        </div>
        <p className="small" role="status">{visibleRoutes.length} de {periodRoutes.length} rutas coinciden con los filtros.{coverage.routesTruncated?" Consulta de rutas parcial.":""}{directoryPartial?" El directorio de nombres también es parcial.":""} «Asignada» significa que la ruta tiene conductor, no que su reserva siga activa.</p>
        {visibleRoutes.length?<div className="tbl-wrap tall"><table className="tbl-anim">
          <thead><tr><th>Ruta</th><th>Estado</th><th>Entregas</th><th>Tiempo optimizado</th><th>Distancia</th><th>Mejora estimada</th><th>Conductor</th></tr></thead>
          <tbody key={routeListState+"|"+routeDriverFilter+"|"+routeAssignmentFilter+"|"+routeSearch+"|"+periodFrom+"|"+periodTo}>{visibleRoutes.map((r,i)=><tr key={r.id} className="clickable" style={{"--i":Math.min(i,14)}} onClick={()=>run(()=>showSavedRoute(r.id))}>
            <td><button className="btn ghost sm mono" onClick={e=>{e.stopPropagation();run(()=>showSavedRoute(r.id));}}>{short(r.id)}</button></td>
            <td><Pill status={r.status}/></td><td className="num">{r.order_ids.length}</td>
            <td className="num">{mins(r.optimized_seconds)}</td><td className="num">{km(r.optimized_meters)}</td>
            <td className="num gainc">{Number.isFinite(r.improvement_pct)?"−"+r.improvement_pct.toFixed(2)+" %":"—"}</td>
            <td>{r.driver_id?<><span className="addr">{routeDriverNames.get(r.driver_id)||"Repartidor "+short(r.driver_id)}</span><span className="small"> · Asignada</span></>:"Sin asignar"}</td></tr>)}</tbody></table></div>
        :<p className="empty">{periodRoutes.length?"No hay rutas con este filtro.":"No hay rutas en el período seleccionado o aún no se han consultado."}</p>}
        <p className="fineprint">PLANNED (planificadas), ACTIVE (en recorrido) y COMPLETED (finalizadas). {coverage.routesTruncated?"Consulta parcial.":""}</p>
      </section>}

      {view==="routes"&&savedRoute&&routeMap&&<div className="grid2">
        <div className="col">
          <div className="actions"><button className="btn ghost" onClick={()=>{setSavedRoute(null);setGpsPosition(null);setGpsNotice("");}}>Volver a la lista</button>
            <button className="btn sm" disabled={busy} onClick={()=>run(()=>showSavedRoute(savedRoute.id))}>Actualizar estado</button></div>
          <MapPanel {...routeMap} gps={gpsPosition&&gpsPosition.route_id===savedRoute.id?gpsPosition:null}
            legend={<LegendLines solid={routeMap.optSolid}/>}
            caption={savedRoute.geometry_origin==="openrouteservice"?"Ruta guardada · recorrido vial estimado":"Ruta guardada · conectores esquemáticos, NO recorrido vial"}/>
          <div className="compare">
            <div className="metric"><span className="lbl"><i className="swatch base"/>Orden de registro</span><span className="val">{hm(savedRoute.baseline_seconds)}</span><span className="sub">{km(savedRoute.baseline_meters)} · {savedRoute.baseline_seconds} s exactos</span></div>
            <div className="metric hl"><span className="lbl"><i className="swatch"/>Ruta guardada</span><span className="val">{hm(savedRoute.optimized_seconds)}</span><span className="sub">{km(savedRoute.optimized_meters)} · {savedRoute.optimized_seconds} s exactos</span></div>
          </div>
          <div className="gain"><strong>−{savedRoute.improvement_pct.toFixed(2)} %</strong><span>Mejora estimada de tiempo · segundos exactos · openrouteservice. Origen: {savedRoute.data_origin}.</span></div>
          {savedRoute.detail_warnings?.length>0&&<div className="alert warn"><div>{savedRoute.detail_warnings.join(". ")}</div></div>}
          {savedRoute.started_at&&<p className="fineprint">Inicio registrado: {new Date(savedRoute.started_at).toLocaleString("es-PE")} · versión {savedRoute.version}. Las métricas siguen siendo estimaciones, no tiempos observados.</p>}
          <p className="fineprint">ID completo: <span className="mono">{savedRoute.id}</span>{savedRoute.distribution_center_id?<> · sede <span className="mono">{short(savedRoute.distribution_center_id)}</span></>:null}</p>
        </div>
        <div className="col sticky">
          {savedRoute.status==="ACTIVE"&&<section className="card">
            <div className="card-head"><h2>Última posición GPS</h2>{gpsPosition&&<span className={"pill "+(gpsPosition.status==="STALE"?"st-IN_TRANSIT":"st-DELIVERED")}>{gpsPosition.status==="STALE"?"Caducada":"Vigente"}</span>}</div>
            <button type="button" className="btn" disabled={busy} onClick={loadGps}>Consultar GPS del repartidor</button>
            {gpsNotice&&<p className="small" role="status">{gpsNotice}</p>}
            {gpsPosition&&<p className="small"><span className="mono">{gpsPosition.latitude.toFixed(5)}, {gpsPosition.longitude.toFixed(5)}</span> · ±{Math.round(gpsPosition.accuracy_m)} m · capturada {new Date(gpsPosition.captured_at).toLocaleString("es-PE")}</p>}
            <p className="fineprint">Consulta puntual de la última posición enviada; no es seguimiento continuo.</p>
          </section>}
          <section className="card">
            <div className="card-head"><h2>Paradas (orden guardado)</h2><span className="small">{savedRoute.stops?.length||0} paradas</span></div>
            <ol className="stoplist stops-scroll">
              <li className="stop depot"><span className="seq">D</span><div><div className="addr">{savedRoute.distribution_center_name||"Centro de distribución"}</div><div className="meta">Salida</div></div></li>
              {(savedRoute.stops?.length?savedRoute.stops:[]).map(s=>{const st=orderById[s.id]?.status;return <li key={s.id} className={"stop "+(st||"")}>
                <span className="seq">{s.sequence}</span><div><div className="addr">{s.address_label}</div><div className="meta"><span className="mono">{short(s.id)}</span></div></div>{st&&<Pill status={st}/>}</li>;})}
              <li className="stop depot"><span className="seq">D</span><div><div className="addr">{savedRoute.distribution_center_name||"Centro de distribución"}</div><div className="meta">Retorno</div></div></li>
            </ol>
            <p className="fineprint">El estado de cada parada viene de la lista de pedidos consultada; pulsa Actualizar en Pedidos para refrescarlo.</p>
          </section>
          <section className="card">
            <div className="card-head"><h2>Conductor</h2><span className={"pill "+(savedRoute.driver_id?"st-ASSIGNED":"st-PENDING")}>{savedRoute.driver_id?"Asignada":"Pendiente"}</span></div>
            {savedRoute.driver_id?<p className="small">Ruta asignada a <span className="mono">{savedRoute.driver_id}</span>. {savedRoute.status==="ACTIVE"?"El conductor inició el recorrido; seguimiento en modo consulta.":savedRoute.status==="COMPLETED"?"Recorrido finalizado.":"Continúa en estado PLANNED hasta que el conductor lo inicie."}</p>:<>
              <p className="small">Selecciona un conductor activo y disponible. La asignación se valida de forma transaccional.</p>
              <button className="btn" disabled={busy} onClick={loadDrivers}>Consultar conductores disponibles</button>
              <div className="field"><label htmlFor="driver">Conductor</label>
                <select id="driver" value={selectedDriver} disabled={busy||!drivers.length} onChange={e=>{setSelectedDriver(e.target.value);pendingAssignmentKey.current=null;}}>
                  <option value="">Selecciona un conductor</option>
                  {drivers.map(d=><option key={d.uid} value={d.uid}>{d.display_name} · {d.uid.slice(0,8)}</option>)}
                </select></div>
              <button className="btn primary" disabled={busy||!selectedDriver} onClick={assignDriver}>Confirmar asignación</button>
              {!drivers.length&&<p className="fineprint">No hay candidatos cargados. Consulta conductores disponibles; puede no haber perfiles DRIVER creados todavía.</p>}
            </>}
          </section>
        </div>
      </div>}

      {view==="centers"&&<div className="grid2">
        <section className="card">
          <div className="card-head"><h2>Catálogo de sedes</h2><button type="button" className="btn sm" disabled={busy} onClick={refreshCenters}>Actualizar</button></div>
          <div className="searchbar">
            <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" fill="none" stroke="currentColor" strokeWidth="2"/><path d="m20 20-4-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/></svg>
            <input type="search" aria-label="Buscar sedes registradas" value={centerMasterQuery} onChange={e=>setCenterMasterQuery(e.target.value)} placeholder="Código, nombre o dirección"/>
          </div>
          {(centerMasterNotice||centerListPartial)&&<p className="small" role="status">{centerMasterNotice}{centerListPartial?" · Vista parcial por paginación":""}</p>}
          <div className="center-list">
            {centers.filter(c=>[c.name,c.code,c.address_label].some(v=>String(v).toLocaleLowerCase("es-PE").includes(centerMasterQuery.trim().toLocaleLowerCase("es-PE")))).map(c=>
              <div className={"center-item"+(currentCenterId===c.id?" current":"")+(c.active?"":" inactive")} key={c.id}>
                <div><strong>{c.name}</strong> <span className={"pill "+(c.active?"st-DELIVERED":"st-CANCELLED")}>{c.active?"Activa":"Inactiva"}</span><br/>
                  <small><span className="mono">{c.code}</span> · {c.address_label}</small></div>
                <div className="actions">
                  <button type="button" className="btn sm primary" disabled={busy||!c.active} onClick={()=>chooseSavedCenter(c)}>{currentCenterId===c.id?"Sede elegida":"Elegir"}</button>
                  <button type="button" className="btn sm" disabled={busy||!c.active} onClick={()=>beginCenterEdit(c)}>Editar</button>
                  <button type="button" className="btn sm danger" disabled={busy||!c.active} onClick={()=>deactivateCenter(c)}>Desactivar</button>
                </div>
              </div>)}
            {!centers.length&&<p className="empty">No hay sedes consultadas. Usa Actualizar o registra una nueva.</p>}
          </div>
          <button type="button" className="btn" disabled={busy} onClick={resetCenterEditor}>Nueva sede</button>
        </section>
        <section className="card sticky">
          <div className="card-head"><h2>{editingCenter?"Editar sede":"Registrar sede"}</h2>{currentCenterId&&<span className="pill st-ASSIGNED">Sede elegida</span>}</div>
          <div className="row2">
            <div className="field"><label htmlFor="center-code">Código de sede</label><input id="center-code" type="text" maxLength={24} value={centerCode} disabled={Boolean(editingCenter)||busy} onChange={e=>setCenterCode(e.target.value.toUpperCase())} placeholder="Ej. CD-LIMA-01"/></div>
            <div className="field"><label htmlFor="center-name">Nombre</label><input id="center-name" type="text" maxLength={80} value={centerName} onChange={e=>setCenterName(e.target.value)} placeholder="Centro de distribución"/></div>
          </div>
          <div className="field"><label htmlFor="distribution-search">Dirección del centro</label>
            <input id="distribution-search" type="search" autoComplete="off" minLength={3} maxLength={120}
              value={centerQuery} onChange={e=>{setCenterQuery(e.target.value);setCenterChoice(null);setCurrentCenterId(null);setCenterConfirmed(false);setCenterSuggestions([]);setCenterSearchState("");setPreview(null);setSavedRoute(null);pendingSaveKey.current=null;}}
              placeholder="Ej. Av. Universitaria, Lima" role="combobox" aria-autocomplete="list" aria-expanded={centerSuggestions.length>0} aria-controls="distribution-suggestions"/></div>
          {centerSearching&&<span className="small">Buscando…</span>}
          {centerSuggestions.length>0&&<div className="suggestions" id="distribution-suggestions" role="listbox" aria-label="Ubicaciones sugeridas del centro">
            {centerSuggestions.map(c=><button type="button" role="option" aria-selected="false" key={c.id} className="suggestion" onClick={()=>selectCenter(c)}>
              <span>{c.label}</span><small>{c.precision==="precise"?"Ubicación precisa":"Ubicación aproximada · requiere confirmación"}</small></button>)}
          </div>}
          {!centerChoice&&centerSearchState&&!centerSearching&&<p className="small" role="status">{centerSearchState}</p>}
          {centerChoice&&<div className={"location "+(centerChoice.precision==="approximate"?"warn":"ok")} role="status">
            <strong>{centerChoice.precision==="legacy"?"Ubicación inicial no verificada":centerChoice.precision==="precise"?"Centro geolocalizado":"Ubicación aproximada"}</strong>
            <span>{centerChoice.label}</span>
            <span className="mono">{Number(depot.latitude).toFixed(5)}, {Number(depot.longitude).toFixed(5)}</span>
            {centerChoice.precision==="approximate"&&<label className="check"><input type="checkbox" checked={centerConfirmed} onChange={e=>setCenterConfirmed(e.target.checked)}/>Confirmo este punto como origen de ruta</label>}
          </div>}
          {centerChoice&&<MapPanel compact depot={{lat:Number(depot.latitude),lng:Number(depot.longitude),label:centerName||"Centro de distribución"}}/>}
          <div className="actions">
            <button type="button" className="btn primary" disabled={busy||Boolean(currentCenterId&&!editingCenter)||!distributionCenterReady(centerChoice,centerConfirmed,centerName,inside)||!centerCode.trim()} onClick={persistCenter}>{editingCenter?"Guardar cambios":"Guardar nueva sede"}</button>
            {editingCenter&&<button type="button" className="btn" disabled={busy} onClick={resetCenterEditor}>Cancelar edición</button>}
          </div>
          {currentCenterId&&!editingCenter&&<p className="small">Sede guardada y elegida. Usa Editar para modificarla.</p>}
          <p className="fineprint">Las sedes se guardan en Firestore. Solo las activas se pueden elegir para planificar; las rutas históricas conservan las coordenadas originales.</p>
        </section>
      </div>}

      <footer className="fineprint">SmartRoute AI · MVP académico · La previsualización no reserva pedidos; al guardar se crea una ruta PLANNED; la asignación posterior no inicia el recorrido.</footer>
    </main>
  </div>;
}
createRoot(document.getElementById("root")).render(<App/>);
