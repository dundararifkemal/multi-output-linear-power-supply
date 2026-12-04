from pathlib import Path
from collections import defaultdict,Counter
import json,re
from decimal import Decimal
ROOT=Path(__file__).resolve().parents[1]
# Independent parse of serialized files, not generator geometry.
def parse(s):
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+',s)
    stack=[]; root=[]
    for t in tokens:
        if t=='(': 
            node=[]
            if stack: stack[-1].append(node)
            else: root.append(node)
            stack.append(node)
        elif t==')':
            assert stack, 'unexpected close';stack.pop()
        else: stack[-1].append(json.loads(t) if t.startswith('"') else t)
    assert not stack and len(root)==1
    return root[0]
def children(n,key): return [v for v in n if isinstance(v,list) and v[0]==key]
def child(n,key): return next(iter(children(n,key)))
def prop(n,k): return next(v[2] for v in children(n,'property') if v[1]==k)
def point(n):return tuple(Decimal(x) for x in n[1:3])
def check(mode):
 P=ROOT/'kicad'/('MultiOutputPowerSupply'+('_Wired' if mode=='wired' else '')+'.kicad_sch')
 S=parse(P.read_text()); L={n[1]:n for n in children(child(S,'lib_symbols'),'symbol')};pins={};vals={}
 for s in children(S,'symbol'):
  r=prop(s,'Reference');assert r not in vals;vals[r]=prop(s,'Value');x,y=point(child(s,'at'))
  lp=[p for b in children(L[child(s,'lib_id')[1]],'symbol') for p in children(b,'pin')]
  assert {child(p,'number')[1] for p in lp}=={p[1] for p in children(s,'pin')}
  for p in lp:
   dx,dy=point(child(p,'at'));pins[r+':'+child(p,'number')[1]]=(x+dx,y-dy)
 wires=[tuple(point(p) for p in child(w,'pts')[1:]) for w in children(S,'wire')];labels=[(point(child(n,'at')),n[1]) for n in children(S,'label')]; junctions={point(child(n,'at')) for n in children(S,'junction')}
 points=set(pins.values())|{p for p,n in labels}|junctions|{p for w in wires for p in w};parent={p:p for p in points}
 def find(p):
  if parent[p]!=p:parent[p]=find(parent[p])
  return parent[p]
 def union(a,b):parent[find(a)]=find(b)
 def on(p,a,b):return (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))
 for a,b in wires:
  assert a!=b;union(a,b)
  for p in points:
   if on(p,a,b):union(a,p)
 for p in pins.values():assert any(on(p,a,b) for a,b in wires),p
 for p,n in labels:assert any(on(p,a,b) for a,b in wires),(p,n)
 physical=defaultdict(set)
 for p,n in labels:physical[find(p)].add(n)
 assert all(len(v)==1 for v in physical.values()),[v for v in physical.values() if len(v)>1]
 if mode=='wired':assert max(Counter(n for p,n in labels).values())==1
 by_name={}
 for p,n in labels:
  if n in by_name:union(p,by_name[n])
  else:by_name[n]=p
 netnames=defaultdict(set)
 for p,n in labels:netnames[find(p)].add(n)
 actual={key:next(iter(netnames[find(p)])) for key,p in pins.items() if len(netnames[find(p)])==1}
 # Independently create reference net mapping; no geometry used.
 expected={}
 def assign(r,ns):
  for i,n in enumerate(ns,1):expected[r+':'+str(i)]=n
 assign('J1',['GND','AC1','AC2']);assign('BR1',['AC1','AC2','VRAW_POS','VRAW_NEG']);assign('#FLG01',['GND']);assign('C1',['VRAW_POS','GND']);assign('C2',['GND','VRAW_NEG']);assign('C3',['VRAW_POS','GND']);assign('C4',['VRAW_NEG','GND'])
 for i in range(1,7):
  v=[5,5,12,12,15,15][i-1];p=i%2;raw='VRAW_POS' if p else 'VRAW_NEG';out=f'V{v}_'+('POS' if p else 'NEG');
  assign(f'U{i}',[raw,'GND',out] if p else ['GND',raw,out]);assign(f'C{i+4}',[out,'GND'] if p else ['GND',out]);assign(f'C{i+10}',[out,'GND']);assign(f'C{i+16}',[raw,'GND'] if p else ['GND',raw]);assign(f'D{i}',[raw,out] if p else [out,raw]);assign(f'D{i+6}',[out,'GND'] if p else ['GND',out]);assign(f'J{i+1}',[out,'GND'])
 assert actual==expected, {k:(expected.get(k),actual.get(k)) for k in expected.keys()|actual.keys() if expected.get(k)!=actual.get(k)}
 print(f'PASS {mode}: {len(vals)} symbols, {len(pins)} pin/net mappings, {len(netnames)} nets, {len(wires)} wires, {len(labels)} labels')
 return actual,vals
if __name__=='__main__':
 a,v=check('labels');b,w=check('wired');assert a==b and v==w;print('PASS: exact equivalence of both schematics; wired names unique');(ROOT/'analysis'/'verified_netlist.json').write_text(json.dumps(a,indent=2))
