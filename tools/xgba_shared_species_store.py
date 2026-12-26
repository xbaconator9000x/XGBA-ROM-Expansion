"""Target-independent content catalogue; canonical namespaced pages stored once."""
import hashlib,json
from pathlib import Path
from xgba_resource_sidecar import load_manifest,iter_resource_chunks
from xgba_expansion_trainer_pages import private_create
STORE='xgba-shared-species-v1'
def identity(rows):
    logical=sorted((r['id'],r['length'],r['sha256']) for r in rows)
    sha=hashlib.sha256(json.dumps(logical,separators=(',',':')).encode()).hexdigest()
    return dict(id=STORE,sha256=sha)
def build(pages,output):
    output=Path(output);output.mkdir(mode=0o700,parents=False)
    blob=output/'resources.bin';manifest=output/'manifest.json';rows=[];seen={};at=32*1024*1024
    with private_create(blob) as f:
        for key,page in sorted(pages.items()):
            digest=hashlib.sha256(page).hexdigest();k=(len(page),digest)
            if k in seen:
                offset,previous=seen[k]
                if previous!=page:raise ValueError('content-hash collision')
            else:
                offset=at;f.seek(at);f.write(page);seen[k]=(offset,page);at+=len(page)
            rows.append(dict(id=key,offset=offset,length=len(page),sha256=digest))
    with private_create(manifest,text=True) as f:json.dump(dict(format='xgba-resource-manifest',version=1,source_identity=identity(rows),data_file=blob.name,resources=rows),f,separators=(',',':'))
    return manifest
def load(path):
    m=load_manifest(path,shared_catalogue=True)
    rows=[dict(id=r.id,length=r.length,sha256=r.sha256) for r in m.resources.values()]
    expected=identity(rows)
    if (m.source_identity.id,m.source_identity.sha256)!=(expected['id'],expected['sha256']):raise ValueError('shared catalogue identity mismatch')
    return m
