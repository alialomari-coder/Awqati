"""Retain and inspect the built review candidate and inventory its features."""
from pathlib import Path, PurePosixPath
import ast, hashlib, json, re, shutil, zipfile, time, tracemalloc, gc, sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'reports/final-review'
DELIVERY=ROOT/'delivery-local/final-review'

def main():
    DELIVERY.mkdir(exist_ok=True,parents=True)
    package=DELIVERY/'awqati-8.2.14.nvda-addon';built=ROOT/'dist'/package.name
    shutil.copyfile(built,package)
    with zipfile.ZipFile(package) as z,zipfile.ZipFile(ROOT/'delivery-local/sound-unified/awqati-8.2.14-dev20261208.2.nvda-addon') as old:
        names=z.namelist();assert len(names)==len(set(names)) and z.testzip() is None
        suspicious=[];compiled=0
        for name in names:
            parts=PurePosixPath(name).parts
            assert not PurePosixPath(name).is_absolute() and '..' not in parts
            assert not set(parts)&{'tests','tools','reports','logs','scratchpad','__pycache__','.git'}
            assert not name.endswith(('.pyc','.pyo','.log','.bak','.pot'))
            data=z.read(name)
            if name.endswith('.py'):compile(data,name,'exec');compiled+=1
            if name.endswith(('.py','.ini','.json','.txt','.md','.html','.po')):
                text=data.decode('utf8',errors='replace')
                if re.search(r'gh[pousr]_[A-Za-z0-9]{25}|github_pat_[A-Za-z0-9_]{25}|C:/Users/alial|C:\\\\Users\\\\alial',text):suspicious.append(name)
        assert not suspicious,suspicious
        audio=[n for n in names if n.endswith(('.wav','.mp3'))]
        assert len([n for n in audio if n.endswith('.mp3')])==121
        assert len([n for n in audio if n.endswith('.wav')])==12
        assert all(z.read(n)==old.read(n) for n in audio)
        catalog=json.loads(z.read('globalPlugins/awqati/data/sound_catalog.json'))
        for row in catalog['recordings']:
            assert hashlib.sha256(z.read('globalPlugins/awqati/sounds/official/'+row['path'])).hexdigest()==row['sha256']
        source_differences=[]
        for p in (ROOT/'addon').rglob('*'):
            if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo','.mo'):continue
            n=p.relative_to(ROOT/'addon').as_posix()
            if z.read(n)!=p.read_bytes():source_differences.append(n)
        assert not source_differences,source_differences
        changed=[n for n in names if n not in old.namelist() or z.read(n)!=old.read(n)]
        z.extractall(OUT/'candidate')
        data=dict(version='8.2.14',file=str(package),bytes=package.stat().st_size,sha256=hashlib.sha256(package.read_bytes()).hexdigest(),
            entries=len(names),pythonModulesCompiled=compiled,mp3=121,wav=12,audioUnchanged=True,sourceFilesMatch=True,
            secretAndDevelopmentPathMatches=suspicious,changedFromAcceptedTrial=changed,published=False)
    (OUT/'package-audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
    (DELIVERY/'SHA256SUMS.txt').write_text(data['sha256']+'  '+package.name+'\n','utf8')
    commands=[]
    for p in (ROOT/'addon/globalPlugins/awqati').rglob('*.py'):
        tree=ast.parse(p.read_text('utf-8-sig'))
        for node in ast.walk(tree):
            if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name.startswith('script_'):
                commands.append(dict(file=p.relative_to(ROOT).as_posix(),name=node.name,line=node.lineno,doc=ast.get_docstring(node),decorators=[ast.unparse(d) for d in node.decorator_list]))
    (OUT/'feature-command-inventory.json').write_text(json.dumps(commands,ensure_ascii=False,indent=2),'utf8')
    print(json.dumps(data,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
