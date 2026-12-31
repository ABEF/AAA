"""Only released service bytes and explicitly selected, public fixture programs."""
from pathlib import Path
import hashlib,io,json,subprocess,sys,zipfile,ast
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
LAB=HERE.parent/'v12-backend'
PIN='525216f92a4730ffc6c468ee604545ed8db422d64fa22a6ada7db367521fe373'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def build(path):
    raw=(ROOT/'release/popl.json').read_bytes()
    if sha(raw)!=PIN:raise ValueError('release')
    allowed=json.loads(raw)['service_sha256']
    # Select runtime imports and source-bound files. Include no site,
    # authority, service settings, journal, previous state or wallet inputs.
    files={}
    for name,pin in allowed.items():
        if not (name.startswith(('frontend_api/','indexer/','zzz_ops/','keeper/','scripts/','config/factory-code-storage-'))
                and name.endswith(('.py','.json','.sol'))):continue
        src=ROOT/name
        body=src.read_bytes()
        if sha(body)!=pin or src.resolve()!=src:raise ValueError(name)
        files['runtime/'+name]=body
    for name in ('run.py','rpc.py','history.py','client.py','heads.py','endure.py'):
        src=(HERE if name in ('heads.py','endure.py') else LAB)/name
        files['fixture/rehearsal/v12-backend/'+name]=src.read_bytes()
    for name in ('profiles/fixed-artwork/src/libraries/ZZZFixedArtwork.sol',
                 'scripts/observe-production-config.py','tests_python/residual_physical_fixture.py'):
        if 'runtime/'+name not in files:files['fixture/'+name]=subprocess.check_output(['git','show','HEAD:'+name])
    def add(name):
        if not name or not name.startswith('tests_python'):return
        for key in ('tests_python/__init__.py',name.replace('.','/')+'.py'):
            if ('fixture/'+key in files or not (ROOT/key).is_file()):continue
            files['fixture/'+key]=subprocess.check_output(['git','show','HEAD:'+key])
            scan(files['fixture/'+key])
    def scan(body):
        for node in ast.parse(body).body:
            if isinstance(node,ast.Import):
                for i in node.names:add(i.name)
            elif isinstance(node,ast.ImportFrom):
                add(node.module)
                for i in node.names:add((node.module or '')+'.'+i.name)
    for name,body in list(files.items()):
        if name.startswith('fixture/') and name.endswith('.py'):scan(body)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as archive:
        for name,body in sorted(files.items()):
            if name.endswith('.py'):compile(body,name,'exec')
            archive.writestr(zipfile.ZipInfo(name),body,compress_type=zipfile.ZIP_DEFLATED)
    data=buf.getvalue()
    if len(files)>240 or len(data)>4*1024**2:raise ValueError((len(files),len(data)))
    path.mkdir()
    with (path/'lab.zip').open('xb') as handle:handle.write(data)
    index={'release':PIN,'sha256':sha(data),'bytes':len(data),'files':{n:sha(b) for n,b in sorted(files.items())}}
    with (path/'manifest.json').open('x') as handle:json.dump(index,handle)
    print(len(files),len(data),sha(data))


if __name__=='__main__':build(Path(sys.argv[1]))
