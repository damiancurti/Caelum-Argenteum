"""Author-controlled dialogue extensions. Preserve native page and action indices."""
import json
import math
import re
from pathlib import Path

SOURCE = Path('dialogues/branches.json')
RUNTIME = Path('caelum/dialogue/CaelumAuthoredData.zs')
MARK = '// BEGIN CAELUM AUTHORED REPLIES'
END = '// END CAELUM AUTHORED REPLIES'
RACES = dict(human='HUMAN', caelith='CAELITH', goblin='GOBLIN', beast='BEAST_MAN')
FORMS = ('wolf', 'bear', 'puma', 'jaguar')
FACTIONS = ('UNITARIOS', 'FEDERALS', 'PUEBLOS_LIBRES', 'CAELITH', 'CULT_TAROT', 'SUN_WARRIORS')
SKILLS = {'': 'Sin prueba', 'speech': 'Labia (%)', 'persuade': 'Persuasión (%)',
          'emotion': 'Emoción (%)', 'insight': 'Perspicacia', 'eloquence': 'Elocuencia',
          'charisma': 'Carisma', 'empathy': 'Empatía'}
VERDICTS = {'': '', 'lie': 'CA_TC2_LIE', 'truth': 'CA_TC2_TRUTH'}


GESTURES = {'auto': 'Automático', 'rest': 'Reposo', 'cross': 'Brazos cruzados', 'yes': 'Asentir', 'no': 'Negar', 'shrug': 'No sé', 'wave': 'Saludar', 'shock': 'Sorpresa', 'think': 'Pensar', 'laugh': 'Reír', 'grief': 'Desesperación', 'angry': 'Enojo', 'talk': 'Conversar', 'cards': 'Ordenar naipes', 'whisper': 'Susurrar', 'point': 'Señalar', 'offer': 'Ofrecer la mano', 'quiet': 'Pedir silencio', 'calm': 'Calmar', 'nape': 'Frotarse la nuca', 'cough': 'Toser', 'sneeze': 'Estornudar', 'slam': 'Golpear la mesa', 'kiss': 'Lanzar un beso', 'joy': 'Festejar', 'clap': 'Aplaudir', 'smoke': 'Fumar en pipa'}


TOPICS = {
    'always': 'Sin condición', 'rain': 'Clima · llueve', 'snow': 'Clima · nieva',
    'cloudy': 'Clima · nublado', 'clear': 'Clima · despejado', 'wind': 'Clima · viento',
    'plaza': 'Lugar · plaza de Buenos Aires', 'port': 'Lugar · Barracas', 'aires': 'Lugar · Buenos Aires',
    'food': 'Precio · ración de comida', 'water': 'Precio · ración de agua',
    'unitarians': 'Política · control unitario', 'occupied': 'Política · ocupación de Barracas',
    'closed': 'Rumores · transporte cerrado', 'rebuilding': 'Rumores · recuperación en curso',
    'reopened': 'Rumores · reapertura', 'loss': 'Rumores · bajas entre comerciantes',
}
CARD_TOPICS = {
    'truco': 'Truco', 'chinchon': 'Chinchón', 'escoba': 'Escoba de 15', 'casita': 'Casita Robada',
    'calling': 'Truco · canto de truco', 'envido': 'Truco · envido',
    'cut': 'Chinchón · corte', 'sweep': 'Escoba · barrida', 'stolen': 'Casita · robo',
    'won': 'Fin · habla quien ganó', 'draw': 'Fin · empate',
}
TOPICS.update({key: 'Naipes · ' + label for key, label in CARD_TOPICS.items()})


# Tone is an acting direction, independent of social tests.
MOODS = {
    'auto': ('Según el texto', 'auto'), 'neutral': ('Neutral', 'talk'),
    'warm': ('Cordial', 'wave'), 'happy': ('Alegre', 'joy'),
    'sad': ('Triste', 'grief'), 'angry': ('Enojado', 'angry'),
    'surprised': ('Sorprendido', 'shock'), 'unsure': ('Dudoso', 'shrug'),
    'thoughtful': ('Pensativo', 'think'), 'calm': ('Sereno', 'calm'),
    'uneasy': ('Incómodo', 'nape'), 'guarded': ('Desconfiado', 'cross'),
    'discreet': ('Reservado', 'whisper'),
}


def mood(row):
    value = row.get('mood', 'auto')
    require(isinstance(value, str) and value in MOODS, 'Estado de ánimo desconocido.')
    return value


def cue(row):
    key = row.get('gesture', 'auto')
    suggested = MOODS[mood(row)][1]
    if key == 'auto':
        key = suggested
    require(isinstance(key, str) and key in GESTURES, 'Gesto desconocido.')
    return -1 if key == 'auto' else 'CaelumGestures.G_' + key.upper()


