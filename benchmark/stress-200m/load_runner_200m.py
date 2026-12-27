#!/usr/bin/env python3
"""Native local SQL load runner for the pre-registered 10M stress plan."""
import argparse
import csv
from collections import Counter,defaultdict
import http.client
import io
import json
import math
import os
from pathlib import Path
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor


class UnixHTTP(http.client.HTTPConnection):
    def __init__(self,path,timeout):
        super().__init__('localhost',timeout=timeout)
        self.path=path
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout); self.sock.connect(self.path)


def sql(info):
    f=info['family']; table='stress_events'; k="type IN ('clicks','carts','orders')"
    if f=='A' or f=='C': k += f" AND session BETWEEN {info['low']} AND {info['high']}"
    if f in ('A','B'):
        return ('SELECT '+', '.join(f"sum(CASE WHEN type = '{name}' THEN 1 ELSE 0 END) AS {key}"
            for name,key in zip(('clicks','carts','orders'),('a','b','c')))+f' FROM {table} WHERE {k}')
    if f=='C':
        return ("SELECT count(*) AS v FROM (SELECT type, lag(type,1) OVER (PARTITION BY session ORDER BY pos) AS prior "
                f"FROM {table} WHERE {k}) AS pairs WHERE prior = 'clicks' AND type = 'carts'")
    if f=='D':
        return ("SELECT count(*) AS a, count(CASE WHEN first_cart < last_order THEN 1 END) AS b "
                "FROM (SELECT session, min(CASE WHEN type = 'carts' THEN pos END) AS first_cart, "
                f"max(CASE WHEN type = 'orders' THEN pos END) AS last_order FROM {table} WHERE {k} GROUP BY session) AS spans")
    raise ValueError('unknown workload')


def read_response(conn,endpoint,sql_text):
    t0=time.perf_counter_ns()
    conn.request('POST',endpoint,body=sql_text.encode('ascii'),headers={'Content-Type':'text/plain; charset=utf-8'})
    response=conn.getresponse()
    th=time.perf_counter_ns()
    raw=response.read(32769)
    tf=time.perf_counter_ns()
    return response.status,raw,(tf-t0)/1e6,(th-t0)/1e6


def check_body(raw,expected):
    body=raw.decode('utf-8','strict')
    reader=csv.reader(io.StringIO(body,newline=''),strict=True)
    head,nums=list(reader)
    assert head=={1:['v'],2:['a','b'],3:['a','b','c']}[len(expected)]
    got=[int(x) for x in nums]
    assert len(got)==len(expected)
    return got


def read_memory():
    return next(int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))*1024


def peek(pid):
    p=Path(f'/proc/{pid}'); fields=(p/'stat').read_text().split(')',1)[1].split()
    rss=next(int(x.split()[1]) for x in (p/'status').read_text().splitlines() if x.startswith('VmRSS:'))*1024
    try:
        info={k:int(v) for line in (p/'io').read_text().splitlines() for k,v in [line.split(':')]}
    except PermissionError: info={}
    return {'rss':rss,'cpu':(int(fields[11])+int(fields[12]))/os.sysconf('SC_CLK_TCK'),
            'read_bytes':info.get('read_bytes'),'write_bytes':info.get('write_bytes'),'host_available':read_memory()}


def pct(values,f):
    return round(sorted(values)[math.ceil(len(values)*f)-1],3) if values else None


def brief(xs):
    v=[r['full_ms'] for r in xs if r['status']=='exact']; h=[r['headers_ms'] for r in xs if r['status']=='exact']
    return {'attempted':len(xs),'statuses':dict(Counter(r['status'] for r in xs)),
            'full_ms':{key:pct(v,p) for key,p in [('p50',.5),('p95',.95),('p99',.99),('max',1)]},
            'headers_ms':{key:pct(h,p) for key,p in [('p50',.5),('p95',.95),('p99',.99)]},
            'p99_low_sample':len(v)<200}


