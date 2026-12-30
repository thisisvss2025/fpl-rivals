"""Rebuild data.json for the FPL rivals page. Usage: python3 refresh.py [--auto]   (needs access to fantasy.premierleague.com)
Weeks already saved in data.json are reused, except the latest two. --auto does nothing when there is nothing new. Delete data.json for a full rebuild."""
import json,sys,time,collections as co,subprocess as s,concurrent.futures as c,datetime as d
LEAGUE=248974
def g(p):return json.loads(s.run(['curl','-sS','-f','-m','25','--retry','3','https://fantasy.premierleague.com/api/'+p],capture_output=True,check=True).stdout)
B=g('bootstrap-static/');E={p['id']:p for p in B['elements']};T={t['id']:t['short_name'] for t in B['teams']}
ev=next(e for e in B['events'] if e['is_current']);GW=ev['id'];W=range(1,GW+1)
fx=g(f'fixtures/?event={GW}');on={f[k] for f in fx if f['started'] for k in('team_h','team_a')}
FINAL=ev['finished'] and ev['data_checked']
try:OLD=json.load(open('data.json'))
except Exception:OLD={}
age=time.time()-OLD.get('ts',0);busy=any(f['started'] and (not f['finished_provisional'] or not f['finished'] and age>3600) for f in fx)
if '--auto' in sys.argv and OLD.get('v')==2 and OLD.get('gw')==GW and not busy and not(FINAL and OLD.get('state')!='final') and age<6*3600:
  print('Nothing new');sys.exit()
SAVED={t['i']:t for t in OLD.get('t',[])};KEEP=max(0,min(GW-2,OLD.get('gw',0)-1))
pool=c.ThreadPoolExecutor(5);R=[];pg=1
while True:
  l=g(f'leagues-classic/{LEAGUE}/standings/?page_standings={pg}')['standings'];R+=l['results'];pg+=1
  if not l['has_next']:break
NEW=range(KEEP+1,GW+1)
live=dict(zip(W,pool.map(lambda w:{e['id']:e['stats']['total_points'] for e in g(f'event/{w}/live/')['elements']},W)))
N={'wildcard':'WC','bboost':'BB','3xc':'TC','freehit':'FH'};used=set();bad=[]
def got_away(i,fh):
  # The sold player with the most points since the sale (players bought back are left out). Free Hit weeks are skipped.
  ev_=co.defaultdict(lambda:(co.Counter(),co.Counter()))
  for x in g(f'entry/{i}/transfers/'):
    if x['event'] not in fh and x['event']<=GW:ev_[x['event']][0][x['element_out']]+=1;ev_[x['event']][1][x['element_in']]+=1
  sold={}
  for w in sorted(ev_):
    o,n=ev_[w]
    for p in n-o:sold.pop(p,0)
    for p in o-n:sold[p]=w
  best=max(((sum(live[k].get(p,0) for k in range(a,GW+1)),p,a) for p,a in sold.items()),default=None)
  return [best[1],best[2],best[0]] if best and best[0]>0 else 0
def team(r):
  i=r['entry'];h=g(f'entry/{i}/history/');H={x['event']:x for x in h['current']};old=SAVED.get(i)
  if KEEP and not old and any(w in H for w in range(1,KEEP+1)):old=None;ws=W
  else:ws=NEW
  q={w:g(f'entry/{i}/event/{w}/picks/')['picks'] for w in ws if w in H}
  t=dict(i=i,n=r['entry_name'],g=[],c=[],b=[],pw=[],h=[],cn=[])
  for w in W:
    if w not in ws and old:
      for k in('g','c','b','pw','cn'):t[k].append(old[k][w-1])
      used.add(old['cn'][w-1]);continue
    row=[0]*4;cap=0;z=next((x['element'] for x in q.get(w,[]) if x['multiplier']>1),next((x['element'] for x in q.get(w,[]) if x['is_captain']),0));t['cn'].append(z);used.add(z)
    for x in q.get(w,[]):
      v=live[w].get(x['element'],0)*x['multiplier'];row[E[x['element']]['element_type']-1]+=v;cap+=v if x['multiplier']>1 else 0
    y=H.get(w,dict(points=0,event_transfers_cost=0,points_on_bench=0))
    if w<GW and sum(row)!=y['points']:bad.append((t['n'],w,sum(row),y['points']))
    t['g'].append(sum(row)-y['event_transfers_cost']);t['c'].append(cap);t['b'].append(y['points_on_bench']);t['pw'].append(row)
  for x in h['chips']:
    w,k=x['event'],N[x['name']]
    if w not in ws and old:t['h']+=[z for z in old['h'] if z[1]==w];continue
    p=q.get(w,[]);z=p[11:] if k=='BB' else [y for y in p if y['multiplier']==3] if k=='TC' else []
    t['h'].append([k,w,sum(live[w].get(y['element'],0) for y in z)])
  t['aw']=got_away(i,{x['event'] for x in h['chips'] if x['name']=='freehit'})
  if t['aw']:used.add(t['aw'][0])
  p=q.get(GW,[]);t['s']=[[x['element'],x['multiplier']] for x in p];used.update(x['element'] for x in p)
  L=h['current'][-1];t.update(tr=sum(x['event_transfers'] for x in H.values()),v=L['value']/10,st=sum(1 for x in p if x['multiplier'] and E[x['element']]['team'] not in on));return t
O=list(pool.map(team,R));now=d.datetime.now(d.timezone(d.timedelta(hours=5,minutes=30)))
D=dict(v=2,gw=GW,state='final' if FINAL else 'live',ts=int(time.time()),at=now.strftime('%a %-d %b, %-I:%M %p').replace('AM','am').replace('PM','pm'),t=O,p={i:[E[i]['web_name'],live[GW].get(i,0),int(E[i]['team'] in on)] for i in used if i})
json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
print('GW',GW,D['state'],len(O),'teams. Mismatches with FPL totals (should be none):',bad)