def anchors(conversations, field):
    for block in conversations:
        for order, page in enumerate(block['pages']):
            name = field(page, 'pagename') or f'@{order}'
            yield f"{block['id']}:{name}", block, page


def require(value, message):
    if not value:
        raise ValueError(message)


def validate_text(row, where):
    for lang in ('es', 'en'):
        s = row.get(lang, '')
        require(isinstance(s, str) and (lang == 'en' or s.strip()), f'{where} · Falta el texto en español.')
        require(not re.search(r'[\x00-\x09\x0b-\x1f\x7f]', s), f'{where} · Carácter de control no válido.')


def validate(doc, pages):
    require(isinstance(doc, dict) and doc.get('schema') == 1 and isinstance(doc.get('branches'), list),
            'Formato de diálogo no compatible.')
    used, option_ids = set(), set()
    require(isinstance(doc.get('ambient', []), list), 'Lista ambiental inválida.')
    for group in doc.get('ambient', []):
        kind = group['kind']
        topic = group.get('topic', 'always')
        require(isinstance(topic, str) and topic in TOPICS, 'Condición de conversación desconocida.')
        require(topic == 'always' or kind in ('any', 'table'), 'Los saludos no admiten condiciones.')
        require(topic not in CARD_TOPICS or kind == 'table', 'Los naipes requieren una mesa.')
        require(topic != 'plaza' or kind == 'any', 'La plaza requiere una conversación de pie.')
        lines = group['lines']
        require(kind in ('any', 'table', 'greeting', 'pass') and isinstance(lines, list)
                and (len(lines) == 1 if kind in ('greeting','pass') else len(lines) >= 2), 'Intercambio incompleto.')
        for row in lines:
            validate_text(row, 'Vida cotidiana')
            for lang in ('es', 'en'):
                for token in re.findall(r'\[([^\]]+)\]', row.get(lang, '')):
                    require((token == 'precio' and topic in ('food', 'water')) or
                            (token in ('puntos', 'rival') and topic in CARD_TOPICS),
                            f'Marcador [{token}] inválido para la condición elegida.')
            cue(row)
            require(kind != 'pass' or row.get('gesture','auto') in ('auto','wave','yes'),
                    'Al pasar solo se puede saludar o asentir.')
            require(row['id'] not in option_ids, 'Frase ambiental repetida.')
            option_ids.add(row['id'])
            require(kind == 'table' or row.get('gesture') != 'slam', 'El golpe requiere una mesa.')
    for branch in doc['branches']:
        key = branch['anchor']
        require(key in pages and pages[key] == branch['source'], f'{key} · Cambió o falta la página del juego.')
        require(key not in used, f'{key} · Ya hay una rama en esta página.')
        used.add(key)
        nodes = branch['nodes']
        require(isinstance(nodes, list) and nodes and nodes[0]['id'] == 'root', f'{key} · Falta el inicio.')
        ids = {n['id'] for n in nodes}
        for n in nodes:
            require(isinstance(n['id'], str) and re.fullmatch('[a-zA-Z0-9_-]+', n['id'])
                    and isinstance(n.get('title', ''), str), f'{key} · Ficha inválida.')
        require(len(ids) == len(nodes) and not {'end',''} & ids, f'{key} · Identificador inválido o duplicado.')
        edges = {}
        for index, node in enumerate(nodes):
            where = f"{key} / {node.get('title') or index + 1}"
            cue(node)
            if index:
                validate_text(node, where)
            require(isinstance(node['options'], list), f'{where} · Opciones inválidas.')
            edges[node['id']] = set()
            for pos, opt in enumerate(node['options'], 1):
                place = f'{where} / Opción {pos}'
                validate_text(opt, place)
                mood(opt)
                uid = opt.get('id', '')
                require(re.fullmatch('[a-z0-9]{8,64}', uid) and uid not in option_ids,
                        f'{place} · Identificador no válido o repetido.')
                option_ids.add(uid)
                for name, allowed in [('races', set(RACES) | set(FORMS)), ('factions', set(FACTIONS))]:
                    values = opt[name]
                    require(isinstance(values, list) and set(values) <= allowed, f'{place} · Filtro inválido.')
                require(opt['skill'] in SKILLS and opt['verdict'] in VERDICTS, f'{place} · Prueba inválida.')
                targets = [opt['to']]
                if opt['skill']:
                    value = opt.get('minimum')
                    require(type(value) in (int, float) and math.isfinite(value) and value >= 0,
                            f'{place} · Indicá el mínimo de la prueba.')
                    if opt['skill'] in ('emotion', 'persuade'):
                        require(value > 0, f'{place} · La dificultad debe ser positiva.')
                    targets.append(opt['fail'])
                elif opt['verdict']:
                    raise ValueError(f'{place} · Elegí una prueba para detectar el engaño.')
                for target in targets:
                    require(target in ids or target == 'end', f'{place} · Elegí un destino válido.')
                    if target != 'end':
                        edges[node['id']].add(target)
                if opt['verdict']:
                    require(opt['skill'] == 'insight', f'{place} · Elegí Perspicacia para detectar una mentira.')
                    require(all(x not in ('end', 'root') for x in targets),
                            f'{place} · La lectura necesita fichas para mostrar el resultado.')
        reached, todo = set(), ['root']
        while todo:
            ref = todo.pop()
            if ref not in reached:
                reached.add(ref)
                todo.extend(edges[ref] - reached)
        for node in nodes:
            require(node['id'] in reached, f"{key} · Ficha sin conectar: {node.get('title') or node['id']}.")
        require(branch.get('loose') or nodes[0]['options'] or cue(nodes[0]) != -1, f'{key} · Agregá al menos una respuesta en el inicio.')


