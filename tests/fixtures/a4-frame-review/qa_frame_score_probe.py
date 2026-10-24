"""Mô phỏng 14 asset tự tạo; KHÔNG đo ảnh A06, không ghi ảnh."""
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import numpy as np
from PIL import Image
ROOT=Path(os.environ['QA_A4_FRAME_ROOT']).resolve()
spec=importlib.util.spec_from_file_location('frame_metric',ROOT/'android/tools/khop_anh_fixture.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assets={p.stem:Image.open(p).convert('RGB') for p in sorted((ROOT/'android/app/src/main/assets/a4').glob('*.png'))}
assert len(assets)==14
refs={n:m.xam(im) for n,im in assets.items()}

def capture(im,w,h,q):
    scale=min(w/im.width,h/im.height);iw,ih=round(im.width*scale),round(im.height*scale)
    l,t=(w-iw)//2,(h-ih)//2
    canvas=Image.new('RGB',(w,h));canvas.paste(im.resize((iw,ih),Image.Resampling.BILINEAR),(l,t))
    buf=io.BytesIO();canvas.save(buf,'JPEG',quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).crop((l,t,l+iw,t+ih))

rows=[]
for (w,h) in [(1280,576),(1280,720),(1280,594)]:
 for q in (60,75,85,90,95):
  for actual,im in assets.items():
   vector=m.xam(capture(im,w,h,q));scores={n:m.khop(vector,ref) for n,ref in refs.items()}
   rank=sorted(scores,key=lambda n:(-scores[n],n));best=rank[0];margin=scores[best]-scores[rank[1]]
   for intended in assets:
    # Đề xuất fail-closed: đúng tên, độc nhất, score đủ cao. Margin cần log riêng trước dùng thật.
    ok=scores[intended]>=.9999 and best==intended and margin>=.0001
    rows.append(dict(w=w,h=h,quality=q,actual=actual,intended=intended,score=scores[intended],best=best,best_score=scores[best],margin=margin,accepted=ok))
correct=[r for r in rows if r['actual']==r['intended']]
wrong=[r for r in rows if r['actual']!=r['intended']]
result=dict(source='88ad6a3d8cafded320ead4d8bd542b3b1739d092',algorithm='320x180 Rec601;1-fraction(absdiff>0.25)',threshold_proposal=dict(min_score=.9999,best_equals_expected=True,min_margin=.0001),synthetic_only=True,comparisons=len(rows),correct=len(correct),correct_accepted=sum(r['accepted'] for r in correct),wrong=len(wrong),wrong_accepted=sum(r['accepted'] for r in wrong),correct_min_score=min(r['score'] for r in correct),correct_min_margin=min(r['margin'] for r in correct),wrong_max_score=max(r['score'] for r in wrong),exceptions=[r for r in correct if not r['accepted']],closest_wrong=sorted(wrong,key=lambda r:-r['score'])[:5])
print(json.dumps(result,ensure_ascii=False,indent=2))
assert result['wrong_accepted']==0
