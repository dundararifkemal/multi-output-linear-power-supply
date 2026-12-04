"""Numerical circuit-level screening model (not a manufacturer regulator macromodel).
Two independent half-secondary magnitude models with full-wave rectifier, reservoir,
local capacitors, finite source resistance, dropout-limited pass current, resistive loads,
reverse-current diodes and polarity clamps. No cross-rail load or mutual transformer model.
"""
from pathlib import Path
from dataclasses import dataclass,replace
import csv,json
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent; OUT=R.parent/'analysis'; DOC=R.parent/'docs'; VSET=np.array([5.,12.,15.]); DT=3.0; ROUT=.25; ILIM=.25; IQ=.006; VF=.8; RD=.15; CO=10.1e-6
@dataclass(frozen=True)
class Scenario:
 name:str; vac:float; c_factor:float; rs:float; i_load:float; ambient:float=40.; step:bool=False
SC=[Scenario('nominal_50mA',18,1,1.5,.05),Scenario('low_line_50mA',16.2,.8,2.5,.05),Scenario('high_line_50mA',19.8,.8,1.5,.05),Scenario('stress_100mA',16.2,.8,2.5,.10),Scenario('load_step_5_to_50mA',18,1,1.5,.05,step=True),Scenario('legacy_12VAC_50mA',12,.8,2.5,.05)]
def current(t,z,s):
 # state [positive raw, positive 5/12/15, negative raw magnitude, negative 5/12/15 magnitudes]
 x=z.reshape(2,4); raw=x[:,0]; y=x[:,1:]; source=s.vac*np.sqrt(2)*abs(np.sin(2*np.pi*50*t));
 rect=np.maximum(0,(source-VF-raw)/(s.rs+RD)); target=np.minimum(VSET,np.maximum(0,raw[:,None]-DT));
 ip=np.clip((target-y)/ROUT,0,ILIM); rev=np.maximum(0,(y-raw[:,None]-.75)/.4); clamp=np.maximum(0,(-y-.75)/.4)
 idle=IQ*np.clip(raw/2,0,1); load=s.i_load if not s.step or t>=.15 else .005; il=y*load/VSET
 return rect,ip,rev,clamp,idle,il

def deriv(t,z,s):
 rect,ip,rev,clamp,idle,il=current(t,z,s); caps=np.array([2200e-6+100e-9+3*330e-9,2200e-6+100e-9+3*47e-6])*s.c_factor
 dz=np.empty((2,4));dz[:,0]=(rect-3*idle-ip.sum(axis=1)+rev.sum(axis=1))/caps;dz[:,1:]=(ip-rev+clamp-il)/(CO*s.c_factor);return dz.ravel()

def run(s,maxstep=1e-4):
 t=np.linspace(0,.4,4001); sol=solve_ivp(lambda t,y:deriv(t,y,s),(0,.4),np.zeros(8),method='BDF',rtol=2e-7,atol=1e-8,max_step=maxstep,t_eval=t);assert sol.success,sol.message
 return sol.t,sol.y.T.reshape(-1,2,4)

def summarize(s,t,x):
 idx=t>=.35; rows=[]
 for k,sgn in enumerate(('+','-')):
  raw=x[idx,k,0]
  for j,v in enumerate(VSET):
   y=x[idx,k,j+1]; i=y*s.i_load/v; p=(raw-y)*i+raw*IQ; tj=s.ambient+50*p.mean(); rows.append(dict(scenario=s.name,rail=f'{sgn}{v:g}V',raw_min_V=raw.min(),raw_max_V=raw.max(),raw_ripple_V=np.ptp(raw),out_min_magnitude_V=y.min(),out_max_magnitude_V=y.max(),output_error_pct=100*np.max(abs(y-v))/v,mean_loss_W=p.mean(),estimated_Tj_C=tj,headroom_pass=bool(raw.min()>=v+DT),screen_pass=bool(np.max(abs(y-v))/v<=.05 and raw.min()>=v+DT and tj<=100)))
 return rows

