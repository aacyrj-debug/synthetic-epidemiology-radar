import unittest,tempfile
from pathlib import Path
from datetime import date,timedelta
from xml.etree import ElementTree
import radar
def make(walk,sched=None,start="2026-W01",absent=(),missing=()):
    a=radar.monday(start);vis=[];coverage={}
    for i,n in enumerate(walk):
        d=a+timedelta(weeks=i);wk=radar.week_label(d.isoformat())
        if i not in missing:coverage[wk,"MA-1"]="unavailable" if i in absent else "complete"
        for j,typ in enumerate(["walk_in"]*n+["scheduled"]*((sched or [0]*len(walk))[i])):
            vis.append(dict(visit_date=d.isoformat(),patient_ref=f"SYN-P{j+1:04d}",micro_area="MA-1",icd10="J00",condition_group="respiratory",visit_type=typ))
    return vis,coverage
def result(w,s=None,**kw):return radar.analyse(*make(w,s,**kw))
class Tests(unittest.TestCase):
    def test_stable(self):self.assertFalse(result([4,5,4,6,5,4,5,5,4,5,6,5])[2])
    def test_spike(self):self.assertEqual(len(result([4]*8+[20])[2]),1)
    def test_scheduled(self):self.assertFalse(result([4]*9,[2]*8+[30])[2])
    def test_small_minimum_real(self):
        _,rs,alerts,_=result([0,1,0,0,1,0,0,1,4])
        self.assertTrue(any(r["evaluation"]=="evaluated" for r in rs));self.assertFalse(alerts)
    def test_threshold_equal_and_over(self):
        self.assertFalse(result([0]*8+[8])[2]);self.assertEqual(len(result([0]*8+[9])[2]),1)
        self.assertFalse(result([6]*8+[12])[2]);self.assertEqual(len(result([6]*8+[13])[2]),1)
    def test_missing_week_no_shift(self):
        weeks,rows,a,_=result([4]*8+[0,20],missing=(8,))
        self.assertEqual(len(weeks),10);self.assertFalse(a)
        x=next(r for r in rows if (r["week"],r["micro_area"],r["condition_group"])==("2026-W09","MA-1","respiratory"))
        self.assertIsNone(x["walk_in"]);self.assertEqual(x["coverage"],"unavailable")
    def test_incomplete_and_recovery(self):
        v,c=make([1]*19);c["2026-W09","MA-1"]="incomplete"
        w,rs,a,d=radar.analyse(v,c)
        lookup={(x["week"],x["condition_group"],x["micro_area"]):x for x in rs}
        self.assertEqual(lookup["2026-W09","respiratory","MA-1"]["evaluation"],"coverage_not_complete")
        self.assertEqual(lookup["2026-W10","respiratory","MA-1"]["evaluation"],"baseline_coverage_not_complete")
        self.assertEqual(lookup["2026-W18","respiratory","MA-1"]["evaluation"],"evaluated")
    def test_empty_complete_is_zero(self):
        _,rs,a,_=result([0]*9);self.assertTrue(any(r["evaluation"]=="evaluated" and r["walk_in"]==0 for r in rs));self.assertFalse(a)
    def test_iso_53(self):self.assertEqual(radar.calendar("2026-W52","2027-W02"),["2026-W52","2026-W53","2027-W01","2027-W02"])
    def test_fields(self):
        v,c=make([1]);base=v[0]
        for k,bad in [("visit_type","bad"),("micro_area","../"),("condition_group","<script>"),("patient_ref","name"),("visit_date","2026-02-31"),("icd10","E11")]:
            with self.subTest(k=k),self.assertRaises(ValueError):radar.analyse([{**base,k:bad}],c)
    def test_params(self):
        v,c=make([1])
        for args in [dict(baseline_weeks=0),dict(k=float("nan")),dict(min_ratio=-1),dict(min_count=-2)]:
            with self.subTest(args=args),self.assertRaises(ValueError):radar.analyse(v,c,**args)
    def test_mismatch_unavailable(self):
        v,c=make([1]);c["2026-W01","MA-1"]="unavailable"
        with self.assertRaises(ValueError):radar.analyse(v,c)
    def test_duplicate_not_dropped(self):
        v,c=make([1]);w,rs,a,d=radar.analyse(v+v,c);self.assertEqual(d,1);self.assertEqual(next(r["walk_in"] for r in rs if r["micro_area"]=="MA-1" and r["condition_group"]=="respiratory"),2)
    def test_svg_and_no_overwrite(self):
        w,rs,a,d=result([4]*8+[20]);
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"run";radar.write_output(p,w,rs,a,0,52)
            ElementTree.parse(p/"chart_MA-1_respiratory.svg")
            with self.assertRaises(ValueError):radar.write_output(p,w,rs,a,0,52)
    def test_coverage_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"coverage.csv";p.write_text("week,micro_area,status\n2026-W01,MA-1,complete\n2026-W01,MA-1,complete\n")
            with self.assertRaises(ValueError):radar.read_coverage(p)
