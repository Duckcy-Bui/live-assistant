from pathlib import Path
import subprocess,re,json,hashlib,sys
root=Path(sys.argv[1]);hits=[];summaries=[]
pat=re.compile(r'(?:java[/\.]net[/\.]|javax[/\.]net[/\.]|okhttp|android[/\.]webkit[/\.]WebView|java[/\.]nio[/\.]channels[/\.]Socket)')
for path in sorted(root.glob('*.dex')):
 cls=None;invoke=0;lines=0;found=[]
 with (root/(path.name+'.stderr')).open('w') as err:
  proc=subprocess.Popen(['/home/duckcy/Android/Sdk/build-tools/35.0.0/dexdump','-d',str(path)],stdout=subprocess.PIPE,stderr=err,text=True,errors='replace')
  for line in proc.stdout:
   lines+=1
   m=re.search(r"Class descriptor\s*:\s*'([^']+)'",line)
   if m:cls=m.group(1)
   if 'invoke-' in line:
    invoke+=1
    if pat.search(line):found.append({'dex':path.name,'caller_class':cls,'instruction':line.strip()})
  code=proc.wait()
  if code:raise SystemExit('dexdump_failed:'+path.name)
 hits.extend(found);summaries.append({'dex':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'lines_scanned':lines,'invoke_instructions':invoke,'network_reference_calls':len(found)})
 print(path.name,'invoke',invoke,'network_reference_calls',len(found),flush=True)
output={'dex':summaries,'calls':hits}
Path(sys.argv[2]).write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print('TOTAL_NETWORK_REFERENCE_CALLS',len(hits),'CALLER_CLASSES',sorted({str(x['caller_class']) for x in hits}),flush=True)