def main():
 results=[]; waves={}
 for s in SC:
  t,x=run(s); results.extend(summarize(s,t,x));waves[s.name]=(t,x);print(s.name,'raw minima',x[t>=.35,:,0].min(axis=0).round(3),'max errors',max(r['output_error_pct'] for r in results[-6:]).__round__(3))
 with (OUT/'simulation_summary.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=results[0].keys());w.writeheader();w.writerows(results)
 for key in ('nominal_50mA','low_line_50mA','load_step_5_to_50mA','legacy_12VAC_50mA'):
  t,x=waves[key];np.savetxt(OUT/(key+'_waveforms.csv'),np.column_stack([t,x[:,0,:],-x[:,1,:]]),delimiter=',',header='time_s,raw_pos,V5_pos,V12_pos,V15_pos,raw_neg,V5_neg,V12_neg,V15_neg',comments='')
 # independent convergence check: halve integrator max step and compare steady outputs and raw minimum
 t,x=waves['nominal_50mA'];tt,xx=run(SC[0],5e-5);diff=np.max(abs(x[t>=.35]-xx[tt>=.35]));assert diff<.01,diff
 # energy/charge balance over integer periods from stored state derivative, away from startup and steps.
 idx=t>=.35; ds=np.array([deriv(ti,xi.ravel(),SC[0]).reshape(2,4) for ti,xi in zip(t[idx],x[idx])]);delta=x[idx][-1]-x[idx][0];res=np.max(abs(np.trapezoid(ds,t[idx],axis=0)-delta));assert res<.06,res
 # analytical expected output under full headroom (resistive load, Rout model)
 expected=VSET/(1+ROUT*SC[0].i_load/VSET);assert np.max(abs(x[idx,:,1:]-expected))<.005
 assert all(r['headroom_pass'] for r in results if r['scenario']=='nominal_50mA')
 assert any(not r['headroom_pass'] for r in results if r['scenario']=='legacy_12VAC_50mA' and '15V' in r['rail'])
 text=f'PASS: six scenarios, six rails each; nominal outputs agree with analytical regulated-state formula within 5 mV.\nPASS: max-step halving difference {diff:.6f} V in final 50 ms.\nPASS: integrated KCL state residual {res:.6f} V (sampled 0.1 ms).\nPASS: nominal has headroom; legacy 12 VAC correctly fails 15 V headroom.\nLIMITATIONS: no vendor model, loop stability, EMI, short-circuit thermal or hardware validation.\n';(OUT/'simulation_checks.txt').write_text(text);print(text)
 plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
 for key,title in [('nominal_50mA','Nominal • 18-0-18 V AC • 50 mA per output'),('low_line_50mA','Low line • 16.2-0-16.2 V AC • 50 mA per output'),('legacy_12VAC_50mA','Comparison • 12-0-12 V AC • 50 mA per output'),('load_step_5_to_50mA','Load step • 5 to 50 mA per output')]:
  t,x=waves[key];fig,ax=plt.subplots(figsize=(10,5.2),layout='constrained');ax.plot(t*1000,x[:,0,0],label='Raw +',lw=1,ls='--');ax.plot(t*1000,-x[:,1,0],label='Raw −',lw=1,ls='--');
  for j,v in enumerate(VSET):
   ax.plot(t*1000,x[:,0,j+1],label=f'+{v:g} V',lw=1.25);ax.plot(t*1000,-x[:,1,j+1],label=f'−{v:g} V',lw=1.25)
  ax.set(title=title,xlabel='Time (ms)',ylabel='Voltage (V)');ax.grid(alpha=.25);ax.legend(ncol=4,fontsize=9,loc='lower center');fig.savefig(DOC/(key+'.png'),dpi=170);plt.close(fig)
if __name__=='__main__':main()
