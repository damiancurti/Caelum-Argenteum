"""Build a private, standalone reference from a committed project tree and optional author DOCX."""
import argparse
import base64
import json
import re
import subprocess
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RULES = {'docs/PROJECT.md', 'docs/SYSTEMS.md', 'docs/MAP01.txt', 'docs/ASSETS.md',
         'docs/SPRITE_ART_DIRECTION.md', 'docs/TASKS.md', 'docs/CONTEXT.md', 'pending_test.txt'}
CATALOGUES = ('arenas','barracas_redesign','bestiary','buenos_aires','campaign','climate',
              'hunt','map01_mansion','map02_maze','map06_port','map_catalogue','transport')
ASSETS = ['assets/'+name for name in CATALOGUES]
CONFIG = {'ZSCRIPT', 'ANIMDEFS', 'CVARINFO', 'DEFBINDS', 'GAMEINFO', 'GLDEFS', 'IWADINFO',
          'KEYCONF', 'LANGUAGE', 'LOCKDEFS', 'MAPINFO', 'MENUDEF', 'SNDINFO', 'SNDSEQ', 'TERRAIN'}


def category(path):
    if path in RULES:
        return 'Documentos'
    if path.startswith('assets/validation_1161/') and Path(path).suffix in ('.zs', '.py', '.json'):
        return 'Laboratorio'
    if path.count('/') == 2 and path.endswith('.json') and path.rsplit('/',1)[0] in ASSETS:
        return 'Catálogos'
    if not path.startswith('src/'):
        return None
    if path.endswith('.zs'):
        return 'ZScript'
    if path.endswith(('.usdf', '.json')) or path == 'src/LANGUAGE':
        return 'Textos'
    if path.endswith(('.mapinfo', '.gldefs', '.fp')) or path[4:] in CONFIG:
        return 'Configuración'
    return None


def git(*args, **kwargs):
    return subprocess.check_output(['git', *args], cwd=ROOT, **kwargs)


def sources():
    commit = git('rev-parse', 'HEAD').decode().strip()
    records = []
    for line in git('ls-tree', '-r', commit, '--', 'src', 'docs', 'pending_test.txt',
                    'assets/validation_1161', *ASSETS).decode().splitlines():
        attr, name = line.split('\t', 1)
        if category(name):
            records.append((attr.split()[2], name))
    data = git('cat-file', '--batch', input=''.join(k+'\n' for k, _ in records).encode())
    pos = 0
    rows = []
    for key, name in records:
        end = data.index(b'\n', pos)
        oid, kind, size = data[pos:end].decode().split()
        assert key == oid and kind == 'blob', name
        pos = end + 1
        value = data[pos:pos+int(size)].decode('utf-8-sig')
        pos += int(size) + 1
        assert not value.startswith('version https://git-lfs'), name
        rows.append([category(name), name, value.splitlines()])
    assert pos == len(data)
    return commit, rows


def chapters(path):
    with ZipFile(path) as archive:
        body = ET.fromstring(archive.read('word/document.xml')).find('{*}body')
    rows = []
    def text(node):
        return ''.join(el.text or '' for el in node.iterfind('.//{*}t')).strip()
    for item in body:
        if item.tag.endswith('}p'):
            style = item.find('./{*}pPr/{*}pStyle')
            label = text(item)
            if style is not None and 'Heading1' in style.attrib.values() and re.match(r'^\d+\s',label):
                rows.append(['Manual', label, []])
            elif rows and label:
                rows[-1][2].append(label)
        if rows and item.tag.endswith('}tbl'):
            for row in item.findall('{*}tr'):
                rows[-1][2].append('  │  '.join(text(c) for c in row.findall('{*}tc')))
    if not rows:
        raise ValueError('Use a DOCX with native Heading 1 chapter styles')
    return rows


def build(output, manual=None):
    if output.suffix.lower() != '.html' or output.resolve().is_relative_to(ROOT/'src'):
        raise ValueError('Choose a private HTML file outside src')
    commit, rows = sources()
    if manual:
        rows = chapters(manual) + rows
    version = re.search(r'Documentation version:\s*\**([\d.]+\d[a-z]?)',
                        next('\n'.join(r[2][:6]) for r in rows if r[1]=='docs/SYSTEMS.md'))[1]
    payload = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).encode()
    packed = base64.b64encode(zlib.compress(payload, level=9)).decode()
    assert json.loads(zlib.decompress(base64.b64decode(packed))) == rows
    template = (HERE/'reader.html').read_text('utf8')
    output.write_bytes(template.replace('@VERSION@', version).replace('@COMMIT@', commit)
                       .replace('@DATA@', packed).encode())
    print({key: sum(r[0] == key for r in rows) for key in sorted({r[0] for r in rows})})
    print(commit, version, len(payload), output.stat().st_size)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('output', type=Path)
    args.add_argument('--manual', type=Path)
    opts = args.parse_args()
    build(opts.output, opts.manual)
