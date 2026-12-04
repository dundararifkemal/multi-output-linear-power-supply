from pathlib import Path
import sys, json, math
from collections import defaultdict, Counter
from shapely.geometry import Point, LineString, box
from check_schematics import parse,children,child
R=Path(__file__).resolve().parents[1]; N={k:v for k,v in json.loads((R/'analysis/verified_netlist.json').read_text()).items() if not k.startswith('#')}
p=Path(sys.argv[1]); s=parse(p.read_text()); net={int(n[1]):n[2] for n in children(s,'net')}; edge=next(x for x in children(s,'gr_rect') if child(x,'layer')[1]=='Edge.Cuts'); W,H=map(float,child(edge,'end')[1:3]); body={};padmap={};pads=[];tracks=[];mounts=[];holes=[];placement={};models=0
xy=lambda n:tuple(map(float,n[1:3]))
for f in children(s,'footprint'):
 ref=next(x[2] for x in children(f,'fp_text') if x[1]=='reference');at=child(f,'at');x,y=xy(at);a=float(at[3]) if len(at)>3 else 0;assert a in (0,180);k=1 if a==0 else -1
 def tr(n):u,v=xy(n);return (round(x+k*u,6),round(y+k*v,6))
 if ref.startswith('H'):
  pad=child(f,'pad');dr=float(child(pad,'drill')[1])/2;assert dr==1.6;point=Point(tr(child(pad,'at')));mounts.append(point);holes.append((ref,point,dr));continue
 placement[ref]=(x,y,a); models+=bool(children(f,'model'))
 cr=next(q for q in children(f,'fp_rect') if child(q,'layer')[1]=='F.CrtYd'); u,v=tr(child(cr,'start')),tr(child(cr,'end'));body[ref]=box(min(u[0],v[0]),min(u[1],v[1]),max(u[0],v[0]),max(u[1],v[1]))
 for pp in children(f,'pad'):
  assert pp[3]=='circle';key=ref+':'+pp[1];n=net[int(child(pp,'net')[1])];assert child(pp,'net')[2]==n and key not in padmap;padmap[key]=n
  c=Point(tr(child(pp,'at')));r=float(child(pp,'size')[1])/2;dr=float(child(pp,'drill')[1])/2;assert r-dr>=.14;holes.append((key,c,dr));pads.append((key,n,c,r,{0,1}))
assert padmap==N;assert len(mounts)==4
for i,t in enumerate(children(s,'segment')):
 a,b=xy(child(t,'start')),xy(child(t,'end')); assert a!=b;n=net[int(child(t,'net')[1])]; l=0 if child(t,'layer')[1]=='F.Cu' else 1; w=float(child(t,'width')[1]);minw=.8;assert w>=minw-1e-8;tracks.append((f'T{i}',n,LineString([a,b]),w/2,{l}))
