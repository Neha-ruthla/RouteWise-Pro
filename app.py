from flask import Flask, render_template, request, jsonify
from pathlib import Path
from dotenv import load_dotenv
import sqlite3, os, time, math, random, requests
from algorithms import merge_sort, knapsack, dijkstra, nearest_neighbour

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")

DATA_DIR = BASE / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB = DATA_DIR / "routewise.db"
app = Flask(__name__)

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS locations(id INTEGER PRIMARY KEY, name TEXT UNIQUE, lat REAL, lng REAL, warehouse INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS roads(id INTEGER PRIMARY KEY, a TEXT, b TEXT, km REAL, UNIQUE(a,b));
        CREATE TABLE IF NOT EXISTS parcels(id INTEGER PRIMARY KEY, code TEXT UNIQUE, weight REAL, priority INTEGER, deadline TEXT, destination TEXT, status TEXT DEFAULT 'Pending', courier TEXT DEFAULT 'Courier 01');
        CREATE TABLE IF NOT EXISTS gps(id INTEGER PRIMARY KEY CHECK(id=1), lat REAL, lng REAL, accuracy REAL, updated REAL, source TEXT);
        """)
        if not c.execute("SELECT COUNT(*) FROM locations").fetchone()[0]:
            c.executemany("INSERT INTO locations(name,lat,lng,warehouse) VALUES(?,?,?,?)",[
              ("Warehouse",28.4595,77.0266,1),("A",28.4650,77.0350,0),("B",28.4500,77.0400,0),
              ("C",28.4480,77.0150,0),("D",28.4700,77.0150,0),("E",28.4780,77.0450,0)])
        if not c.execute("SELECT COUNT(*) FROM roads").fetchone()[0]:
            c.executemany("INSERT INTO roads(a,b,km) VALUES(?,?,?)",[
              ("Warehouse","A",1.4),("Warehouse","B",2.2),("Warehouse","C",1.8),("Warehouse","D",2.1),
              ("Warehouse","E",3.0),("A","B",1.5),("A","C",2.0),("B","D",2.4),("B","E",1.9),
              ("C","D",2.6),("D","E",2.2)])
        if not c.execute("SELECT COUNT(*) FROM parcels").fetchone()[0]:
            c.executemany("INSERT INTO parcels(code,weight,priority,deadline,destination) VALUES(?,?,?,?,?)",[
              ("RW-1001",4,9,"10:30","A"),("RW-1002",6,8,"11:00","B"),("RW-1003",3,7,"12:00","C"),
              ("RW-1004",8,10,"10:00","D"),("RW-1005",5,6,"13:00","E")])

def state():
    with connect() as c:
        return ([dict(x) for x in c.execute("SELECT * FROM parcels ORDER BY id DESC")],
                [dict(x) for x in c.execute("SELECT * FROM locations")],
                [dict(x) for x in c.execute("SELECT * FROM roads")])
def graph():
    ps,ls,rs=state(); g={x["name"]:{} for x in ls}
    for r in rs: g[r["a"]][r["b"]]=r["km"]; g[r["b"]][r["a"]]=r["km"]
    return ps,ls,rs,g

@app.get("/")
def home(): return render_template("index.html")
@app.get("/api/state")
def api_state():
    ps,ls,rs=state()
    with connect() as c: gps=c.execute("SELECT * FROM gps WHERE id=1").fetchone()
    return jsonify(parcels=ps,locations=ls,roads=rs,gps=dict(gps) if gps else None,
                   traffic_api=bool(os.getenv("GOOGLE_MAPS_API_KEY")))
@app.post("/api/parcels")
def add_parcel():
    d=request.get_json(); 
    try:
        with connect() as c: c.execute("INSERT INTO parcels(code,weight,priority,deadline,destination,courier) VALUES(?,?,?,?,?,?)",
          (d["code"].strip(),float(d["weight"]),int(d["priority"]),d["deadline"],d["destination"],d.get("courier","Courier 01")))
        return jsonify(ok=True)
    except Exception as e: return jsonify(error=str(e)),400
@app.put("/api/parcels/<int:i>")
def edit_parcel(i):
    d=request.get_json()
    try:
        with connect() as c: c.execute("UPDATE parcels SET code=?,weight=?,priority=?,deadline=?,destination=?,status=?,courier=? WHERE id=?",
          (d["code"],float(d["weight"]),int(d["priority"]),d["deadline"],d["destination"],d.get("status","Pending"),d.get("courier","Courier 01"),i))
        return jsonify(ok=True)
    except Exception as e: return jsonify(error=str(e)),400
@app.delete("/api/parcels/<int:i>")
def del_parcel(i):
    with connect() as c: c.execute("DELETE FROM parcels WHERE id=?",(i,))
    return jsonify(ok=True)
@app.post("/api/locations")
def add_location():
    d=request.get_json()
    try:
        with connect() as c: c.execute("INSERT INTO locations(name,lat,lng) VALUES(?,?,?)",(d["name"],float(d["lat"]),float(d["lng"])))
        return jsonify(ok=True)
    except Exception as e: return jsonify(error=str(e)),400
@app.delete("/api/locations/<int:i>")
def del_location(i):
    with connect() as c:
        r=c.execute("SELECT * FROM locations WHERE id=?",(i,)).fetchone()
        if not r or r["warehouse"]: return jsonify(error="Warehouse cannot be deleted."),400
        c.execute("DELETE FROM roads WHERE a=? OR b=?",(r["name"],r["name"]))
        c.execute("DELETE FROM parcels WHERE destination=?",(r["name"],))
        c.execute("DELETE FROM locations WHERE id=?",(i,))
    return jsonify(ok=True)
@app.post("/api/roads")
def add_road():
    d=request.get_json()
    try:
        with connect() as c: c.execute("INSERT INTO roads(a,b,km) VALUES(?,?,?)",(d["a"],d["b"],float(d["km"])))
        return jsonify(ok=True)
    except Exception as e: return jsonify(error=str(e)),400
@app.delete("/api/roads/<int:i>")
def del_road(i):
    with connect() as c: c.execute("DELETE FROM roads WHERE id=?",(i,))
    return jsonify(ok=True)
@app.post("/api/status/<int:i>")
def status(i):
    d=request.get_json()
    allowed={"Pending","Picked Up","In Transit","Out for Delivery","Delivered"}
    if d.get("status") not in allowed: return jsonify(error="Invalid status"),400
    with connect() as c: c.execute("UPDATE parcels SET status=? WHERE id=?",(d["status"],i))
    return jsonify(ok=True)

@app.post("/api/gps")
def gps_update():
    d=request.get_json()
    try:
        lat,lng=float(d["lat"]),float(d["lng"])
        with connect() as c: c.execute("""INSERT INTO gps(id,lat,lng,accuracy,updated,source) VALUES(1,?,?,?,?,?)
          ON CONFLICT(id) DO UPDATE SET lat=excluded.lat,lng=excluded.lng,accuracy=excluded.accuracy,updated=excluded.updated,source=excluded.source""",
          (lat,lng,float(d.get("accuracy",0)),time.time(),d.get("source","device")))
        return jsonify(ok=True)
    except Exception as e: return jsonify(error=str(e)),400
@app.get("/api/gps")
def gps_read():
    with connect() as c: r=c.execute("SELECT * FROM gps WHERE id=1").fetchone()
    return jsonify(dict(r) if r else {})
@app.post("/api/simulate")
def simulate():
    # Demonstration-only movement around the sample warehouse; not real courier GPS.
    with connect() as c: old=c.execute("SELECT * FROM gps WHERE id=1").fetchone()
    lat,lng=(old["lat"],old["lng"]) if old else (28.4595,77.0266)
    lat+=random.uniform(-.0008,.0008); lng+=random.uniform(-.0008,.0008)
    with connect() as c: c.execute("""INSERT INTO gps(id,lat,lng,accuracy,updated,source) VALUES(1,?,?,?,?,?)
      ON CONFLICT(id) DO UPDATE SET lat=excluded.lat,lng=excluded.lng,accuracy=excluded.accuracy,updated=excluded.updated,source='simulation'""",
      (lat,lng,0,time.time(),"simulation"))
    return jsonify(ok=True,lat=lat,lng=lng,source="simulation")

@app.post("/api/optimize")
def optimize():
    d=request.get_json(); capacity=float(d.get("capacity",50))
    ps,ls,rs,g=graph(); wh=next(x["name"] for x in ls if x["warehouse"])
    ordered=merge_sort(ps); chosen,w,score=knapsack(ordered,capacity)
    stops=list(dict.fromkeys(x["destination"] for x in chosen))
    try: route,dist=nearest_neighbour(g,wh,stops)
    except ValueError as e: return jsonify(error=str(e)),400
    return jsonify(selected=chosen,count=len(chosen),weight=round(w,2),remaining=round(capacity-w,2),
      priority=score,route=route,distance=round(dist,2),distances=dijkstra(g,wh))
@app.get("/api/benchmarks")
def benchmarks():
    # Timings are fresh local measurements of the included implementations.
    sizes=[50,100,200,400]; out={}
    for name,fn in [
      ("Merge Sort",lambda n:merge_sort([random.random() for _ in range(n)])),
      ("Knapsack",lambda n:knapsack([{"weight":random.randint(1,8),"priority":random.randint(1,15),"deadline":"12:00"} for _ in range(n)],100)),
      ("Dijkstra",lambda n:dijkstra(bench_graph(n),"V0")),
      ("Nearest Neighbour",lambda n:nearest_neighbour(bench_graph(n),"V0",[f"V{i}" for i in range(1,min(n,35))]))]:
        arr=[]
        for n in sizes:
            t=time.perf_counter(); fn(n); arr.append({"size":n,"seconds":round(time.perf_counter()-t,6)})
        out[name]=arr
    return jsonify(results=out)
def bench_graph(n):
    n=min(n,80); g={f"V{i}":{} for i in range(n)}
    for i in range(n-1):
        g[f"V{i}"][f"V{i+1}"]=1+(i%5); g[f"V{i+1}"][f"V{i}"]=1+(i%5)
    for i in range(n-2):
        g[f"V{i}"][f"V{i+2}"]=2+(i%4); g[f"V{i+2}"][f"V{i}"]=2+(i%4)
    return g

@app.post("/api/traffic-route")
def traffic_route():
    key=os.getenv("GOOGLE_MAPS_API_KEY")
    if not key: return jsonify(error="Google Maps Routes API key not configured. Add it to .env to enable real traffic-aware routing."),400
    d=request.get_json()
    body={"origin":{"location":{"latLng":{"latitude":float(d["origin"]["lat"]),"longitude":float(d["origin"]["lng"])}}},
          "destination":{"location":{"latLng":{"latitude":float(d["destination"]["lat"]),"longitude":float(d["destination"]["lng"])}}},
          "travelMode":"DRIVE","routingPreference":"TRAFFIC_AWARE","computeAlternativeRoutes":True}
    try:
        r=requests.post("https://routes.googleapis.com/directions/v2:computeRoutes",json=body,
          headers={"Content-Type":"application/json","X-Goog-Api-Key":key,
                   "X-Goog-FieldMask":"routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline"},timeout=20)
        r.raise_for_status(); return jsonify(r.json())
    except Exception as e: return jsonify(error=f"Traffic API request failed: {e}"),502
init_db()
if __name__=="__main__":
    
    app.run(host="0.0.0.0",port=5000,debug=True)
