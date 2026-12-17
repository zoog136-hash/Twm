import hashlib,json,os,re,zipfile
from pathlib import Path
with zipfile.ZipFile(Path(os.environ['RUNNER_TEMP'])/'a2.zip') as z:
    for member in z.namelist():
        if not member.endswith('/original_ui.json'):continue
        raw=z.read(member)
        print("INDEX",member,len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        if len(raw)<10000000:continue
        data=json.loads(raw)
        for key in ['scenes','layout_sources']:
            names=[n for n in data.get(key,{}) if isinstance(n,str)]
            print("ROUTES",key,len(names),[n for n in names if re.search(r'(Virtual|Joystick|MovePad|PadMove|Pad_|_Pad|Control.*Option|Option.*Control|DominationStone.*(All|Dismantle)|WnB|Schedule.*Report|Map_Tab_Dungeon)',n,re.I)][:32],flush=True)
        for name in ['DominationStone_All','DominationStone_Tab_Dismantle','DominationStone_DismantleBox','Map_Tab_Dungeon']:
            for key,expected in data.get('scenes',{}).items():
                if not key.endswith('/'+name+'.csb'):continue
                for m in re.finditer(re.escape(('"' + key + '"').encode())+rb'\s*:\s*(?=\{)',raw):
                    start=m.end()
                    try:
                        obj,end=json.JSONDecoder().raw_decode(raw[start:start+6000000].decode('utf8','ignore'))
                        if obj!=expected:continue
                        span=raw[start:start+len(raw[start:start+6000000].decode('utf8','ignore')[:end].encode())]
                        assert json.loads(span)==expected
                        print("SPAN",key,start,len(span),hashlib.sha256(span).hexdigest(),obj.get('_source_sha256'),list(obj)[:12],flush=True)
                        paths=re.findall(rb'"path"\s*:\s*"([^"]+)"',span)
                        print('LINKS',key,[p.decode() for p in set(paths) if b'.csb' in p or b'Map' in p][:22],flush=True)
                    except ValueError:continue
        del data