def phase(plan, ids, concurrency, engine, sock, pid, seconds):
    conn_factory=(lambda: UnixHTTP(sock,8)) if engine=='firebolt' else (lambda: http.client.HTTPConnection('127.0.0.1',18123,timeout=8))
    endpoint=('/?output_format=CSVWithNames&max_threads=2&enable_result_cache=false&enable_subresult_cache=false&enable_scan_cache=false'
              if engine=='firebolt' else '/?default_format=CSVWithNames&wait_end_of_query=1&max_threads=2&use_query_cache=0&max_execution_time=8')
    start=time.monotonic()
    limit=start+seconds
    local=threading.Lock(); stop=threading.Event(); sampling=threading.Event(); samples=[]; result=[]
    why=None; failures=0; next_item=0; active=0; peak_active=0
    def setstop(reason):
        nonlocal why
        if why is None: why=reason
        stop.set()
    def sample():
        while True:
            try:
                s=peek(pid); samples.append(s)
                if s['rss']>int(1.2*1024**3) or s['host_available']<220*1024**2:
                    with local: setstop('resource_guard')
            except (OSError, StopIteration, ValueError):
                with local: setstop('process_unavailable')
            if sampling.wait(.2): break
    observer=threading.Thread(target=sample,daemon=True); observer.start()
    barrier=threading.Barrier(concurrency+1)
    def worker():
        nonlocal failures,next_item,active,peak_active
        conn=conn_factory(); barrier.wait()
        try:
            while True:
                with local:
                    if stop.is_set() or next_item>=len(ids): return
                    if time.monotonic()>=limit:
                        setstop('dispatch_deadline'); return
                    idx=next_item; next_item+=1; active+=1; peak_active=max(active,peak_active)
                ident=ids[idx]; info=plan['definitions'][ident]
                r={'index':idx,'case':ident,'family':info['family']}
                try:
                    status,body,rd,head=read_response(conn,endpoint,sql(info))
                    r.update(http=status,full_ms=rd,headers_ms=head)
                    if status!=200:
                        r.update(status='http_error',detail=body.decode('utf-8','replace')[:350]); conn.close()
                    else:
                        try:
                            nums=check_body(body,info['expected'])
                            r.update(status='exact' if nums==info['expected'] else 'wrong_value',value=nums)
                        except (AssertionError,ValueError,csv.Error):
                            r.update(status='malformed_result',detail=body.decode('utf-8','replace')[:350])
                except (OSError,http.client.HTTPException) as e:
                    r['status']='timeout' if isinstance(e,TimeoutError) else 'transport_error'
                    r['error']=type(e).__name__; conn.close()
                with local:
                    active-=1; result.append(r)
                    if r['status'] in ('wrong_value','malformed_result'): setstop('correctness_guard')
                    elif r['status']!='exact':
                        failures+=1
                        if failures>=3: setstop('three_client_errors')
        finally:
            conn.close()
    try:
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            futures=[pool.submit(worker) for _ in range(concurrency)]
            barrier.wait()
            t0=time.monotonic()
            for f in futures: f.result()
            elapsed=time.monotonic()-t0
        try: samples.append(peek(pid))
        except (OSError,ValueError,StopIteration): pass
    finally:
        sampling.set(); observer.join()
    base,delta=brief(result),{}
    if samples:
        delta={'sampled_peak_rss_bytes':max(s['rss'] for s in samples),
               'sampled_min_host_available_bytes':min(s['host_available'] for s in samples),'samples':len(samples)}
        for name in ('cpu','read_bytes','write_bytes'):
            if samples[-1][name] is not None and samples[0][name] is not None: delta[name+'_delta']=samples[-1][name]-samples[0][name]
    return base|{'planned':len(ids),'seconds':round(elapsed,5),'concurrency':concurrency,'peak_active':peak_active,
                 'stop':why,'exact_qps':round(base['statuses'].get('exact',0)/elapsed,3),
                 'complete':len(result)==len(ids) and why is None,'resources':delta,
                 'by_family':{f:brief([x for x in result if x['family']==f]) for f in ('A','B','C','D')},
                 'requests':sorted(result,key=lambda x:x['index'])}


def main():
    p=argparse.ArgumentParser(); p.add_argument('--engine',required=True,choices=('clickhouse','firebolt'))
    p.add_argument('--sock'); p.add_argument('--pid',required=True,type=int); p.add_argument('--plan',required=True,type=Path)
    p.add_argument('--out',required=True,type=Path); p.add_argument('--phase',nargs='+',required=True)
    a=p.parse_args(); plan=json.loads(a.plan.read_text()); a.out.mkdir(parents=True,exist_ok=True)
    for phase_id in a.phase:
        dest=a.out/f'{phase_id}.json'; assert not dest.exists()
        if phase_id in ('warmup','rewarm','checks','recovery'): ids,c,time_cap=plan['warmup' if phase_id=='rewarm' else phase_id],1,30
        else: ids,c,time_cap=plan['concurrency'][phase_id],int(phase_id),30
        r=phase(plan,ids,c,a.engine,a.sock,a.pid,time_cap)
        dest.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
        print(phase_id,json.dumps({k:v for k,v in r.items() if k not in ('requests','by_family')},sort_keys=True),flush=True)
        if r['stop'] in ('correctness_guard','resource_guard','process_unavailable','three_client_errors') or phase_id in ('warmup','rewarm','checks') and (not r['complete'] or r['statuses'].get('exact',0)!=len(ids)):
            raise SystemExit('Guard stopped the run; do not escalate')

if __name__=='__main__': main()
