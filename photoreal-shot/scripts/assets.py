#!/usr/bin/env python3
"""Find and download free, ready-made ingredients from Poly Haven (every asset there is CC0: free for any use).

  python3 assets.py find models lantern old        search by words; prints id, size and what it is
  python3 assets.py find hdris forest morning      hdris are all-round photos that light the scene
  python3 assets.py find textures forest leaves    textures are ground and wall surfaces
  python3 assets.py get models wooden_lantern_01 --res 2k --to my-shot/assets
  python3 assets.py get hdris misty_pines --res 8k --to my-shot/assets

Every download is written into sources.md next to the assets. Needs only Python 3, nothing to install.
"""
import argparse, json, os, re, sys, urllib.request

API = 'https://api.polyhaven.com'
MAPS = {'Diffuse': 'color', 'nor_gl': 'normal', 'Rough': 'rough', 'Displacement': 'height', 'AO': 'ao'}


def fetch(url, tries=3):
    req = urllib.request.Request(url, headers={'User-Agent': 'photoreal-shot/1.0'})
    for n in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read()
        except OSError as e:
            if n == tries - 1:
                sys.exit(f'Could not download {url}: {e}')


def save(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = fetch(url)
        with open(path + '.part', 'wb') as f:
            f.write(data)
        os.replace(path + '.part', path)
    return path


def inside(folder, name):
    path = os.path.normpath(os.path.join(folder, name))
    if not path.startswith(os.path.abspath(folder) + os.sep):
        sys.exit(f'Refusing a file name outside the folder: {name}')
    return path


def find(kind, words):
    rows = []
    for key, a in json.loads(fetch(f'{API}/assets?type={kind}')).items():
        text = ' '.join([key, a.get('name', '')] + a.get('tags', []) + a.get('categories', [])).lower()
        hits = sum(w.lower() in text for w in words)
        if hits:
            size = a.get('dimensions')
            size = ' x '.join(f'{v / 1000:.2f}' for v in size[:3]) + ' m' if size else ''
            rows.append((hits, a.get('download_count', 0), key, size, a.get('polycount', ''), ', '.join(a.get('tags', [])[:7])))
    for hits, _, key, size, faces, tags in sorted(rows, reverse=True)[:25]:
        print(f'{hits}/{len(words)}  {key:32} {size:26} {faces or "":>9}  {tags}')
    if not rows:
        print('Nothing found. Try one simpler word.')


def best(options, wanted):
    """The wanted resolution, or the closest smaller one."""
    sizes = sorted(options, key=lambda r: int(r[:-1]))
    return ([r for r in sizes if int(r[:-1]) <= int(wanted[:-1])] or sizes)[-1]


def get(kind, key, res, to):
    if not re.fullmatch(r'\w+', key):
        sys.exit('That does not look like a Poly Haven id.')
    files = json.loads(fetch(f'{API}/files/{key}'))
    folder = os.path.abspath(os.path.join(to, key))
    if kind == 'hdris':
        res = best(files['hdri'], res)
        out = save(files['hdri'][res]['hdr']['url'], inside(folder, f'{key}_{res}.hdr'))
    elif kind == 'textures':
        out = folder
        for name, short in MAPS.items():
            if name in files:
                r = best(files[name], res)
                kinds = files[name][r]
                ext = 'jpg' if 'jpg' in kinds and short != 'height' else 'png' if 'png' in kinds else next(iter(kinds))
                save(kinds[ext]['url'], inside(folder, f'{short}.{ext}'))
    else:
        res = best(files['gltf'], res)
        g = files['gltf'][res]['gltf']
        out = save(g['url'], inside(folder, f'{key}.gltf'))
        for name, f in g.get('include', {}).items():
            save(f['url'], inside(folder, name))
    note = os.path.join(to, 'sources.md')
    line = f'- {key} ({kind[:-1]}, {res}): https://polyhaven.com/a/{key}, CC0, free for any use\n'
    old = open(note).read() if os.path.exists(note) else '# Where everything comes from\n\n'
    if key not in old:
        with open(note, 'w') as f:
            f.write(old + line)
    print(out)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='do', required=True)
    f = sub.add_parser('find'); f.add_argument('kind', choices=['models', 'hdris', 'textures']); f.add_argument('words', nargs='+')
    g = sub.add_parser('get'); g.add_argument('kind', choices=['models', 'hdris', 'textures']); g.add_argument('id'); g.add_argument('--res', default='2k'); g.add_argument('--to', default='assets')
    a = p.parse_args()
    find(a.kind, a.words) if a.do == 'find' else get(a.kind, a.id, a.res, a.to)
