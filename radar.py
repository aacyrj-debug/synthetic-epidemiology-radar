"""Synthetic-only epidemiological radar, review candidate (no clinical use)."""
import argparse,csv,math,re,statistics,sys
from collections import Counter
from datetime import date,timedelta
from pathlib import Path
from xml.sax.saxutils import escape
AREAS=tuple(f"MA-{i}" for i in range(1,5))
MAPPING={"J00":"respiratory","J06.9":"respiratory","J02.9":"respiratory","A09":"gastrointestinal","I10":"chronic","E11":"chronic","M54.5":"musculoskeletal","Z34.9":"prenatal","F41.1":"mental_health","N39.0":"urinary"}
GROUPS=tuple(sorted(set(MAPPING.values())))
FIELDS=("visit_date","patient_ref","micro_area","icd10","condition_group","visit_type")
def week_label(iso):
    y,w,_=date.fromisoformat(iso).isocalendar()
    return f"{y}-W{w:02d}"
def monday(label):
    if not re.fullmatch(r"\d{4}-W\d{2}",label): raise ValueError("invalid ISO week")
    y,w=label.split("-W")
    return date.fromisocalendar(int(y),int(w),1)
def calendar(start,end):
    a,b=monday(start),monday(end)
    if b<a or (b-a).days>7*520: raise ValueError("invalid/excessive coverage range")
    return [week_label((a+timedelta(weeks=i)).isoformat()) for i in range((b-a).days//7+1)]
def read_table(path,fields):
    with open(path,encoding="utf-8-sig",newline="") as f:
        rows=csv.DictReader(l for l in f if not l.startswith("#"))
        if tuple(rows.fieldnames or ())!=fields: raise ValueError("unexpected CSV schema")
        return list(rows)
def read_visits(path):
    return read_table(path,FIELDS)
def read_coverage(path):
    rows=read_table(path,("week","micro_area","status"))
    data={}
    for r in rows:
        if None in r or r["micro_area"] not in AREAS or r["status"] not in {"complete","incomplete","unavailable"}: raise ValueError("invalid coverage")
        monday(r["week"]);key=(r["week"],r["micro_area"])
        if key in data: raise ValueError("duplicate coverage")
        data[key]=r["status"]
    if not data: raise ValueError("coverage manifest empty")
    return data
def validate_visit(r):
    if set(r)!=set(FIELDS) or any(not isinstance(v,str) or not v for v in r.values()): raise ValueError("invalid row fields")
    d=date.fromisoformat(r["visit_date"])
    if d.isoformat()!=r["visit_date"]: raise ValueError("invalid date format")
    if not re.fullmatch(r"SYN-P\d{4}",r["patient_ref"]) or r["micro_area"] not in AREAS: raise ValueError("synthetic identifiers required")
    if MAPPING.get(r["icd10"])!=r["condition_group"] or r["visit_type"] not in {"walk_in","scheduled"}: raise ValueError("invalid code/group or visit type")
def analyse(visits,coverage,baseline_weeks=8,k=3.0,min_count=8,min_ratio=2.0):
    if not isinstance(baseline_weeks,int) or not 1<=baseline_weeks<=520 or not isinstance(min_count,int) or min_count<0 or not all(math.isfinite(v) and v>=0 for v in (k,min_ratio)): raise ValueError("invalid parameter")
    for (wk,area),status in coverage.items():
        monday(wk)
        if area not in AREAS or status not in {"complete","incomplete","unavailable"}: raise ValueError("invalid coverage")
    if not coverage: raise ValueError("coverage required")
    weeks=calendar(min(w for w,a in coverage),max(w for w,a in coverage))
    count=Counter();distinct=Counter()
    for v in visits:
        validate_visit(v);wk=week_label(v["visit_date"]);area=v["micro_area"]
        if wk not in weeks: raise ValueError("visit outside declared analysis period")
        if coverage.get((wk,area))=="unavailable": raise ValueError("visit conflicts with unavailable coverage")
        count[wk,area,v["condition_group"],v["visit_type"]]+=1
        distinct[tuple(v[x] for x in FIELDS)]+=1
    duplicate_rows=sum(n-1 for n in distinct.values())
    out=[];alerts=[]
    for area in AREAS:
      for group in GROUPS:
        for i,wk in enumerate(weeks):
          status=coverage.get((wk,area),"unavailable")
          eligible=status=="complete"
          observed=count[wk,area,group,"walk_in"];scheduled=count[wk,area,group,"scheduled"]
          record={"week":wk,"micro_area":area,"condition_group":group,"coverage":status,
            "observed_walk_in":observed,"observed_scheduled":scheduled,
            "walk_in":observed if eligible else None,"scheduled":scheduled if eligible else None,
            "evaluation":"insufficient_history","baseline_median":None,"threshold":None,"signal":False}
          if not eligible: record["evaluation"]="coverage_not_complete"
          elif i>=baseline_weeks:
            preceding=weeks[i-baseline_weeks:i]
            if any(coverage.get((w,area))!="complete" for w in preceding):
                record["evaluation"]="baseline_coverage_not_complete"
            else:
                base=[count[w,area,group,"walk_in"] for w in preceding]
                med=statistics.median(base);spread=1.4826*statistics.median(abs(v-med) for v in base)
                threshold=max(med+k*spread,med+3,min_count,min_ratio*med)
                # Preserve original strict > threshold for all criteria; equality never flags.
                record.update(evaluation="evaluated",baseline_median=med,threshold=round(threshold,1),signal=observed>threshold)
                if record["signal"]:alerts.append(record)
          out.append(record)
    return weeks,out,alerts,duplicate_rows
def svg_chart(rows):
    area,group=rows[0]["micro_area"],rows[0]["condition_group"]
    title=escape(f"{area} - {group} (synthetic)")
    W,H=900,340;left=50;base=280;step=820/len(rows);top=max([r["walk_in"] or 0 for r in rows]+[r["scheduled"] or 0 for r in rows]+[1])
    p=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><title>{title}</title><rect width="900" height="340" fill="white"/><text x="50" y="20">{title}</text>']
    for i,r in enumerate(rows):
        x=left+i*step;bw=max(step/2-0.5,0.1)
        if r["coverage"]!="complete":
            p.append(f'<rect x="{x:.2f}" y="40" width="{max(step-1,0.1):.2f}" height="240" fill="#ddd"/>')
        else:
            for j,(key,col) in enumerate((("scheduled","#9ecae1"),("walk_in","#d62728" if r["signal"] else "#3182bd"))):
                hh=235*r[key]/top
                p.append(f'<rect x="{x+j*step/2:.2f}" y="{base-hh:.2f}" width="{bw:.2f}" height="{hh:.2f}" fill="{col}"/>')
        if i%4==0:p.append(f'<text x="{x:.2f}" y="300" font-size="9">{escape(r["week"])}</text>')
    p.append('<text x="50" y="325" font-size="12">Light blue: scheduled | Blue: walk-in | Red: signal | Grey: incomplete/unavailable</text></svg>')
    return "\n".join(p)
def write_output(target,weeks,records,alerts,duplicates,n):
    target=Path(target)
    if target.exists(): raise ValueError("output directory must not exist; use a new directory")
    target.mkdir(parents=True)
    with (target/"weekly_counts.csv").open("w",encoding="utf-8",newline="") as f:
      writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    counters=Counter(r["evaluation"] for r in records)
    md=["# Synthetic radar — review candidate","",f"Rows: {n}; weeks {weeks[0]}–{weeks[-1]}; signals: {len(alerts)}",f"Exact repeated rows (retained, not proven duplicates): {duplicates}",f"Evaluations: {dict(counters)}","", "Signals are not outbreak confirmations. Strict > threshold; equality not flagged.","","| Week | Area | Group | Walk-in | Scheduled | Median | Threshold |","|---|---|---|---:|---:|---:|---:|"]
    for a in alerts: md.append("| "+" | ".join(str(a[k]) for k in ("week","micro_area","condition_group","walk_in","scheduled","baseline_median","threshold"))+" |")
    (target/"alerts.md").write_text("\n".join(md)+"\n",encoding="utf-8")
    keys=sorted({(a["micro_area"],a["condition_group"]) for a in alerts})
    for area,group in keys:
      if area not in AREAS or group not in GROUPS: raise ValueError("unsafe chart label")
      (target/f"chart_{area}_{group}.svg").write_text(svg_chart([r for r in records if (r["micro_area"],r["condition_group"])==(area,group)]),encoding="utf-8")
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input");p.add_argument("--coverage",required=True);p.add_argument("--outdir",required=True)
    p.add_argument("--baseline-weeks",type=int,default=8);p.add_argument("--k",type=float,default=3);p.add_argument("--min-count",type=int,default=8);p.add_argument("--min-ratio",type=float,default=2)
    a=p.parse_args(argv);v=read_visits(a.input);w,r,l,d=analyse(v,read_coverage(a.coverage),a.baseline_weeks,a.k,a.min_count,a.min_ratio);write_output(a.outdir,w,r,l,d,len(v))
    print(f"{len(v)} synthetic rows; {len(l)} signals")
if __name__=="__main__": main()
