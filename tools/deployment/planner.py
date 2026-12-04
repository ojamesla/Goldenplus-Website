import argparse, hashlib, json, pathlib, re, subprocess
ROOTS={'about.html','article.html','bde.html','index.html','news.html','product.html','products.html','favicon.ico','data/products.json'}
PREFIXES={'assets/css/':{'.css'},'assets/js/':{'.js'},'assets/docs/':{'.pdf'},'assets/images/':{'.webp','.png','.jpg','.jpeg','.ico','.svg'}}
def policy(p):
 if not p or '\\' in p or ':' in p or p.startswith('/') or any(x in ('','.','..') for x in p.split('/')) or any(ord(c)<32 or ord(c)==127 for c in p):return 'reject'
 if p.casefold()=='data/news.json' or p.casefold().startswith(('assets/images/news/','news/')):return 'protected'
 if p in ROOTS:return 'allow'
 for prefix,ext in PREFIXES.items():
  if p.startswith(prefix) and pathlib.PurePosixPath(p).suffix in ext:return 'allow'
 return 'review'
def digest(b):return hashlib.sha256(b).hexdigest()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args],timeout=60)
def inventory(repo,rev):
 if not re.fullmatch('[0-9a-f]{40}',rev):raise ValueError('full commit SHA required')
 if git(repo,'cat-file','-t',rev).strip()!=b'commit':raise ValueError('not a commit')
 out={}; seen=set()
 for entry in git(repo,'ls-tree','-rz',rev).split(b'\0'):
  if not entry:continue
  meta,path=entry.split(b'\t',1);mode,kind,blob=meta.decode().split();p=path.decode('utf-8','strict')
  if p.casefold() in seen:raise ValueError('case collision')
  seen.add(p.casefold())
  if mode not in ('100644','100755') or kind!='blob' or policy(p)=='reject':raise ValueError('unsafe tree entry')
  b=git(repo,'cat-file','blob',blob)
  if hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()!=blob:raise ValueError('blob mismatch')
  out[p]={'sha256':digest(b),'bytes':len(b),'blob':blob,'mode':mode}
 return out
def plan(base,target):
 out=[]
 for p in sorted(set(base)|set(target)):
  a,b=base.get(p),target.get(p)
  if a==b:continue
  c=policy(p)
  if c=='reject':raise ValueError('unsafe path')
  action='protected' if c=='protected' else 'review-delete' if b is None else 'review' if c!='allow' or (a and a['mode']!=b['mode']) or b['mode']!='100644' else 'candidate-add' if a is None else 'candidate-update'
  out.append({'path':p,'action':action,'before':a,'after':b})
 return out
def build(repo,base,target):
 a,b=inventory(repo,base),inventory(repo,target)
 changes=plan(a,b)
 return {'schema':1,'mode':'offline-only','base':base,'target':target,'target_manifest':b,'changes':changes,'production_diff_verified':False,'execution_authorized':False,'rollback':{'status':'blocked-pending-current-production-snapshot','requirements':['verified current private production backup','actual changed-file inventory','explicit approval'],'paths':[{'path':x['path'],'operation':'restore verified pre-release bytes if existing; otherwise separately approved exact-path cleanup','production_before_sha256':None} for x in changes if x['action'] in ('candidate-add','candidate-update')]}}
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--repo',required=True);ap.add_argument('--base',required=True);ap.add_argument('--target',required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
 result=build(a.repo,a.base,a.target)
 p=pathlib.Path(a.output)
 with p.open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
 print('PLAN_SHA256',digest(p.read_bytes()))
