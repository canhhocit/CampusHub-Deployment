"""Bounded, read-only, single pass per level. No payments or external requests."""
from concurrent.futures import ThreadPoolExecutor
import math
from threading import Barrier
import time
import json
import requests
from check_qa import BASE, sql

def measure(count):
    gate = Barrier(count,timeout=20)
    def simulate(_):
        with requests.Session() as client:
            client.trust_env=False
            gate.wait()
            records=[]
            for path in ("categories","products?page=0&size=12","lockers?status=ACTIVE&size=10"):
                start=time.perf_counter()
                try:
                    r=client.get(BASE+"/api/v1/"+path,timeout=10,allow_redirects=False)
                    status=r.status_code
                    if status==200:
                        obj=r.json()
                        if not (isinstance(obj,list) if path=="categories" else isinstance(obj.get("content"),list)):
                            status="schema"
                except (requests.RequestException,ValueError,AttributeError) as e:
                    status=type(e).__name__
                records.append((path.split("?")[0],status,1000*(time.perf_counter()-start)))
                if status!=200:
                    break
            return records
    with ThreadPoolExecutor(max_workers=count) as pool:
        samples=[item for batch in pool.map(simulate,range(count)) for item in batch]
    for path in ("categories","products","lockers","all"):
        subset=[s for s in samples if path=="all" or s[0]==path]
        if not subset: continue
        times=sorted(s[2] for s in subset)
        print(json.dumps(dict(clients=count,path=path,n=len(times),errors=sum(s[1]!=200 for s in subset),
            codes=sorted({str(s[1]) for s in subset}),avg=round(sum(times)/len(times),1),
            p95=round(times[math.ceil(.95*len(times))-1],1),maximum=round(max(times),1))),flush=True)
    return all(s[1]==200 for s in samples)

if __name__=="__main__":
    assert sql("select current_database()")=="campushub_qa"
    for n in (10,50,100):
        if not measure(n):
            raise SystemExit("Stop after failed response")
        time.sleep(2)
