import os,json,hashlib,zipfile,subprocess,sys,shutil
from pathlib import Path
tmp=Path(os.environ["RUNNER_TEMP"])
inp=tmp/"recovered"
inp.mkdir(exist_ok=True)
sha=lambda b:hashlib.sha256(b).hexdigest()
def part(i,d):
    out=tmp/"input-component.zip"
    with out.open("wb") as stream:
        subprocess.run(["gh","api","repos/zoog136-hash/Twm/releases/assets/"+str(i),"-H","Accept: application/octet-stream"],stdout=stream,check=True)
    with out.open("rb") as handle:assert hashlib.file_digest(handle,"sha256").hexdigest()==d
    return out
old=part(865865433,"c6e7f0383d7078314f50a928530c87da7b9f4d33f9b328e7197f2b7560ee9b2a")
with zipfile.ZipFile(old) as z:
    expected="5cfa18bb592e9aeacbf1a2ea2a6a79e706c006c4b6318a9b10cf38da980b5be2"
    raw=next((v for v in (z.read(m) for m in z.namelist() if m.endswith("/original_ui.json")) if sha(v)==expected),None)
    print("OLD",raw is not None,flush=True)
    if raw:(tmp/"old-manifest.json").write_bytes(raw)
files={}
for i,d,size in [[865864315,"cb584f2489bfb739bad6554635dbc8c87be17951889ff567c69ded42a5d2da61",442701426],[865852532,"6193a33765392551e1b205665e0d8b88fd671341a331df978108f7de5615cf96",734176515],[865852520,"eef16afd057a1ac105e021c1fc0a30d1f0cda0fbbe56554b93d342a611dc6695",743873507],[865856988,"51ea2f3f5cc7ce41cb9fb1b3470a4a620c47c83f75c1a6cb42bcba95ac63fca2",1897346892],[865857812,"a091c16530ce95fd42dd95028abc91d495c376f4cdf4d4800bfc56f5876434aa",1897586011],[865852529,"595bb0563ca743ea47f04a3a6baa86e0801e9d35a390bc529dc0f11ccd527919",1897626411],[865852519,"3ff289ed31c6ac577ad01bd3281c34c31dd670c73495841e137bcaf859b77f77",1897832348],[865852516,"ea6b1c805828ea7db70073391f093e68f60499e00cd004266f08787ca6a42f6d",1898037085]]:
    if i not in (865864315,865857812):continue
    arc=part(i,d)
    with zipfile.ZipFile(arc) as z:
        found=0
        for m in z.infolist():
            prefix='source523/ui_icons/inputs/'
            if not m.filename.startswith(prefix) or m.is_dir():continue
            name=m.filename[len(prefix):]
            p=inp/name
            assert p.resolve().is_relative_to(inp) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open("xb") as f,z.open(m) as src:shutil.copyfileobj(src,f)
            found+=1
    print("INPUT",i,found,flush=True)
    if (inp/'source-index.json').exists():
        manifest=json.loads((inp/'source-index.json').read_bytes())
        files=manifest['source_files']
        missing=0
        for k,e in files.items():
            rel=e["origin"].rsplit("/ui523/inputs/",1)[-1]
            assert (inp/rel).resolve().is_relative_to(inp)
            e["origin"]=str(inp/rel)
            if not (inp/rel).is_file():missing+=1
        print("INPUT_COUNT",len(files),missing,flush=True)
        if not missing:break
assert files
for name in ['DominationStone_Tab_Dismantle','DominationStone_DismantleBox','DominationStone_All','DominationStone_Inventory']:
    member='UI/DominationStone/'+name+'.csb'
    if member not in files:print("MISSING",name);continue
    e=files[member]
    ref=Path(e["origin"])
    print("FOUND",name,ref.is_file(),e["bytes"],e["sha256"],str(e.get("container","")).split("/")[-1],manifest.get("containers",{}).get(e.get("container",""),{}).get("files_info_version"))
    assert ref.is_file() and sha(ref.read_bytes())==e['sha256']
assert not missing
(tmp/'restored.json').write_text(json.dumps(manifest))
