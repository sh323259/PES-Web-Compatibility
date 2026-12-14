"""Transfer only PES user-created save files between isolated local OPFS sessions."""
import base64
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

DIRECTORY = "bottleship/games/app-local.probe.phase50/overlay/C/KONAMI/Pro Evolution Soccer 2013/save"
LIMIT = 32 * 1024 * 1024
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\.bin", re.ASCII | re.I)
READ = r"""async ([path,limit])=>{
    let dir=await navigator.storage.getDirectory();
    try {
        for(const part of path.split('/')) dir=await dir.getDirectoryHandle(part);
    } catch(e){if(e.name==='NotFoundError')return [];throw e}
    const rows=[];
    let total=0;
    for await (const [name,h] of dir.entries()){
        if(h.kind!=='file'||!(/^[a-z][a-z0-9_-]{0,63}\.bin$/i.test(name)))continue;
        const file=await h.getFile();
        if(!file.size || (total+=file.size)>limit)throw Error('Invalid save size');
        const b=new Uint8Array(await file.arrayBuffer());
        rows.push([name,b.toBase64()]);
    }
    return rows;
}"""
WRITE = """async ([path,rows])=>{
    let dir=await navigator.storage.getDirectory();
    for(const part of path.split('/')) dir=await dir.getDirectoryHandle(part,{create:true});
    for(const [name,data] of rows){
        const h=await dir.getFileHandle(name,{create:true});
        const w=await h.createWritable();
        await w.write(Uint8Array.fromBase64(data));
        await w.close();
    }
}"""


def validate(rows):
    total = 0
    names = set()
    for name, encoded in rows:
        if not NAME.fullmatch(name) or name.lower() in names:
            raise ValueError("Invalid save name")
        names.add(name.lower())
        data = base64.b64decode(encoded, validate=True)
        total += len(data)
        if not data or total > LIMIT:
            raise ValueError("Invalid save size")
    return total


def snapshot(page, path):
    rows = page.evaluate(READ, [DIRECTORY, LIMIT])
    size = validate(rows)
    if not rows:
        return 0
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
        json.dump(rows, tmp)
    Path(tmp.name).replace(path)
    return size


def restore(page, path):
    path = Path(path)
    if not path.exists():
        return 0
    rows = json.loads(path.read_text(encoding="ascii"))
    size = validate(rows)
    page.evaluate(WRITE, [DIRECTORY, rows])
    if sorted(page.evaluate(READ, [DIRECTORY, LIMIT])) != sorted(rows):
        raise ValueError("Save restore mismatch")
    return size
