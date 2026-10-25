"""Source-only AST inventory. Không import/chạy test hoặc thay timeout."""
import ast,csv,hashlib,json,subprocess
from collections import Counter
from pathlib import Path
OWN=Path(__file__).resolve().parents[3]
ROOT=Path('/tmp/laqa-voice-flake-fa52b68')
REV='fa52b689dd29609355415bb17f9ba92208857d90'
OUT=OWN/'bench/results/voice-flake-fa52b68'
OUT.mkdir(parents=True,exist_ok=True)
prefixes=('server/brain/','server/voice/tests/','server/app/tests/','tests/')
paths=subprocess.check_output(['git','ls-tree','-r','--name-only',REV],cwd=ROOT,text=True).splitlines()
rows=[];unknown=[];pins={};files=0
def number(node,bindings):
    if isinstance(node,ast.Constant) and type(node.value) in (int,float):return node.value,'literal'
    if isinstance(node,ast.Name) and node.id in bindings:return bindings[node.id]
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
        v,b=number(node.operand,bindings)
        return ((-v if isinstance(node.op,ast.USub) else v),b) if v is not None else (None,'unresolved')
    if isinstance(node,ast.BinOp) and isinstance(node.op,(ast.Add,ast.Sub,ast.Mult,ast.Div)):
        a,ka=number(node.left,bindings);b,kb=number(node.right,bindings)
        if a is not None and b is not None:
            try:return ({ast.Add:lambda:a+b,ast.Sub:lambda:a-b,ast.Mult:lambda:a*b,ast.Div:lambda:a/b}[type(node.op)](),'constant_expression')
            except (ZeroDivisionError,OverflowError):pass
    return None,'unresolved'
for path in paths:
    if not path.endswith('.py') or not path.startswith(prefixes):continue
    raw=subprocess.check_output(['git','show',REV+':'+path],cwd=ROOT)
    tree=ast.parse(raw,filename=path)
    if not (Path(path).name.startswith('test_') or Path(path).name=='conftest.py' or
            any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name.startswith('test') for n in ast.walk(tree))):continue
    files+=1;pins[path]=hashlib.sha256(raw).hexdigest();aliases={};bindings={}
    for node in tree.body:
        if isinstance(node,ast.Import):
            for item in node.names:aliases[item.asname or item.name]=item.name
        elif isinstance(node,ast.ImportFrom):
            for item in node.names:aliases[item.asname or item.name]=(node.module or '')+'.'+item.name
        elif isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            value,basis=number(node.value,bindings)
            if value is not None:bindings[node.targets[0].id]=(value,'module_constant')
    class Visit(ast.NodeVisitor):
        def __init__(self):self.scopes=[];self.env=dict(bindings)
        def visit_FunctionDef(self,node):
            old=dict(self.env);self.scopes.append(node.name)
            args=node.args.posonlyargs+node.args.args
            for arg,default in zip(args[-len(node.args.defaults):],node.args.defaults):
                val,basis=number(default,self.env)
                if val is not None:self.env[arg.arg]=(val,'parameter_default_only')
            for arg,default in zip(node.args.kwonlyargs,node.args.kw_defaults):
                val,basis=number(default,self.env)
                if val is not None:self.env[arg.arg]=(val,'parameter_default_only')
            self.generic_visit(node);self.scopes.pop();self.env=old
        visit_AsyncFunctionDef=visit_FunctionDef
        def visit_Call(self,node):
            text=ast.unparse(node.func);parts=text.split('.')
            resolved='.'.join([aliases.get(parts[0],parts[0]),*parts[1:]])
            short=parts[-1];candidate=None;kind=None
            kw=next((k.value for k in node.keywords if k.arg=='timeout'),None)
            if short=='wait_for':
                candidate=kw if kw is not None else node.args[1] if len(node.args)>1 else None
                kind='known_wall_asyncio' if resolved=='asyncio.wait_for' else 'helper_or_timer_review'
            elif short in ('timeout','fail_after','move_on_after','settimeout','Timeout'):
                candidate=node.args[0] if node.args else kw
                kind=('known_wall_asyncio' if resolved=='asyncio.timeout' else
                      'known_wall_socket' if short=='settimeout' else 'helper_or_timer_review')
            elif kw is not None:
                candidate=kw;kind='known_wall_subprocess' if resolved.startswith('subprocess.') else 'helper_or_timer_review'
            if candidate is not None:
                value,basis=number(candidate,self.env)
                if isinstance(candidate,ast.Constant) and candidate.value is None:
                    self.generic_visit(node);return
                row=dict(file=path,line=node.lineno,function='.'.join(self.scopes),call=text,
                         timeout_expression=ast.unparse(candidate),seconds=value,value_basis=basis,
                         clock_class=kind,under_fixture_directory='fixtures/' in path)
                if value is not None and 0<=value<=5:rows.append(row)
                elif value is None:unknown.append(row)
            self.generic_visit(node)
    Visit().visit(tree)
rows.sort(key=lambda r:(r['file'],r['line']));unknown.sort(key=lambda r:(r['file'],r['line']))
value=dict(revision=REV,test_modules_examined=files,file_sha256=pins,
           threshold_s=5,classification_counts=dict(Counter(r['clock_class'] for r in rows)),
           scope='Git test-bearing Python/conftest modules in four requested scopes; no runtime inference',
           rows=rows,unresolved=unknown,
           limitations=['Parameter defaults are not proven effective arguments at each call',
                        'Helper/timer clocks need owner review; do not call all of them real wall clocks',
                        'Dynamic timeout values unresolved are listed separately, not silently assigned <=5',
                        'AST cannot prove a source call executed or not patched under mocks'])
(OUT/'wall-timeouts.json').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
with (OUT/'wall-timeouts.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(rows)
with (OUT/'wall-timeouts-unresolved.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n");w.writeheader();w.writerows(unknown)
print(json.dumps({'modules':files,'sites_le5':len(rows),'unresolved':len(unknown),
                  'classes':value['classification_counts']},ensure_ascii=False))