def make_language(original, texts):
    if MARK in original:
        before, tail = original.split('\n' + MARK, 1)
        require(tail.endswith(END + '\n') and tail.count(END) == 1 and MARK not in tail,
                'El bloque de traducciones está modificado. Revisá LANGUAGE.')
        original = before
    require(not re.search(r'^\s*CA_AUTH_\w+\s*=', original, re.M), 'Colisión de claves CA_AUTH en LANGUAGE.')
    if not texts:
        return original
    rows = [MARK]
    for lang, header in (('en', '[enu default]'), ('es', '[es]')):
        rows.append(header)
        for name, row in texts.items():
            text = row.get(lang, '').strip() or row['es'].strip()
            rows.append(f'{name} = {json.dumps(text, ensure_ascii=False)};')
    return original + '\n' + '\n'.join(rows + [END, ''])


def predicate(opt):
    race = [f'p.Race==CaelumConstants.RACE_{RACES[v]}' if v in RACES else
            f'(p.Race==CaelumConstants.RACE_BEAST_MAN && p.BeastForm=={FORMS.index(v)})'
            for v in opt['races']]
    faction = [f'r.FactionMember[CaelumConstants.FACTION_{v}]' for v in opt['factions']]
    terms = []
    if race:
        terms.append('p!=null && (' + ' || '.join(race) + ')')
    if faction:
        terms.append('r!=null && r.FactionStateVersion>=1 && (' + ' || '.join(faction) + ')')
    return ' && '.join(terms) or 'true'


