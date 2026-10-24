import runpy,os,json
from PIL import Image,ImageFilter
# Không chạy __main__ của probe; definitions và sweep cơ sở được chạy nhưng stdout chuyển vào RAM.
import contextlib,io
with contextlib.redirect_stdout(io.StringIO()):d=runpy.run_path('tests/fixtures/a4-frame-review/qa_frame_score_probe.py')
assets=d['assets'];refs=d['refs'];m=d['m'];capture=d['capture'];rows=[]
for name,im in assets.items():
 cap=capture(im,1280,576,90)
 for off in (-2,-1,-.5,.5,1,2):
  warped=cap.transform(cap.size,Image.Transform.AFFINE,(1,0,off,0,1,off),resample=Image.Resampling.BILINEAR)
  v=m.xam(warped);scores={n:m.khop(v,r) for n,r in refs.items()};rank=sorted(scores,key=lambda n:(-scores[n],n));gap=scores[rank[0]]-scores[rank[1]]
  rows.append(dict(actual=name,offset_pixels=off,best=rank[0],score=scores[rank[0]],correct_score=scores[name],gap=gap,gate=scores[rank[0]]>=.9999 and gap>=.0001))
print(json.dumps(dict(synthetic_only=True,cases=len(rows),correct_best=sum(r['best']==r['actual'] for r in rows),accepted=sum(r['gate'] for r in rows),wrong_accepted=[r for r in rows if r['gate'] and r['best']!=r['actual']],wrong_best=[r for r in rows if r['best']!=r['actual']],rejected_correct=sum(r['best']==r['actual'] and not r['gate'] for r in rows)),indent=2))
