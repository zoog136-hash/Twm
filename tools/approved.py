import runpy, json, os
d = runpy.run_path("tools/validation/private_seed.py")
p = d['bundle']
assert d['stats']['files'] == 445 and d['stats']['archives'] == 1
assert d['file_sha'](p/'twilight523-startup-01.zip') == 'bd1ea6939c4dc3ac645d18066b3efb1abc56e478edf575272e4d7a6c1b3207b1'
assert d['file_sha'](d['pin']) == '65011c6d3aad9e1cb9d9f680d5898aaa32c6951db9ffda27ba8bfbc01d71a32e'
(p/'verification.json').write_text(json.dumps(dict(code=d['pinned']['current'], pck=d['sha'], summary=d['stats'], installer=d['report']),sort_keys=True))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:
    print('directory='+str(p),file=f)
