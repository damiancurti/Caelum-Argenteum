"""Local NPC writing desk. Bind to loopback only. Never run the game or publish to GitHub."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import time
import webbrowser
import zipfile

import build_dialogue_index as index
import dialogue_branches as graph

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / 'assets/dialogue_editor'
FILES = {'': ('index.html', 'text/html'), 'app.js': ('app.js', 'text/javascript'),
         'style.css': ('style.css', 'text/css')}
DRAFT = Path('dialogue_drafts/current.json')


def dump(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + secrets.token_hex(8) + '.tmp')
    with temp.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


def fingerprint(paths):
    h = hashlib.sha256()
    for path in paths:
        h.update(path.name.encode())
        h.update(hashlib.sha256(path.read_bytes()).digest() if path.exists() else b'-')
    return h.hexdigest()


def dictionary(source):
    lines = (source / 'LANGUAGE').read_text(encoding='utf-8-sig').splitlines()
    entries = json.loads((source / 'localization/index.json').read_bytes())['entries']

    def read(key, lang='es'):
        if not key or not key.startswith('$'):
            return key or ''
        row = entries.get(key[1:], {})
        span = row.get(lang) or row.get('default') or row.get('enu')
        if not span:
            return key
        start, end = span[-1]
        text = ''.join(m[0][1:-1] for m in index.tokens('\n'.join(lines[start-1:end])) if m[0].startswith('"'))
        return re.sub(r'\\c(?:\[[^\]]+\]|\w)', '', text).replace(r'\n', '\n').replace(r'\"', '"')
    return read


def directory(source):
    read = dictionary(source)
    _, conversations = index.load_catalogue(source)
    pages = []
    for anchor, block, page in graph.anchors(conversations, index.field):
        key = index.field(page, 'dialog')
        speaker = read(index.field(page, 'name'))
        choices = []
        for reply in index.blocks(page['text'], 'choice'):
            label = index.field(reply, 'text')
            link = index.field(reply, 'nextpage')
            choices.append(dict(es=read(label), en=read(label, 'enu'),
                                action=index.field(reply, 'giveitem') or index.field(reply, 'special') or '',
                                link=f"{block['id']}:{link}" if link else ''))
        pages.append(dict(anchor=anchor, owner=block['owner']['name'], source=key,
                          speaker=speaker, es=read(key), en=read(key, 'enu'), original=choices))
    races = {k:read('$CA_RACE_' + v) for k, v in graph.RACES.items()}
    for i, k in enumerate(graph.FORMS):
        races[k] = read('$CA_APPEARANCE_FORM_' + str(i))
    factions = {k:read('$CA_FACTION_' + k) for k in graph.FACTIONS}
    constants = (source / 'caelum/core/CaelumConstants.zs').read_text(encoding='utf8')
    growth = (source / 'caelum/statistics/CaelumGrowthRules.zs').read_text(encoding='utf8')

    def number(text, name):
        return float(re.search(r'\b' + name + r'\s*=\s*([\d.]+)', text)[1])
    defaults = {k:number(constants, 'MAIN_M00_' + val) for k, val in {
        'emotion':'RULO_EMOTION_DIFFICULTY', 'persuade':'CAELLA_PERSUASION_DIFFICULTY',
        'speech':'RONNIE_MINIMUM_LABIA'}.items()}
    formula = {k:number(growth, k) for k in ('LINEAR_WEIGHT', 'PERCENT_DIVISOR', 'TYPE_TWO_FACTOR')}
    return dict(pages=pages, races=races, factions=factions, skills=graph.SKILLS, gestures=graph.GESTURES,
                topics=graph.TOPICS, cardTopics=list(graph.CARD_TOPICS),
                moods={key: name for key, (name, _) in graph.MOODS.items()}, defaults=defaults, formula=formula)


def rows(doc):
    for group in doc.get('ambient', []):
        yield from group['lines']
    for branch in doc['branches']:
        for node in branch['nodes']:
            if node['id'] != 'root':
                yield node
            elif branch.get('loose'):
                yield dict(node, id=branch['source'])
            yield from node['options']


def translations(doc):
    return [dict(id=row['id'], es=row['es'], en='') for row in rows(doc)
            if row.get('es', '').strip() and not row.get('en', '').strip()]


def compile_stage(root, doc, stage):
    source = root / 'src'
    shutil.copytree(source / 'dialogues', stage / 'dialogues')
    (stage / graph.SOURCE).write_bytes(dump(doc))
    _, catalogue = index.load_catalogue(stage)
    texts, _ = graph.compile_graph(doc, catalogue, index.field, index.blocks)
    language = (source / 'LANGUAGE').read_text(encoding='utf8')
    (stage / 'LANGUAGE').write_text(graph.make_language(language, texts), encoding='utf8', newline='\n')
    shutil.copyfile(source / 'MAPINFO', stage / 'MAPINFO')
    generated = index.outputs(root, stage)
    for path, text in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf8', newline='\n')
    problems = index.validate(root, stage)
    if problems:
        raise ValueError('\n'.join(problems))
    return [graph.SOURCE, Path('LANGUAGE'), *(path.relative_to(stage) for path in generated)]


class Desk:
    def __init__(self, root):
        self.root = root
        self.source = root / 'src'
        self.draft = root / DRAFT
        self.log = root / 'dialogue_drafts/history'
        self.applied = self.source / graph.SOURCE
        issues = index.validate(root)
        if issues:
            raise ValueError('\n'.join(issues))
        self.info = directory(self.source)
        self.keys = {p['anchor']: p['source'] for p in self.info['pages']}
        self.files = [self.applied, self.source / 'LANGUAGE', self.source / 'dialogues/index.json',
                      self.source / graph.RUNTIME, self.source / 'dialogues/runtime.usdf',
                      self.source / 'localization/index.json', self.source / 'dialogues/INDEX.md',
                      self.source / 'localization/INDEX.md', self.source / 'MAPINFO',
                      *sorted((self.source / 'dialogues').glob('*/*.usdf'))]
        self.baseline = fingerprint(self.files)

    def revision(self):
        return fingerprint([self.draft, self.applied])

    def state(self):
        applied = json.loads(self.applied.read_bytes())
        doc = json.loads(self.draft.read_bytes()) if self.draft.exists() else applied
        doc.setdefault('ambient', applied.get('ambient', []))
        return dict(**self.info, doc=doc, applied=applied, revision=self.revision())

    def check(self, revision):
        if revision != self.revision() or self.baseline != fingerprint(self.files):
            raise ValueError('Otra ventana o proceso cambió los archivos. Exportá tu borrador y volvé a abrir el editor.')

    def submit(self, action, request):
        doc, revision = request['doc'], request['revision']
        self.check(revision)
        graph.require(isinstance(doc, dict) and doc.get('schema') == 1 and isinstance(doc.get('branches'), list),
                      'Borrador inválido.')
        stamp = str(time.time_ns())
        if action == 'save':
            if self.draft.exists() and request.get('snapshot'):
                write(self.log / (stamp + '.json'), self.draft.read_bytes())
            write(self.draft, dump(doc))
        elif action == 'translations':
            batch = self.draft.parent / 'english.json'
            if batch.is_file():
                write(self.log / (stamp + '-english.json'), batch.read_bytes())
            write(batch, dump(translations(doc)))
        elif action in ('check', 'apply'):
            bound = dict(schema=1, ambient=doc.get('ambient', json.loads(self.applied.read_bytes()).get('ambient', [])),
                         branches=[b for b in doc['branches'] if not b.get('loose')])
            if action == 'check':
                pages = self.keys.copy()
                for branch in doc['branches']:
                    if branch.get('loose'):
                        graph.require(branch['anchor'] == 'draft:' + branch['source'] and
                                      re.fullmatch('[a-z0-9]{8,64}', branch['source']) and
                                      isinstance(branch['speaker'], str) and branch['speaker'].strip(),
                                      'Conversación sin nombre o identificador válido.')
                        graph.validate_text(branch['nodes'][0], branch['speaker'])
                        pages[branch['anchor']] = branch['source']
                graph.validate(doc, pages)
            if action == 'apply':
                graph.validate(bound, self.keys)
                stage = self.root / 'build/dialogue_editor' / stamp
                paths = compile_stage(self.root, bound, stage)
                self.check(revision)
                self.log.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(self.log / (stamp + '.zip'), 'x', zipfile.ZIP_DEFLATED) as backup:
                    for path in paths:
                        backup.write(self.source / path, 'src/' + path.as_posix())
                    if self.draft.exists():
                        backup.write(self.draft, DRAFT.as_posix())
                originals = {}
                try:
                    for path in paths:
                        file = self.source / path
                        data = (stage / path).read_bytes()
                        old = file.read_bytes()
                        if old != data:
                            originals[file] = old
                            write(file, data)
                    write(self.draft, dump(doc))
                except Exception:
                    for path, data in originals.items():
                        write(path, data)
                    raise
                self.baseline = fingerprint(self.files)
        else:
            raise ValueError('Unknown operation.')
        return {'revision':self.revision()}


def serve(root=ROOT, open_window=True):
    desk = Desk(root)
    prefix = '/' + secrets.token_urlsafe(24) + '/'

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def reply(self, body, mime='application/json', code=200):
            self.send_response(code)
            self.send_header('Content-Type', mime + '; charset=utf-8')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                             "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get('Host') != host or not self.path.startswith(prefix):
                return self.send_error(404)
            name = self.path[len(prefix):]
            if name == 'state':
                return self.reply(dump(desk.state()))
            if name == 'english':
                batch = root / DRAFT.parent / 'english.json'
                if not batch.is_file():
                    return self.reply(dump({'error':'Primero prepará el lote para traducir.'}), code=404)
                return self.reply(batch.read_bytes())
            if name in FILES:
                path, mime = FILES[name]
                return self.reply((STATIC / path).read_bytes(), mime)
            self.send_error(404)

        def do_POST(self):
            if (not self.path.startswith(prefix) or self.headers.get('Host') != host
                    or self.headers.get('Origin') != origin or self.headers.get_content_type() != 'application/json'):
                return self.send_error(403)
            try:
                size = int(self.headers.get('Content-Length', '0'))
                graph.require(0 < size <= 16 * 1024 ** 2, 'Tamaño de borrador inválido.')
                request = json.loads(self.rfile.read(size))
                self.reply(dump(desk.submit(self.path[len(prefix):], request)))
            except (ValueError, KeyError, TypeError, OSError, AttributeError, OverflowError, IndexError) as exc:
                self.reply(dump({'error': str(exc)}), code=400)

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        host = '127.0.0.1:' + str(server.server_port)
        origin = 'http://' + host
        url = origin + prefix
        print(url, flush=True)
        if open_window:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--root', type=Path, default=ROOT, help='Development checkout to edit')
    args = parser.parse_args()
    serve(args.root.resolve(), not args.no_browser)
