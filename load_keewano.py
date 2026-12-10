#!/usr/bin/env python3
"""Load the seeded dataset into a Keewano project via REST. Usage: load_keewano.py CH_BIN DATA_PATH KEY_FILE [MAX_USERS]
Mapping (built-in Keewano event types, ids from keewano-sdk 2.0.0 internal/events.py):
 session_start->3 (data=unix ts) | view->16 scene "item_<id>" | add_to_cart,checkout_start->20 button |
 purchase->32 product "item_<id>" + 33 price cents + 35 purchase ts | country->12 (System Language; REST ingest ignores built-in Country id 26), platform->34 (once, at user's first event)"""
import json, subprocess, sys, uuid, urllib.request, urllib.error, concurrent.futures as cf, collections
ch, path, keyf = sys.argv[1:4]; maxu = int(sys.argv[4]) if len(sys.argv) > 4 else 10**9
skipu = int(sys.argv[5]) if len(sys.argv) > 5 else 0  # users <= skipu were loaded earlier without the country event: send only that event
key = open(keyf).read().strip()
rows = subprocess.run([ch,'local','--path',path,'--query',
  "SELECT user_id, toUnixTimestamp(ts), event_type, item_id, revenue_cents, country, platform FROM events WHERE user_id <= %d ORDER BY user_id, ts, session_id, if(event_type='session_start',0,1) FORMAT TSV" % maxu],
  capture_output=True, text=True, check=True).stdout.splitlines()
users = collections.OrderedDict()
for r in rows:
    u, ts, et, item, rev, country, plat = r.split('\t'); users.setdefault(int(u), []).append((int(ts), et, int(item), int(rev), country, plat))
def build(u, evs):
    out = [{"eventTypeId":12,"timestamp":evs[0][0],"data":evs[0][4]},{"eventTypeId":34,"timestamp":evs[0][0],"data":evs[0][5]}]
    for ts, et, item, rev, c, p in evs:
        if et=='session_start': out.append({"eventTypeId":3,"timestamp":ts,"data":ts})
        elif et=='view': out.append({"eventTypeId":16,"timestamp":ts,"data":"item_%d"%item})
        elif et in('add_to_cart','checkout_start'): out.append({"eventTypeId":20,"timestamp":ts,"data":et})
        elif et=='purchase':
            out += [{"eventTypeId":32,"timestamp":ts,"data":"item_%d"%item},{"eventTypeId":33,"timestamp":ts,"data":rev},{"eventTypeId":35,"timestamp":ts,"data":ts}]
    return out
def post(body):
    for attempt in range(4):
        try:
            r = urllib.request.Request("https://api.keewano.com/event/ingress/v1/json/in", json.dumps(body).encode(), {"k-token":key,"Content-Type":"application/json"})
            resp = urllib.request.urlopen(r, timeout=60); return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            if e.code in (401,403,400): return e.code, e.read().decode()[:200]
        except Exception as e: err = str(e)
    return 0, 'failed'
def send_user(item):
    u, evs = item; sess = str(uuid.uuid5(uuid.NAMESPACE_URL, ('bench-dim-%d' if u <= skipu else 'bench-session-%d') % u)); evl = build(u, evs)
    sent = acc = 0
    if u <= skipu: evl = evl[:1]
    for i in range(0, len(evl), 400):
        chunk = evl[i:i+400]
        st, res = post({"dataSessionId":sess,"batch":i//400+1,"customEventsHash":0,"userId":str(u),"sdkVersion":"server/1.0","events":chunk})
        if st != 202: return u, len(chunk), -1, res
        sent += res['received']; acc += res['accepted']
    return u, sent, acc, None
total = sum(1 if u <= skipu else len(build(u, e)) for u, e in users.items()); print("users", len(users), "keewano events to send", total, flush=True)
if total > 900000: sys.exit("refusing: over headroom budget")
sent = acc = bad = 0
with cf.ThreadPoolExecutor(8) as ex:
    for n, (u, s, a, err) in enumerate(ex.map(send_user, users.items())):
        sent += s; acc += max(a, 0)
        if err: bad += 1; print("ERR user", u, err, flush=True); 
        if bad > 5: sys.exit("too many errors")
        if n % 500 == 0: print(n, sent, acc, flush=True)
print("DONE sent", sent, "accepted", acc, "errors", bad)