assert not children(s,'via'); objects=pads+tracks;parent=list(range(len(objects)))
def root(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
clear=100;pad_clear=100;trace_clear=100;trace_pad_clear=100;body_gap=100;heat_gap=100;edge_min=100;washer=100;pair=0;layer_count=Counter();length=defaultdict(float)
for key,n,g,r,l in tracks:layer_count[next(iter(l))]+=1;length[n]+=g.length
for i,(key,n,g,r,l) in enumerate(objects):
 a,b,c,d=g.bounds;e=min(a-r,b-r,W-c-r,H-d-r);edge_min=min(edge_min,e);assert e>=1.0-1e-8,(key,e)
 for m in mounts:
  dist=g.distance(m)-r-3.5;washer=min(washer,dist);assert dist>=.7-1e-8,(key,dist)
 for j,(k,n2,g2,r2,l2) in enumerate(objects[:i]):
  if not l&l2:continue
  pair+=1; d=g.distance(g2)-r-r2
  if n==n2 and d<=1e-7:parent[root(i)]=root(j)
  if n!=n2:
   clear=min(clear,d);is_t=i>=len(pads);is_t2=j>=len(pads)
   if is_t and is_t2:trace_clear=min(trace_clear,d)
   elif is_t or is_t2:trace_pad_clear=min(trace_pad_clear,d)
   else:pad_clear=min(pad_clear,d)
   assert d>=(.90 if is_t or is_t2 else .50)-2e-6,(key,k,n,n2,d)
roots=defaultdict(set)
for i,(_,n,*_) in enumerate(objects):roots[n].add(root(i))
assert all(len(v)==1 for v in roots.values()),{n:len(v) for n,v in roots.items()}; assert len(roots)==11
for i,(key,c,r) in enumerate(holes):
 assert min(c.x-r,c.y-r,W-c.x-r,H-c.y-r)>=.5
 for key2,d,s in holes[:i]: assert c.distance(d)-r-s>=.35-1e-8,(key,key2)
for ref,b in body.items():
 assert b.bounds[0]>=0 and b.bounds[1]>=0 and b.bounds[2]<=W and b.bounds[3]<=H,(ref,b.bounds)
 for other,c in body.items():
  if ref<other:
   d=b.distance(c);body_gap=min(body_gap,d);assert d>=3.0-1e-7,(ref,other,d)
 for m in mounts:assert b.distance(m)>=3-1e-8,(ref,'mount')
edge_ports={};heat={}
for ref,(x,y,a) in placement.items():
 if ref.startswith('J'):
  gap=y-4.6 if a==180 else H-y-4.6;assert 0<=gap<=1.5,(ref,gap); assert (y< H/2 and a==180) or (y>H/2 and a==0); edge_ports[ref]=round(gap,3)
  # Wire access extends straight from the cable mouth to board edge, not through other parts.
  x0,_,x1,_=body[ref].bounds;c=box(x0,0 if a==180 else y+4.6,x1,y-4.6 if a==180 else H)
  for other,b in body.items():
   if other!=ref:assert c.intersection(b).area<1e-8,(ref,'access',other)
 if ref.startswith('U'):
  cx=x+(-2.54 if a==180 else 2.54);y0,y1=(y+3.2,y+13.2) if a==180 else (y-13.2,y-3.2);env=box(cx-10,y0,cx+10,y1);heat[ref]=env.bounds
  for other,b in body.items():
   if other!=ref:
    d=env.distance(b);heat_gap=min(heat_gap,d);assert d>=3.0-1e-7,(ref,'thermal envelope',other,d)
assert len(edge_ports)==7 and len(heat)==6
# Note: check of native zone fill, actual heatsink, silk, CAD syntax/ERC/DRC still pending.
widths=defaultdict(set)
for _,n,_,r,_ in tracks:widths[n].add(round(r*2,6))
assert all(len(v)==1 for v in widths.values()),widths
assert all(next(iter(v))==(2.0 if n in ('AC1','AC2') else 1.3 if n in ('GND','VRAW_POS','VRAW_NEG') else 1.2) for n,v in widths.items())
print('PASS: one constant specified width per net',dict(widths))
print(f'PASS: pad-to-pad min {pad_clear:.3f} mm, track-to-pad min {trace_pad_clear:.3f} mm, track-to-track min {trace_clear:.3f} mm, courtyard-to-courtyard min {body_gap:.3f} mm, heatsink envelope to other courtyards min {heat_gap:.3f} mm.')
print(f'PASS: {len(padmap)} pads match both schematic netlists; {len(roots)} nets independently connected before any zone fill.')
print(f'PASS: {pair} same-layer pairs; min copper clearance {clear:.3f} mm; edge {edge_min:.3f} mm; washer envelope {washer:.3f} mm.')
print(f'PASS: {len(body)} footprint courtyards; {len(holes)} drilled holes; {len(mounts)} mounting holes.')
print(f'PASS: {len(edge_ports)} outward-facing terminal blocks; physical cable face {min(edge_ports.values())}–{max(edge_ports.values())} mm from board edge; cable approach unobstructed.')
print(f'PASS: six 20 x 10 mm provisional heatsink plan envelopes clear of other component courtyards (not a real heatsink fit test).')
print(f'PASS: {len(tracks)} track segments; F.Cu {layer_count[0]}, B.Cu {layer_count[1]}; total {sum(length.values()):.2f} mm; model path references on {models}/{len(body)} footprints.')
print('NOT RUN: native KiCad ERC/DRC, 3D model loading, native zone fill, fabrication/thermal or real hardware checks. Local land patterns are not downloaded official footprints.')
if len(sys.argv)>2:Path(sys.argv[2]).write_text(json.dumps(dict(width=W,height=H,components=len(body),pads=len(padmap),nets=len(roots),segments=len(tracks),top_tracks=layer_count[0],bottom_tracks=layer_count[1],total_track_mm=sum(length.values()),length_by_net=dict(length),clearance_mm=clear,pad_clearance_mm=pad_clear,track_pad_clearance_mm=trace_pad_clear,track_track_clearance_mm=trace_clear,courtyard_gap_mm=body_gap,heatsink_gap_mm=heat_gap,edge_mm=edge_min,washer_mm=washer,pair_checks=pair,edge_ports=edge_ports,heatsink_envelopes=heat,models=models),indent=2))
