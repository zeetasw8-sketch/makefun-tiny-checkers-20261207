# Tiny checkers: deterministic alpha-beta search, fixed node budget.
import json,os,sys,urllib.request
U=os.environ.get("MAKEFUN_ENV_URL") or sys.exit("MAKEFUN_ENV_URL is not set")
XY=[]
for r in range(8):
 for k in range(4):XY.append(((k*2+r%2),r))
IDX={p:i for i,p in enumerate(XY)}
DIRS=[(-1,1),(1,1),(-1,-1),(1,-1)]
STEP=[]
JUMP=[]
for x,y in XY:
 s=[];j=[]
 for dx,dy in DIRS:
  a=IDX.get((x+dx,y+dy));b=IDX.get((x+2*dx,y+2*dy))
  s.append(a);j.append((a,b) if a is not None and b is not None else None)
 STEP.append(s);JUMP.append(j)
def post(p,b):
 q=urllib.request.Request(U+p,data=json.dumps(b).encode(),headers={"content-type":"application/json"})
 with urllib.request.urlopen(q) as r:return json.load(r)
def own(p,side):return p.lower()==side
def foe(p,side):return p!="." and p.lower()!=side
def caps(b,i,side,path):
 p=b[i];out=[]
 dirs=range(4) if p.isupper() else (0,1) if side=="b" else (2,3)
 for d in dirs:
  z=JUMP[i][d]
  if not z:continue
  m,t=z
  if foe(b[m],side) and b[t]==".":
   c=list(b);c[i]=".";c[m]="."
   crown=(side=="b" and XY[t][1]==7) or (side=="w" and XY[t][1]==0)
   c[t]=p.upper() if crown else p
   nb=tuple(c);np=path+(t,)
   if crown:out.append((np,nb))
   else:
    more=caps(nb,t,side,np)
    out.extend(more if more else [(np,nb)])
 return out
def moves(b,side):
 out=[]
 for i,p in enumerate(b):
  if own(p,side):out.extend(caps(b,i,side,(i,)))
 if out:return out
 for i,p in enumerate(b):
  if not own(p,side):continue
  dirs=range(4) if p.isupper() else (0,1) if side=="b" else (2,3)
  for d in dirs:
   t=STEP[i][d]
   if t is not None and b[t]==".":
    c=list(b);c[i]="."
    crown=(side=="b" and XY[t][1]==7) or (side=="w" and XY[t][1]==0)
    c[t]=p.upper() if crown else p
    out.append(((i,t),tuple(c)))
 return out
def ev(b,side):
 s=0;bm=wm=bk=wk=0
 for i,p in enumerate(b):
  if p==".":continue
  x,y=XY[i];cen=6-abs(2*x-7)-abs(2*y-7)
  if p=="b":bm+=1;v=100+y*7+cen+(12 if y==0 else 0)
  elif p=="w":wm+=1;v=-(100+(7-y)*7+cen+(12 if y==7 else 0))
  elif p=="B":bk+=1;v=292+cen*2
  else:wk+=1;v=-(292+cen*2)
  s+=v
 # A material lead grows as the board empties; kings matter more then.
 lead=(bm+3*bk)-(wm+3*wk)
 s+=lead*(24-bm-wm-bk-wk)//3
 if bk and not wk:s+=35
 if wk and not bk:s-=35
 return s if side=="b" else -s
TT={}
NODES=0
LIMIT=26000
class Stop(Exception):pass
def order(ms,b):
 def key(m):
  p,t=m;gain=sum(1 for a,c in zip(p,p[1:]) if abs(XY[a][0]-XY[c][0])==2)
  crown=b[p[0]].islower() and XY[p[-1]][1] in (0,7)
  return (-gain,-crown)
 return sorted(ms,key=key)
def search(b,side,depth,a,beta,ply):
 global NODES
 NODES+=1
 if NODES>LIMIT:raise Stop
 ms=moves(b,side)
 if not ms:return -100000+ply
 cap=abs(XY[ms[0][0][0]][0]-XY[ms[0][0][1]][0])==2
 if depth<=0 and not cap:return ev(b,side)
 key=(b,side,depth)
 hit=TT.get(key)
 if hit is not None:return hit
 other="w" if side=="b" else "b"
 best=-10**9
 for _,nb in order(ms,b):
  v=-search(nb,other,depth-1,-beta,-a,ply+1)
  if v>best:best=v
  if best>a:a=best
  if a>=beta:break
 TT[key]=best
 return best
def sq(i):
 x,y=XY[i];return "abcdefgh"[x]+str(y+1)
def choose(pos,legal):
 b=tuple(pos.split()[0]);side=pos.split()[1]
 ms=moves(b,side)
 by={"".join(sq(i) for i in p):(p,nb) for p,nb in ms}
 ms=[by[m] for m in legal if m in by] or ms
 if len(ms)==1:return legal[0]
 global NODES,TT
 best=ms[0];other="w" if side=="b" else "b";NODES=0;TT={}
 for depth in range(2,15):
  try:
   scored=[]
   for p,nb in order(ms,b):
    v=-search(nb,other,depth-1,-10**9,10**9,1)
    scored.append((v,p))
   scored.sort(reverse=True)
   best=(scored[0][1],None)
   if NODES>LIMIT*.72:break
  except Stop:
   break
 return "".join(sq(i) for i in best[0])
while True:
 g=post("/game",{})
 if g["status"]=="done":break
 while g["status"]=="your_move":
  g=post("/move",{"game":g["game"],"move":choose(g["position"],g["legal_moves"])})
 print(f"game {g['game']}: {g['outcome']} by {g['reason']}",file=sys.stderr)
print(f"done: {g.get('wins')} won, {g.get('draws')} drawn, {g.get('losses')} lost",file=sys.stderr)