def compile_graph(doc, conversations, field, blocks):
    """Append inert root choices. The private menu never executes their native actions."""
    pages = {k: field(p, 'dialog') for k, _, p in anchors(conversations, field)}
    validate(doc, pages)
    native_numbers = {key: i for i, key in enumerate(pages)}
    tables = dict(Root={}, Line={}, First={}, Count={}, Label={}, Visible={}, Passes={},
                  Success={}, Failure={}, Truth={}, Chance={}, Stamp={}, Skill={}, Gesture={}, DailyKind={}, DailyTopic={}, DailyFirst={},
                  DailyCount={}, DailyLine={}, DailyCue={}, Reading={})
    texts, insertions = {}, {}
    labels = dict(speech='Dialogue skill', persuade='Persuasion', emotion='Emotion', insight='Insight',
                  eloquence='Eloquence', charisma='Charisma', empathy='Empathy')
    for idx, group in enumerate(doc.get('ambient', [])):
        tables['DailyKind'][idx] = ('any', 'table', 'greeting', 'pass').index(group['kind'])
        tables['DailyTopic'][idx] = list(TOPICS).index(group.get('topic', 'always'))
        tables['DailyFirst'][idx] = len(texts)
        tables['DailyCount'][idx] = len(group['lines'])
        for row in group['lines']:
            key = len(texts)
            name = f'CA_AUTH_DAILY_{key}'
            texts[name] = row
            tables['DailyLine'][key] = f'"{name}"'
            # Select once from the source text. Different client languages must not change turn timing.
            action = cue(row)
            if action == -1:
                text = row['es'].lower().strip()
                action = 'CaelumGestures.G_' + (
                    'WAVE' if text.startswith(('hola', 'buenas', 'buen día')) else
                    'NO' if text.startswith(('no,', 'no ')) else 'YES' if text.startswith(('sí', 'claro')) else
                    'THINK' if '?' in text else 'SHOCK' if '!' in text else 'TALK')
            tables['DailyCue'][key] = action
            tables['Reading'][key] = max(len(row['es']), len(row.get('en','')))
    next_node, next_option = 1, 0
    for branch in doc['branches']:
        identifiers = {'root': 0, 'end': -1}
        for node in branch['nodes'][1:]:
            identifiers[node['id']] = next_node
            next_node += 1
        for node in branch['nodes']:
            idx = identifiers[node['id']]
            if idx:
                name = f'CA_AUTH_LINE_{idx}'
                texts[name] = node
                tables['Line'][idx] = f'"{name}"'
                tables['First'][idx] = next_option
                tables['Count'][idx] = len(node['options'])
            if cue(node) != -1:
                # GZDoom numbers pages in assembly order. Many distinct pages share a LANGUAGE key.
                # Authored cards live only in the private menu and use negative indices here.
                ref = -idx if idx else native_numbers[branch['anchor']]
                tables['Gesture'][ref] = cue(node)
            for opt in node['options']:
                key = f'CA_AUTH_REPLY_{next_option}'
                texts[key] = opt
                tables['Label'][next_option] = f'"{key}"'
                tables['Visible'][next_option] = predicate(opt)
                tables['Success'][next_option] = identifiers[opt['to']]
                if opt['skill']:
                    check = opt['skill'].title()
                    skill = opt['skill']
                    minimum = float(opt['minimum'])
                    name = 'CA_AUTH_TEST_' + skill.upper()
                    texts[name] = {'es': SKILLS[skill].split(' (')[0], 'en': labels[skill]}
                    tables['Skill'][next_option] = f'"{name}"'
                    expr = f'CaelumAuthoredRules.{check}(u)'
                    if skill in ('emotion', 'persuade'):
                        tables['Chance'][next_option] = f'CaelumAuthoredRules.Odds({expr},{minimum})'
                        tables['Stamp'][next_option] = '"' + opt['id'] + '"'
                    else:
                        tables['Passes'][next_option] = f'{expr}>={minimum}'
                    tables['Failure'][next_option] = identifiers[opt['fail']]
                if opt['verdict']:
                    tables['Truth'][next_option] = '"' + VERDICTS[opt['verdict']] + '"'
                if not idx:
                    tables['Root']['"$' + key + '"'] = next_option
                    insertions.setdefault(branch['anchor'], []).append(
                        '        choice { text = "$' + key + '"; closedialog = true; }\n')
                next_option += 1
    if insertions:
        for block in conversations:
            # Insert from the end to preserve source offsets within each conversation.
            for order, page in reversed(list(enumerate(blocks(block['decorated'], 'page')))):
                name = field(page, 'pagename') or f'@{order}'
                added = insertions.get(f"{block['id']}:{name}")
                if added:
                    pos = page['end'] - 1
                    text = block['decorated']
                    block['decorated'] = text[:pos].rstrip() + '\n' + ''.join(added) + '    ' + text[pos:]
    lines = ['// Generado desde dialogues/branches.json por build_dialogue_index.py.',
             'class CaelumAuthoredData : Object', '{',
             f"    const DailyGroups = {len(tables['DailyKind'])};"]
    lines.extend(f"    const TOPIC_{key.upper()} = {i};" for i, key in enumerate(TOPICS))
    for method, table in tables.items():
        result, default = 'int', '-1'
        args = 'String i' if method == 'Root' else 'int i'
        if method in ('Line', 'Label', 'Truth', 'Skill', 'Stamp', 'DailyLine'):
            result, default = 'String', '""'
        if method == 'Chance':
            args += ',CaelumPlayer u'
        if method in ('Visible', 'Passes'):
            result, default = 'bool', 'false' if method == 'Visible' else 'true'
            args += ',CaelumPlayer u'
        lines.extend([f'    static clearscope {result} {method}({args})', '    {'])
        if method == 'Visible' and table:
            lines.extend(['        if(u==null)return false;', '        let p=u.CharacterProfile;',
                          '        let r=CaelumPersistentCharacterState(u.FindInventory("CaelumPersistentCharacterState"));'])
        if method == 'Chance' and table:
            lines.append('        if(u==null || u.Attributes==null)return -1;')
        if method == 'Passes' and table:
            lines.append('        if(u==null || u.Attributes==null)return false;')
        if table and method == 'Root':
            for idx, expression in table.items():
                lines.append(f'        if(i=={idx})return {expression};')
        elif table:
            lines.append('        switch(i)\n        {')
            for idx, expression in table.items():
                lines.append(f'            case {idx}: return {expression};')
            lines.append('        }')
        lines.extend([f'        return {default};', '    }'])
    return texts, '\n'.join(lines + ['}', ''])
