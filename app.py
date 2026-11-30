import os, hmac, base64, time
from collections import defaultdict, deque
from threading import Lock
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse
from triage import Inquiry, Store, Providers

LIVE=os.getenv("LIVE_MODE","0")=="1"
TOKEN=os.getenv("API_TOKEN","")
if LIVE and (len(TOKEN)<32 or not all(os.getenv(k) for k in ("OPENAI_API_KEY","OPENAI_MODEL","HUBSPOT_TOKEN","SLACK_WEBHOOK_URL"))):
    raise RuntimeError("Live configuration incomplete")
if os.getenv("PUBLIC_DEMO") == "1" and not os.getenv("DEMO_PASSWORD"):
    raise RuntimeError("DEMO_PASSWORD is required for a public demo")
store=Store(os.getenv("DB_PATH","triage.db"))
app=FastAPI(title="Knailab Lead Triage",docs_url=None if LIVE else "/docs",redoc_url=None,openapi_url=None if LIVE else "/openapi.json")
_hits=defaultdict(deque)
_hits_lock=Lock()

@app.middleware("http")
async def protect_public_demo(request:Request, call_next):
    if os.getenv("PUBLIC_DEMO") == "1":
        # Caddy is the only public ingress; count requests by its container address.
        key=request.client.host if request.client else "unknown"
        now=time.monotonic()
        with _hits_lock:
            hits=_hits[key]
            while hits and now-hits[0]>=60:hits.popleft()
            if len(hits)>=int(os.getenv("DEMO_RATE_LIMIT","120")):
                return JSONResponse({"detail":"Rate limit exceeded"},status_code=429,headers={"Retry-After":"60"})
            hits.append(now)
        user=os.getenv("DEMO_USER","demo")
        password=os.getenv("DEMO_PASSWORD","")
        expected="Basic "+base64.b64encode((user+":"+password).encode()).decode()
        if not password or not hmac.compare_digest(request.headers.get("authorization",""),expected):
            return JSONResponse({"detail":"Authentication required"},status_code=401,headers={"WWW-Authenticate":"Basic realm=\"Lead triage demo\""})
        origin=request.headers.get("origin")
        allowed=os.getenv("DEMO_ORIGIN","").rstrip("/")
        if request.method not in ("GET","HEAD","OPTIONS") and origin and origin!=allowed:
            return JSONResponse({"detail":"Origin rejected"},status_code=403)
    return await call_next(request)
def auth(authorization:str=Header(default="")):
    if LIVE and not hmac.compare_digest(authorization,"Bearer "+TOKEN):raise HTTPException(401,"Unauthorized")

@app.get("/health")
def health():return {"status":"ok","mode":"live" if LIVE else "demo"}

@app.get("/",response_class=HTMLResponse)
def home():
    if LIVE:raise HTTPException(404)
    return Path(__file__).with_name("index.html").read_text()

@app.post("/api/inquiries",status_code=202,dependencies=[Depends(auth)])
def intake(q:Inquiry):
    try:return {"accepted":True,"new":store.enqueue(q),"event_id":q.event_id}
    except ValueError:raise HTTPException(409,"Event ID already used with different payload")

@app.get("/api/jobs",dependencies=[Depends(auth)])
def jobs():return store.list()

@app.post("/api/process",dependencies=[Depends(auth)])
def process():
    if LIVE:raise HTTPException(403,"Use dedicated worker")
    count=0
    while count<25 and store.process(Providers()):count+=1
    return {"processed":count}
