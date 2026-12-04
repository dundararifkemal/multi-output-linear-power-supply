from pathlib import Path
import sys,math,json
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle,Polygon,FancyArrowPatch
from check_schematics import parse,children,child
R=Path(__file__).resolve().parents[1];board=Path(sys.argv[1]);tag=sys.argv[2];s=parse(board.read_text());net={int(n[1]):n[2] for n in children(s,'net')};edge=next(x for x in children(s,'gr_rect') if child(x,'layer')[1]=='Edge.Cuts');W,H=map(float,child(edge,'end')[1:3]);xy=lambda x:tuple(map(float,x[1:3]));parts=[];pads=[];mounts=[]
for f in children(s,'footprint'):
 ref=next(t[2] for t in children(f,'fp_text') if t[1]=='reference');v=next(t[2] for t in children(f,'fp_text') if t[1]=='value');x,y=xy(child(f,'at'));a=float(child(f,'at')[3]) if len(child(f,'at'))>3 else 0;k=1 if a==0 else -1
 def tr(n):u,v=xy(n);return x+k*u,y+k*v
 if ref.startswith('H'):mounts.append((x,y));continue
 fab=[o for o in children(f,'fp_rect') if child(o,'layer')[1]=='F.Fab'];fn=f[1].split(':')[-1]
 if fab:
  b=fab[0];p,q=tr(child(b,'start')),tr(child(b,'end'));bounds=(min(p[0],q[0]),min(p[1],q[1]),max(p[0],q[0]),max(p[1],q[1]))
 else:bounds=(x+ k*2.54-4.93,y+k*2.54-4.93,x+k*2.54+4.93,y+k*2.54+4.93)
 ps=[]
 for pp in children(f,'pad'):
  u,v0=tr(child(pp,'at'));d=float(child(pp,'size')[1]);dr=float(child(pp,'drill')[1]);n=net[int(child(pp,'net')[1])];ps.append((u,v0,d,dr,n,pp[1]));pads.append((u,v0,d,dr,n,pp[1]))
 parts.append((ref,v,fn,x,y,a,bounds,ps))
tracks=[]
for seg in children(s,'segment'):
 tracks.append((xy(child(seg,'start')),xy(child(seg,'end')),float(child(seg,'width')[1]),child(seg,'layer')[1],net[int(child(seg,'net')[1])]))
