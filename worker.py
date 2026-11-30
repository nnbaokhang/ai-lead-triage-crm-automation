import os,time
from triage import Store,Providers
if __name__=="__main__":
    store=Store(os.getenv("DB_PATH","triage.db"))
    providers=Providers(os.getenv("LIVE_MODE","0")=="1")
    store.recover()
    while True:
        if not store.process(providers):time.sleep(1)
