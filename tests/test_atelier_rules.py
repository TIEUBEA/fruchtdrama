"""0.1.96.37 — Atelier rules (course read on 23/11/2026): prompts, story tips, pace, series plan, montage, dossier."""
import io, json, pathlib, sys, tempfile, unittest, zipfile

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
import atelier_rules as ar
import engines
import montage
import series


def scene(lines, chars=('a', 'b'), video='Un seul plan continu.', montre=''):
    return {'characters': list(chars), 'dialogue': [{'speaker': s, 'text': t} for s, t in lines], 'video_prompt': video, 'montre': montre}


class Rules(unittest.TestCase):
    def test_prompt_rules(self):
        full = ar.prompt_rules(remake=True, series_parts=4, pace='fast')
        for needle in ('2 à 5 mots', 'bouche fermée', 'plan continu', 'n’interdis rien', 'REFAIRE LA MÉCANIQUE', 'series_plan', '4 PARTIES', 'DÉBIT RAPIDE'):
            self.assertIn(needle, full)
        faithful = ar.prompt_rules(identical=True, series_parts=4)
        self.assertNotIn('2 à 5 mots', faithful, 'a faithful remake keeps its story')
        self.assertIn('bouche fermée', faithful)

    def test_pace_and_series_validation(self):
        self.assertEqual(ar.validate_pace(None), 'normal')
        self.assertRaises(ValueError, ar.validate_pace, 'turbo')
        self.assertIsNone(ar.validate_series_parts(''))
        self.assertEqual(ar.validate_series_parts('4'), 4)
        self.assertRaises(ValueError, ar.validate_series_parts, 7)
        j = {'config': {'video_engine': 'grok'}}
        self.assertEqual(engines.word_limit(j), 30)
        j['config']['pace'] = 'slow'
        self.assertEqual(engines.word_limit(j), 24)

    def test_story_tips(self):
        script = {'title': 'La fraise qui cachait son bébé dans la cave', 'characters': [{'id': 'a', 'name': 'Fraisou'}, {'id': 'b', 'name': 'Fraisette'}],
                  'scenes': [scene([('a', 'Tu dors dans la cave, tu m’entends ?')], montre='elle pleure'),
                             scene([('a', 'Je ne veux plus te voir, tu m’entends ?')], montre='larmes'),
                             scene([('a', 'Va-t’en de cette maison, tu m’entends ?')], video='Fraisette entre dans la cuisine'),
                             scene([('b', ' '.join(['mot'] * 40))], chars=('a', 'b', 'c', 'd')),
                             scene([('b', 'Fin.')])]}
        kinds = {t['kind'] for t in ar.story_tips(script, 10)}
        self.assertEqual(kinds, {'title', 'tears', 'names', 'tic', 'pace', 'crowd', 'entrance'})
        calm = {'title': 'Elle cache un bébé', 'characters': [{'id': 'a', 'name': 'Pommin'}, {'id': 'b', 'name': 'Orangina'}],
                'scenes': [scene([('a', 'Tu n’es pas ma fille.')]), scene([('b', 'Alors pourquoi ce cadenas ?')])]}
        self.assertEqual(ar.story_tips(calm, 10), [])

    def test_speech_alert(self):
        scenes = [scene([('a', ' '.join(['mot'] * 35))]) for _ in range(6)]
        rate = ar.speech_rate(scenes, 60)
        self.assertEqual(rate, 3.5)
        self.assertIn('remonte sans couper les silences', ar.speech_alert(rate, True))
        self.assertNotIn('remonte', ar.speech_alert(rate, False))
        self.assertIsNone(ar.speech_alert(3.0, True))

    def test_series_plan_brief(self):
        plan = [{'part': 1, 'summary': 'Le père cache son fils', 'question': 'Qui va le sauver ?'},
                {'part': 2, 'summary': 'Le patron découvre le fils', 'question': 'Le père va-t-il avouer ?'},
                {'part': 3, 'summary': 'La vérité devant tous', 'question': ''}]
        prev = {'title': 'Le fils caché', 'script': {'title': 'Le fils caché'}, 'scenes': [{'meaning': 'La corde casse', 'dialogue': []}], 'characters': []}
        text = series.brief(prev, 'Le public a voté 2', plan=plan)
        self.assertIn('QUATRE TEMPS', text)
        self.assertIn('Le patron découvre le fils', text)
        self.assertIn('Le public a voté 2', text)
        prev['series'] = {'part': 2}
        self.assertIn('dernière partie', series.brief(prev, plan=plan))

    def test_montage_speed_and_equalize(self):
        m = montage.validate({'speed': 1.1, 'equalize': False})
        self.assertEqual((m['speed'], m['equalize']), (1.1, False))
        self.assertRaises(ValueError, montage.validate, {'speed': 2})
        self.assertTrue(montage.validate({})['equalize'])
        self.assertTrue(montage.clip_audio_filter({'equalize': True}).startswith('loudnorm'))
        self.assertEqual(montage.clip_audio_filter({'equalize': False}), 'apad')
        self.assertIsNone(montage.speed_filters(1.0))
        self.assertEqual(montage.speed_filters(1.1), ('setpts=PTS/1.1', 'atempo=1.1'))
        self.assertIn('vitesse × 1,1', montage.summary({'speed': 1.1}))

    def test_creation_dossier(self):
        with tempfile.TemporaryDirectory() as d:
            folder = pathlib.Path(d)
            (folder / 'ref_a.png').write_bytes(b'png')
            (folder / 'scene_01.png').write_bytes(b'png')
            (folder / 'secret.txt').write_text('no')
            j = {'id': 'x', 'title': 'Elle cache un bébé', 'created': '2026-11-23T10:00:00', 'config': {'provider': 'claude'},
                 'sheet': {'summary': 'Une mère cache son bébé'}, 'characters': [{'id': 'a', 'name': 'Pommin', 'appearance': 'pomme verte', 'file': 'ref_a.png'}],
                 'scenes': [{'title': 'CAVE', 'meaning': 'La cave', 'dialogue': [{'speaker': 'a', 'text': 'Ouvre !'}], 'image': 'scene_01.png'}],
                 'script': {'title': 'Elle cache un bébé'}, 'events': [{'at': '2026-11-23T10:01:00', 'text': 'Histoire écrite.'}]}
            z = zipfile.ZipFile(io.BytesIO(ar.creation_dossier(j, folder)))
            names = set(z.namelist())
            self.assertEqual(names, {'dossier.md', 'scenario.json', 'personnages/ref_a.png', 'planches/scene_01.png'})
            text = z.read('dossier.md').decode()
            self.assertIn('« Ouvre ! »', text)
            self.assertIn('Histoire écrite.', text)
            self.assertEqual(json.loads(z.read('scenario.json'))['title'], 'Elle cache un bébé')


if __name__ == '__main__':
    unittest.main()
