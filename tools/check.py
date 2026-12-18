import os, zipfile, re, hashlib, json
from pathlib import Path
for part in [1,6]:
  with zipfile.ZipFile(Path(os.environ["RUNNER_TEMP"])/f'input-{part}.zip') as z:
    print("PLAY zip",part,[n for n in z.namelist() if n.endswith("original_ui.json")])
    if 'source523/ui/original_ui.json' not in z.namelist():continue
    b=z.read('source523/ui/original_ui.json')
    assert hashlib.sha256(b).hexdigest()=='5cfa18bb592e9aeacbf1a2ea2a6a79e706c006c4b6318a9b10cf38da980b5be2'
    ui=json.loads(b)
for f in Path('scripts').rglob('*.gd'):
    for line in f.read_text().splitlines():
        if 'note_bag_acquisition(' in line or 'note_committed_acquisitions(' in line:print('PLAY acquisition',f,line.strip()[:120])
for member,s in ui['scenes'].items():
    def walk(n,k=''):
        o=n.get('options',{})
        wd=o.get('widgetOptions',o.get('nodeOptions',o))
        p=k+'/'+wd.get('name','')
        if re.search('chat|systemmessage|common_systemmessage',member,re.I) or re.search('chat|메시지|채팅|시스템',p,re.I):
            if not re.search('warzone|worldsiege|fishing|defense|siege|monsterbook',member,re.I):print("PLAY ui",member,p,n.get('_offset'),n.get('classname'),str(o.get('text',o.get('fileName','')))[:55],wd.get('visible'),wd.get('position'),wd.get('size'))
        for c in n.get('children',[]):walk(c,p)
    walk(s.get('nodeTree',{}))
