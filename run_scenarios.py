"""Re-run synthetic generator with several seeds and intervention amplitudes."""
import csv,contextlib,io,json,sys
from pathlib import Path
import radar,generate_synthetic as generator
class Sink(io.StringIO):
    def __exit__(self,*a):pass
def run(seed,amplitude):
    old_open=getattr(generator,"open",None);old_signals=generator.SIGNALS;old_argv=sys.argv
    b=Sink(newline="")
    generator.open=lambda *a,**k:b
    generator.SIGNALS=[(a,g,w,round(n*amplitude)) for a,g,w,n in old_signals] if amplitude else []
    try:
      sys.argv=["generate_synthetic.py","--seed",str(seed)]
      with contextlib.redirect_stdout(io.StringIO()):generator.main()
      data=list(csv.DictReader(b.getvalue().splitlines()[1:]))
      c={(f"2026-W{w:02}",a):"complete" for w in range(1,53) for a in radar.AREAS}
      _,rows,alerts,duplicates=radar.analyse(data,c)
      injected={(a,g,w) for a,g,w,n in generator.SIGNALS if n>0}
      seen={(a["micro_area"],a["condition_group"],a["week"]) for a in alerts}
      return dict(seed=seed,amplitude=amplitude,visits=len(data),injected=len(injected),detected_injected=len(seen & injected),extra_not_injected=len(seen-injected),missed_injected=len(injected-seen),evaluated=sum(r["evaluation"]=="evaluated" for r in rows))
    finally:
      sys.argv=old_argv;generator.SIGNALS=old_signals
      if old_open is None:del generator.open
      else:generator.open=old_open
def main():
    result=[run(s,a) for s in (2024,2025,2026,2027,2028) for a in (0,0.5,1,2)]
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()

