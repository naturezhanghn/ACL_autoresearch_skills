"""Generate one concept candidate from a fact-checked spec and style reference."""
import argparse,base64,hashlib,json,re,time
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--spec',type=Path,required=True);p.add_argument('--kind',choices=['teaser','framework'],required=True);p.add_argument('--config',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--model',default=None,help='image model identifier; overrides spec.model');a=p.parse_args()
 try:
  from openai import OpenAI
 except ImportError:
  p.error("This illustration command requires the optional openai package")
 if a.output.exists():raise SystemExit('Output already exists; choose a new candidate path')
 spec=json.loads(a.spec.read_text())[a.kind];ref=Path(spec['reference']);ref=ref if ref.is_absolute() else a.spec.parent/ref;prompt=spec['prompt'];model=a.model or spec.get('model') or 'gpt-image-2.5-flare';size=spec.get('size','1536x1024');secret=a.config.read_text();key=re.search(r'sk-[A-Za-z0-9_-]+',secret);url=re.search(r'https?://[^\s，。]+',secret)
 if not key or not url:raise SystemExit('Missing configuration fields; values withheld')
 client=OpenAI(api_key=key.group(),base_url=url.group().rstrip('/'),timeout=600,max_retries=0);start=time.monotonic();a.output.parent.mkdir(parents=True,exist_ok=True)
 try:
  with ref.open('rb')as image:
   r=client.images.edit(model=model,image=[image],prompt=prompt,n=1,size=size,quality='high',output_format='png')
  if not r.data[0].b64_json:raise ValueError('Missing encoded image')
  payload=base64.b64decode(r.data[0].b64_json)
  with a.output.open('xb')as f:f.write(payload)
  meta={'kind':a.kind,'model':model,'size':size,'elapsed_seconds':time.monotonic()-start,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'reference_sha256':hashlib.sha256(ref.read_bytes()).hexdigest(),'image_sha256':hashlib.sha256(payload).hexdigest(),'usage':r.usage.model_dump()if getattr(r,'usage',None)else None,'spec':a.spec.name,'output':a.output.name}
  a.output.with_suffix('.metadata.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({'status':'saved','kind':a.kind,'output':str(a.output)}),flush=True)
 except Exception as e:
  print(json.dumps({'status':'failed','error_type':type(e).__name__,'http_status':getattr(e,'status_code',None),'detail':'Provider body and credentials withheld'}),flush=True);raise SystemExit(1)
if __name__=='__main__':main()
