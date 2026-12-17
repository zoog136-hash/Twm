import json,os,hashlib,zipfile,sys,re,io
with zipfile.ZipFile(sys.argv[1]) as z:
    for member in z.namelist():
        if member.endswith('/tables/source.zip'):
            with zipfile.ZipFile(io.BytesIO(z.read(member))) as raw:
                for name in raw.namelist():
                    if 'Korean' not in name or not name.endswith('.json'):continue
                    for r in json.loads(raw.read(name)).get('rows',[]):
                        if re.search(r'(버추얼|가상|이동|방향|조작)\s*패드|패드.{0,4}위치|가상\s*조이스틱|평면\s*(지도|맵)',str(r)):
                            print("MSG",name,r.get("ID"),''.join(re.findall(r'.{0,7}(?:패드|조이스틱|평면맵).{0,35}',str(r)))[:90])
        if not member.endswith('/original_ui.json'):continue
        data=json.loads(z.read(member))
        print("ROUTES",member,[k for k in data.get('files',{}) if 'Img_Bg_Red' in k or 'Hud_Pad_BtnOn' in k],flush=True)
        for k in ['scenes','layout_sources','incomplete_source_scenes']:
            source=data.get(k,{})
            if isinstance(source,dict):
                for name,rec in source.items():
                    if 'DominationStone_Tab_Dismantle' in name:
                        print("STONE",k,name,list(rec)[:10] if type(rec)==dict else 'not dictionary')
                    if 'Hud_V_Pad_Position' in str(rec) or 'V_Pad_Move' in str(rec) or 'Btn_Pad_Position' in str(rec):
                        print("PAD",k,name,flush=True)
                        def nodes(n):
                            o=n.get("options",{})
                            v=o.get("widgetOptions",o.get("nodeOptions",o))
                            if any(k in str(v.get('name','')).lower() for k in ['pad','move','confirm','save','close','cancel','reset','apply']) or 'Pad_Position' in str(o.get('fileName')):
                                print('PADREF',n.get('_offset'),v.get('name'),v.get('position'),v.get('size'),o.get('fileName'))
                            for c in n.get('children',[]):nodes(c)
                        if isinstance(rec,dict):nodes(rec.get('nodeTree',{}))
        del data
