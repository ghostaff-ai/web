"""Lists the files to download for Poly Haven (CC0) assets, one 'url path' per line, for fetch.sh:
fetch.py <ph|tex> <dest> <res> <id>...  (reads each asset's file list from <dest>/files/<id>.json)
ph: the model's .blend with its textures; tex: diffuse, normal (GL) and roughness maps as jpg."""
import json, sys
kind, dest, res, ids = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
for i in ids:
    files = json.load(open(f'{dest}/files/{i}.json'))
    if kind == 'tex':
        for key, name in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
            print(files[key][res]['jpg']['url'], f'{dest}/{i}_{name}.jpg')
        continue
    b = files['blend'][res]['blend']
    print(b['url'], f'{dest}/{i}/{i}.blend')
    for p, e in b.get('include', {}).items(): print(e['url'], f'{dest}/{i}/{p}')
