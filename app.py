import os, hmac
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import HTMLResponse
from triage import Inquiry, Store, Providers

LIVE=os.getenv("LIVE_MODE","0")=="1"
TOKEN=os.getenv("API_TOKEN","")
if LIVE and (len(TOKEN)<32 or not all(os.getenv(k) for k in ("OPENAI_API_KEY","OPENAI_MODEL","HUBSPOT_TOKEN","SLACK_WEBHOOK_URL"))):
    raise RuntimeError("Live configuration incomplete")
store=Store(os.getenv("DB_PATH","triage.db"))
app=FastAPI(title="Knailab Lead Triage",docs_url=None if LIVE else "/docs",redoc_url=None,openapi_url=None if LIVE else "/openapi.json")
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
