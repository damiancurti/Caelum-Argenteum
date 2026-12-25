"""Run with python -B -m unittest assets.dialogue_editor.test_editor."""
import copy
import unittest

import build_dialogue_index as idx
import dialogue_branches as graph
from dialogue_editor import ROOT, translations


def reply(uid, target='end', **extras):
    row = dict(id=uid, es='QA «á»\n"A"', en='', to=target, fail='', races=[], factions=[],
               skill='', minimum=None, verdict='')
    row.update(extras)
    return row


class BranchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.blocks = idx.load_catalogue(ROOT / 'src')
        cls.pages = {k:idx.field(p, 'dialog') for k, _, p in graph.anchors(cls.blocks, idx.field)}

    def setUp(self):
        self.option = reply('option01', 'a', skill='insight', minimum=9, verdict='lie', fail='b',
                            races=['wolf', 'human'], factions=['FEDERALS'])
        self.nodes = [dict(id='root', options=[self.option]),
                      dict(id='a', es='QA A', en='', options=[reply('option02','root')]),
                      dict(id='b', es='QA B', en='QB', options=[])]
        key = '43300:unknown_voice_wake'
        self.doc = dict(schema=1, branches=[dict(anchor=key, source=self.pages[key], nodes=self.nodes)])

    def compile(self):
        tree = copy.deepcopy(self.blocks)
        texts, rules = graph.compile_graph(self.doc, tree, idx.field, idx.blocks)
        return texts, rules, [b['decorated'] for b in tree]

    def invalid(self):
        with self.assertRaises(ValueError):
            graph.validate(self.doc, self.pages)

    def test_tone_and_gesture_do_not_change_choices(self):
        before, _, native = self.compile()
        self.nodes[0].update(mood='angry')
        self.nodes[1].update(mood='happy', gesture='kiss')
        self.option.update(mood='guarded')
        texts, rules, after = self.compile()
        self.assertEqual(native, after)
        self.assertEqual(graph.make_language('',before), graph.make_language('',texts))
        self.assertIn('CaelumGestures.G_ANGRY', rules)
        self.assertIn('CaelumGestures.G_KISS', rules)
        self.assertNotIn('G_JOY', rules)
        self.assertEqual(self.option['minimum'], 9)
        self.option['mood'] = 'unknown'
        self.invalid()

    def test_independent_directions_for_reused_language_key(self):
        options = [(i,k) for i,(k,v) in enumerate(self.pages.items()) if v=='$CA_LOADOUT_REVIEW']
        self.doc['branches'] = [dict(anchor=k,source=self.pages[k],nodes=[dict(id='root',options=[],gesture=g)])
                                for (_,k),g in zip(options,('wave','kiss'))]
        _,rules,_ = self.compile()
        for (idx,_),gesture in zip(options,('WAVE','KISS')):
            self.assertIn(f'case {idx}:return CaelumGestures.G_{gesture};',rules.replace(': return',':return'))

    def test_native_gesture_without_extra_replies(self):
        self.nodes[:] = [dict(id='root', options=[], mood='sad')]
        _, rules, native = self.compile()
        self.assertEqual(native, [b['decorated'] for b in self.blocks])
        self.assertIn('G_GRIEF', rules)
        self.nodes[0]['gesture'] = 'other'
        self.invalid()

    def test_daily_bilingual_cues(self):
        lines = [dict(id='first', es='¡Buen día!', en='Morning!', gesture='wave'),
                 dict(id='next', es='¡Ya voy!', en='Coming!', mood='happy')]
        self.doc['ambient'] = [dict(kind='any', lines=lines)]
        texts, rules, _ = self.compile()
        self.assertIn('G_JOY',rules)
        self.assertNotIn('G_KISS',rules)
        self.assertEqual(texts['CA_AUTH_DAILY_1']['en'],'Coming!')
        lines[0]['gesture']='slam'
        self.invalid()
        self.doc['ambient'][0]['kind']='table'
        self.assertIn('G_SLAM',self.compile()[1])
        self.doc['ambient'][0]['kind']='greeting'
        self.invalid()

    def test_daily_conditions_and_tokens(self):
        lines = [dict(id='cost', es='¿Cuánto?', en='How much?'),
                 dict(id='value', es='[precio] cobres.', en='[precio] coppers.')]
        group = dict(kind='any', topic='food', lines=lines)
        self.doc['ambient'] = [group]
        self.assertIn('TOPIC_FOOD', self.compile()[1])
        group['topic'] = 'rain'
        self.invalid()
        lines[1].update(es='[puntos]', en='[puntos]')
        group['topic'] = 'truco'
        self.invalid()
        group['kind'] = 'table'
        self.assertIn('DailyTopic', self.compile()[1])
        group['topic'] = 'other'
        self.invalid()
        lines[1].update(es='Bien.', en='Fine.')
        group.pop('topic')
        self.assertIn('TOPIC_ALWAYS = 0', self.compile()[1])

    def test_empty_preserves_original_sources(self):
        self.doc['branches'].clear()
        texts, _, out = self.compile()
        self.assertEqual([b['decorated'] for b in self.blocks], out)
        self.assertEqual(graph.make_language('header\n', texts), 'header\n')

    def test_append_only_and_deterministic(self):
        actual = self.compile()
        self.assertEqual(actual, self.compile())
        texts, rules, out = actual
        baseline = [b['decorated'] for b in self.blocks]
        changes = [(a, b) for a, b in zip(baseline, out) if a != b]
        self.assertEqual(len(changes), 1)
        before, after = changes[0]
        self.assertEqual(len(idx.blocks(before, 'page')), len(idx.blocks(after, 'page')))
        self.assertEqual(idx.tokens(before)[0][0], 'conversation')
        self.assertEqual(before, after.replace('        choice { text = "$CA_AUTH_REPLY_0"; closedialog = true; }\n', ''))
        self.assertIn('p.BeastForm==0', rules)
        self.assertIn('FACTION_FEDERALS', rules)
        self.assertIn('Insight(u)>=9.0', rules)
        self.assertIn('CA_TC2_LIE', rules)
        self.assertNotIn('QA «á»', rules)
        self.assertIn('CA_AUTH_REPLY_0', texts)

    def test_translation_and_round_trip(self):
        texts, _, _ = self.compile()
        base = '[es]\nPLAIN = "plain";\n'
        generated = graph.make_language(base, texts)
        self.assertEqual(generated, graph.make_language(generated, texts))
        self.assertEqual(base, graph.make_language(generated, {}))
        self.assertIn(r'QA «á»\n\"A\"', generated)
        self.assertEqual([r['id'] for r in translations(self.doc)], ['option01','a','option02'])

    def test_disconnected_and_missing_destinations(self):
        self.option['fail'] = 'missing'
        self.invalid()
        self.option['fail'] = 'a'
        self.invalid()

    def test_duplicate_stable_id(self):
        self.nodes[1]['options'][0]['id'] = 'option01'
        self.invalid()

    def test_no_default_insight_or_wrong_verdict_channel(self):
        self.option['minimum'] = None
        self.invalid()
        self.option.update(minimum=120, skill='emotion')
        self.invalid()
        self.option.update(verdict='', minimum=0)
        self.invalid()

    def test_untrusted_rule_fields(self):
        self.option['factions'] = ['INVALID']
        self.invalid()
        self.option.update(factions=[], id='bad"input')
        self.invalid()

    def test_changed_native_anchor(self):
        self.doc['branches'][0]['source'] = '$OTHER'
        self.invalid()

    def test_probabilistic_rules_use_persistent_ids(self):
        self.option.update(skill='persuade', verdict='', minimum=120)
        _, rules, _ = self.compile()
        self.assertIn('Odds(CaelumAuthoredRules.Persuade(u),120.0)', rules)
        self.assertIn('return "option01";', rules)
