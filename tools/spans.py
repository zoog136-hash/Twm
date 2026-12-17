import hashlib,json,os,re,zipfile
from pathlib import Path
import sys
with zipfile.ZipFile(sys.argv[1]) as z:
    print("PARSE",[(k,z.getinfo(k).file_size) for k in z.namelist() if 'DominationStone_Tab_Dismantle' in k or 'Pad_Position' in k])
    for member in z.namelist():
        if member.endswith("/tables/source.zip"):
            import io
            with zipfile.ZipFile(io.BytesIO(z.read(member))) as t:
                read=lambda k:json.loads(t.read("content/"+k+".json"))['rows']
                a={v["AssetId"]:v["FilePath"] for v in read("AssetView")}
                print("SPECIAL",[(v["ID"],a.get(v["AssetID"])) for v in read("UIMapSpecialImageInfo")])
                print("STATIC",[(v.get("Key"),list(v.keys())) for v in read("UIStaticTextData_Korean") if '버추얼 패드 위치 이동' in str(v)][:5])
        if not member.endswith('/original_ui.json'):continue
        raw=z.read(member)
        print("INDEX",member,len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        if len(raw)<10000000:continue
        data=json.loads(raw)
        print("STONE",data.get("incomplete_source_scenes",{}).get('UI/DominationStone/DominationStone_Tab_Dismantle.csb'))
        print("MAPS",[p for p in data.get('files',{}) if re.search('WorldMap|WnB|FlatMap',p,re.I)][:18])
        print("FILES", {k:{i:r.get(i) for i in ["sha256","size","width","height","bytes"]} for k,r in data.get("files",{}).items() if 'Img_Bg_Red' in k or 'Hud_Pad_BtnOn' in k})
        print("CONTAINS",raw.count(b'42f2c79f1e253c38b09dd4cf2eaac67b7fe2acea1c6b10067d50d247f0e8c778'),[k for k in data if b'DominationStone_Tab_Dismantle' in json.dumps(data[k],ensure_ascii=False).encode()])
        for key in ['scenes','layout_sources']:
            names=[n for n in data.get(key,{}) if isinstance(n,str)]
            print("ROUTES",key,len(names),[n for n in names if re.search(r'(Virtual|Joystick|MovePad|PadMove|Pad_|_Pad|Control.*Option|Option.*Control|DominationStone.*(All|Dismantle)|WnB|Schedule.*Report|Map_Tab_Dungeon)',n,re.I)][:32],flush=True)
        for name in ['Hud_V_Pad_Position','MainFloatingScene']:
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
                        def walk(n):
                            o=n.get("options",{})
                            v=o.get("widgetOptions",o.get("nodeOptions",o))
                            print('NODE',n.get('_offset'),n.get('classname'),v.get('name'),v.get('position'),v.get('size'),v.get("touchEnabled"),v.get("callBackName"),str(o.get('text',''))[:58],o.get('fileName'),flush=True)
                            for c in n.get('children',[]):walk(c)
                        walk(obj['nodeTree'])
                        print("REF",key,sorted(set(re.findall(rb'"(?:path|plistFile|fileName)"\s*:\s*"([^"]+)"',span)))[:55],flush=True)
                    except ValueError:continue
        del data