for mode in ['placement','bottom','top','combined']:
 fig,ax=plt.subplots(figsize=(13,9.4));fig.patch.set_facecolor('#f4f5f3');ax.set_facecolor('#f4f5f3');ax.add_patch(Rectangle((0,0),W,H,facecolor='#153a35',edgecolor='#0e2622',linewidth=1.5));ax.set(xlim=(-5,W+5),ylim=(H+6,-6),aspect='equal');ax.axis('off');fig.subplots_adjust(left=.025,right=.975,top=.88,bottom=.065)
 # True trace widths in data units, not arbitrary pixels.
 fig.canvas.draw();ppmm=ax.transData.transform((1,0))[0]-ax.transData.transform((0,0))[0];ptmm=ppmm*72/fig.dpi
 if mode!='placement':
  for a,b,w,l,n in sorted(tracks,key=lambda t:t[3]):
   if mode!='combined' and l!=('B.Cu' if mode=='bottom' else 'F.Cu'):continue
   ax.plot([a[0],b[0]],[a[1],b[1]],color=('#6ec0e7' if l=='B.Cu' else '#e3a662'),lw=ptmm*w,solid_capstyle='round',alpha=.95,zorder=3)
 for x,y in mounts:
  ax.add_patch(Circle((x,y),3,fc='none',ec='#9eafa6',lw=.65));ax.add_patch(Circle((x,y),1.6,fc='#f4f5f3',ec='#9eafa6',lw=.8,zorder=8))
 for ref,v,fn,x,y,a,bounds,ps in parts:
  x0,y0,x1,y1=bounds;cx,cy=(x0+x1)/2,(y0+y1)/2;w,h=x1-x0,y1-y0
  if mode=='placement':
   if fn.startswith('Terminal'):
    ax.add_patch(Rectangle((x0,y0),w,h,fc='#528775',ec='#a3c0ae',lw=.7,zorder=5));face=y0 if a==180 else y1
    ax.plot([x0,x1],[face+(1 if a==180 else -1)]*2,color='#243f37',lw=1.25,zorder=6)
    for u,v0,d,dr,n,pin in ps:
     ax.add_patch(Circle((u,v0),1.38,fc='#b9c1bd',ec='#294239',lw=.6,zorder=6));ax.plot([u-.75,u+.75],[v0+.25,v0-.25],color='#39413c',lw=.8,zorder=7)
     mouth_y=face+.15 if a==180 else face-1.1;ax.add_patch(Rectangle((u-1.35,mouth_y),2.7,.95,fc='#152f29',ec='none',zorder=6)); ax.add_patch(FancyArrowPatch((u,face),(u,-3 if a==180 else H+3),arrowstyle='-|>',mutation_scale=8,color='#c2b989',linewidth=.8,zorder=8))
     lab={'GND':'CT' if ref=='J1' else 'GND','AC1':'AC1','AC2':'AC2'}.get(n,n.replace('V','').replace('_POS','V').replace('_NEG','V'));lab=('-' if '_NEG' in n else '+' if '_POS' in n else '')+lab
     ax.text(u,y+6.5 if a==180 else y-6.5,lab,fontsize=7.5,ha='center',va='center',color='#f5f4de',fontweight='bold')
    ax.text(cx,cy-3 if a==180 else cy+3,ref,fontsize=6.5,color='#e5f0e9',ha='center',va='center',zorder=8)
    continue
   if fn.startswith('CP_') or fn=='WOG_Logical':
    ax.add_patch(Circle((cx,cy),min(w,h)/2,fc='#303b3e',ec='#a7b6ae',lw=.8,zorder=5));
    if fn.startswith('CP_'):ax.add_patch(Rectangle((cx-.8,cy-1.8),1.6,3.6,fc='#788c91',ec='none',zorder=6))
   elif fn=='TO220':
    ax.add_patch(Rectangle((x0,y0),w,h,fc='#252c2e',ec='#b0bdb6',lw=.8,zorder=5));tab=y1-.8 if a==180 else y0;ax.add_patch(Rectangle((x0,tab),w,.8,fc='#a9b6b5',ec='none',zorder=6));ax.text(cx,cy,v.replace('CV',''),fontsize=6.2,ha='center',va='center',color='#f2f3e9',zorder=7)
    hx0,hx1=x+(-2.54 if a==180 else 2.54)-10,x+(-2.54 if a==180 else 2.54)+10;hy=y+3.2 if a==180 else y-13.2;ax.add_patch(Rectangle((hx0,hy),hx1-hx0,10,fc='#abb6a0',alpha=.11,ec='#c7ccac',linestyle='--',lw=.8,zorder=4));ax.text((hx0+hx1)/2,hy+5,'HS clearance',color='#c9d3c4',fontsize=6,ha='center',va='center')
   elif fn.startswith('DO41'):
    ax.plot([x0+.4,x1-.4],[cy,cy],color='#c1ccc4',lw=.7,zorder=4);ax.add_patch(Rectangle((cx-2.6,cy-1.35),5.2,2.7,fc='#21292a',ec='#a9b6ad',lw=.7,zorder=5));ax.add_patch(Rectangle((cx-1.8 if a==0 else cx+1.2,cy-1.35),.55,2.7,fc='#ced4c9',ec='none',zorder=6))
   else:ax.add_patch(Rectangle((x0,y0),w,h,fc='#b1a17c',ec='#d1cfbd',lw=.7,zorder=5))
   ax.text(cx,y1+.6 if ref in ['C11','C13','C15'] else y0-.9,ref,ha='center',va='top' if ref in ['C11','C13','C15'] else 'bottom',fontsize=7,color='#e7eee2',zorder=8)
  else:
   ax.add_patch(Rectangle((x0,y0),w,h,fc='none',ec='#92a99d',alpha=.28,lw=.55,zorder=1))
   ax.text(cx,y0-.5,ref,ha='center',va='bottom',fontsize=6.4,color='#c4d1c7',zorder=2)
 if mode!='placement':
  for u,v,d,dr,n,pin in pads:
   ax.add_patch(Circle((u,v),d/2,fc='#d9bd78',ec='#9d8751',lw=.3,zorder=5));ax.add_patch(Circle((u,v),dr/2,fc='#132e29',ec='none',zorder=6))
 else:
  # Show exposed diode leads only; terminal and package bodies stay clean.
  for ref,v,fn,x,y,a,b,ps in parts:
   if fn.startswith('DO41'):
    for u,v0,d,dr,n,pin in ps:ax.add_patch(Circle((u,v0),.7,fc='#b5c4ba',ec='#72877c',lw=.4,zorder=7))
 ax.text(103,53,'MULTI-OUTPUT LINEAR PSU',ha='center',va='center',color='#e8eedf',fontsize=11,fontweight='bold',zorder=8)
 ax.text(103,56.5,'REV H  /  '+'COMPACT TWO-LAYER',ha='center',va='center',color='#a8bcb0',fontsize=8,zorder=8)
 ax.text(22,34,'ISOLATED AC',ha='center',color='#c7d2c4',fontsize=7.2)
 title={'placement':'Component placement & access','bottom':'Bottom copper · B.Cu','top':'Top copper · F.Cu','combined':'Combined routing'}[mode]
 fig.text(.04,.955,title,fontsize=21,fontweight='bold',color='#203932',va='top');fig.text(.04,.91,f'Rev H  |  {W:g} × {H:g} mm  |  {"Two-layer routing; upper GND + one raw supply link"}',fontsize=11,color='#53675f',va='top');fig.text(.04,.026,'Independent CAD geometry preview • not a native KiCad 3D render • heatsink boxes are reserved envelopes only',fontsize=9.5,color='#53675f');fig.savefig(R/'docs'/f'{tag}_{mode}.png',dpi=170);plt.close(fig)
