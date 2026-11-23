"""Rules measured by the Atelier Gourmand (members' course, read on 23/11/2026; docs/sudf/SKOOL-ATELIER-2026-11-23.md).

Lot A: prompt rules (story, shots, render prompts, part 2 in four beats, planned series).
Lot B: checks before paying (« Pour une histoire plus forte »), speech rate, « Débit ».
Lot D: « Dossier de création » (evidence for a TikTok « contenu non original » appeal).
Pure functions only: suggestions, never a promise of views.
"""
from __future__ import annotations

import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

# « Débit » (Atelier 1.0.29): factor on the spoken words budget. The episodes that worked stayed near 3 words/s;
# « Rapide » keeps the budget and asks for tight exchanges, « Lent » gives the lines more room.
PACES = {'slow': 0.8, 'normal': 1.0, 'fast': 1.0}
PACE_LABELS = {'slow': 'Lent', 'normal': 'Normal', 'fast': 'Rapide'}
PACE_TEXT = {
    'slow': 'DÉBIT LENT : des répliques courtes et espacées, une respiration entre chaque, pour qu’on les entende toutes.',
    'normal': '',
    'fast': 'DÉBIT RAPIDE : des échanges serrés, sans temps mort, chaque réplique répond aussitôt à la précédente ; '
            'le nombre de mots ne monte pas pour autant.',
}
MAX_WORDS_PER_SECOND = 3.0     # above, the Atelier's episodes plateaued (3.5 words/s and more)
SPEECH_ALERT = 3.2             # finished video: margin over 3 words/s before warning
MAX_VIDEO_PROMPT = 1500        # ~1 500 characters gave 6 good clips out of 6, much longer texts 4 out of 6
SERIES_PARTS = (3, 4, 5)


def pace_of(config):
    p = (config or {}).get('pace') or 'normal'
    return p if p in PACES else 'normal'


def validate_pace(value):
    value = value or 'normal'
    if value not in PACES:
        raise ValueError('Débit inconnu')
    return value


def validate_series_parts(value):
    if value in (None, '', 0, 1, '1'):
        return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        raise ValueError('Nombre de parties inconnu') from None
    if n not in SERIES_PARTS:
        raise ValueError('Série : 3, 4 ou 5 parties')
    return n


# --- Lot A: prompt rules ---------------------------------------------------------------------------------------
STORY_RULES = '''
RÈGLES MESURÉES (Atelier, sur des milliers de vidéos de fruits) :
- Titre de 2 à 5 mots, qui nomme un tort ou une chose qui ne devrait pas être là (« Elle cache un bébé », « Il prend sa place »). Jamais une phrase entière.
- Un seul secret se révèle, à la fin : le retournement. Les autres attendront la partie suivante.
- Les larmes attendent les deux derniers plans. Avant, montre la peur ou la colère : yeux écarquillés, sueur, poings serrés.
- Deux prénoms ne commencent jamais par les mêmes trois lettres, et chaque personnage a une couleur de fruit différente.
- Pas de tic : une même fin de réplique (« tu m’entends ? ») une fois, jamais trois.
- Au plus deux répliques par plan de 6 secondes, trois mots par seconde au plus, au moins deux secondes par réplique. Trop plein : enlève une réplique, n’allonge pas le plan.
- Cadrage différent d’un plan à l’autre (large, taille, gros plan, plongée, contre-plongée, par-dessus l’épaule), et chaque plan commence au milieu d’un geste (se lever, tendre la main, se retourner), jamais sur quelqu’un qui attend.
- Deux personnages par plan, trois au plus et rarement : au-delà, les visages changent d’une image à l’autre.
'''

RENDER_RULES = '''
PROMPTS DE RENDU (image_prompt et video_prompt), mesurés sur des dizaines de clips :
- Un seul personnage parle par clip ; les autres réagissent « la bouche fermée » (serrer les poings, détourner les yeux). Jamais « crie » ni « éclate de rire » pour un muet : il se mettrait à parler.
- video_prompt : « un seul plan continu, cadré comme l’image », sans « gros plan puis recul » ; environ 1 500 caractères au plus.
- Décris ce qu’on doit voir, n’interdis rien : « le mur est nu » plutôt que « sans écran » (le mot interdit fait apparaître la chose).
- Le plan commence avec chaque personnage déjà en place : personne ne traverse la pièce ni n’entre par la porte (il apparaît en transparence).
- Une réplique dit ce qu’on ressent, jamais où est quelqu’un ou un objet absent (« elle est encore attachée dedans » fait apparaître la personne).
- Aucun mot qui transforme le corps (« souffle chaud », « rayon de lune sur son oreille ») : décris la lumière et le geste.
- Ce qui rend un personnage reconnaissable (une queue blanche, un nœud rose) est nommé et visible en entier dans le cadre.
- La voix de chacun : son âge et son timbre ; « une voix aiguë d’enfant » pour un enfant.
'''

REMAKE_RULE = ('\nREFAIRE LA MÉCANIQUE, PAS LA VIDÉO : garde la chose anormale qui porte la virale (un cadenas sur la bouche, '
               'un chiffre sur le front) et change tout le reste : personnages, lieu, raison du conflit, fin et titre.\n')

PART_ONE_RULE = ('\nPARTIE 1 D’UNE SÉRIE : garde un secret pour la suite, une chose vraie que la vidéo montre sans la dire '
                 '(une photo au mur, une cicatrice). Le dernier plan s’arrête juste avant la réponse, sur une porte fermée '
                 'ou un secret pas encore dit, et pose à voix haute une question à deux réponses pour le vote.\n')

NEXT_PART_RULE = ('PARTIE SUIVANTE EN QUATRE TEMPS : 1. Payer : les six premières secondes donnent la réponse à la question '
                  'de la partie précédente (le vote du public quand il est donné). 2. Monter : le même héros risque plus gros, '
                  'avec un seul obstacle neuf. 3. Retourner : un retournement neuf, jamais celui de la partie précédente. '
                  '4. Rouvrir : une nouvelle question à deux réponses pour le vote suivant. Mets la scène la plus forte en premier : '
                  'une partie du public n’a pas vu la précédente.')


def series_plan_rule(parts):
    return (f'\nSÉRIE PRÉVUE EN {parts} PARTIES : prévois dès maintenant toute l’histoire. Ajoute au JSON « series_plan » : '
            f'une liste de {parts} objets {{"part": numéro, "summary": "ce qui s’y passe, une phrase", '
            '"question": "la question de fin à deux réponses"}}. Cet épisode est la partie 1 ; la dernière partie dévoile le grand secret.\n')


def series_plan_text(plan, part):
    """Brief of part N from a series planned in part 1 (Atelier 1.0.32)."""
    rows = [x for x in plan or [] if isinstance(x, dict)]
    here = next((x for x in rows if int(x.get('part', 0) or 0) == part), None)
    if not here:
        return ''
    last = max(int(x.get('part', 0) or 0) for x in rows)
    return (f" Série prévue en {last} parties : cette partie {part} raconte « {here.get('summary', '')} » et finit sur "
            f"la question « {here.get('question', '')} »." + (' C’est la dernière partie : tout se révèle, pas de nouvelle question.' if part >= last else ''))


def prompt_rules(identical=False, remake=False, series_parts=None, pace='normal'):
    """Rules added to the story prompt. A faithful remake keeps its source: only the render rules apply."""
    if identical:
        return RENDER_RULES
    text = STORY_RULES + RENDER_RULES
    if remake:
        text += REMAKE_RULE
    if series_parts:
        text += PART_ONE_RULE + series_plan_rule(series_parts)
    if PACE_TEXT.get(pace):
        text += '\n' + PACE_TEXT[pace] + '\n'
    return text


# --- Lot B: « Pour une histoire plus forte » ---------------------------------------------------------------------
TEARS = re.compile(r'\b(larmes?|pleur\w*|sanglot\w*|tears?|cr(y|ies|ying)|sob\w*|weint?|tränen|weinen|llor\w*|lágrimas?|chor\w*)\b', re.I)
NEGATION = re.compile(r'(\bsans\b|\bpas de\b|\bno\b|\bwithout\b|\bnever\b|\bjamais\b|\bkein\w*\b|\bohne\b)', re.I)
ENTRANCE = re.compile(r'\b(traverse\w*|entre (dans|par)|walks? (in|into|across)|enters?|arrive par)\b', re.I)


def _fold(text):
    return unicodedata.normalize('NFKD', str(text or '').lower()).encode('ascii', 'ignore').decode()


def words(text):
    return re.findall(r"[\w’'-]+", str(text or ''), re.U)


def scene_words(scene):
    return sum(len(words(d.get('text', ''))) for d in scene.get('dialogue', []))


def scene_rate(scene, seconds):
    return scene_words(scene) / max(float(seconds or 1), 1.0)


def story_tips(script, seconds):
    """« 💡 Pour une histoire plus forte » (Atelier 1.0.31): nothing blocks, each tip says what to change."""
    tips = []
    scenes = (script or {}).get('scenes') or []
    chars = (script or {}).get('characters') or []
    title = str((script or {}).get('title') or '')
    n_title = len(words(title))
    if n_title > 5:
        tips.append({'kind': 'title', 'text': f'Titre de {n_title} mots : 2 à 5 mots qui nomment un tort se lisent en entier (« Elle cache un bébé »).'})
    early = [i + 1 for i, s in enumerate(scenes[:-2])
             if TEARS.search(' '.join(str(s.get(k, '')) for k in ('montre', 'meaning', 'video_prompt'))
                             + ' ' + ' '.join(s.get('actions') or []) + ' ' + ' '.join(d.get('jeu', '') for d in s.get('dialogue', [])))]
    if len(early) >= 2:
        tips.append({'kind': 'tears', 'text': f'Des larmes dès les plans {", ".join(map(str, early[:4]))} : garde-les pour les deux derniers, montre avant la peur ou la colère.'})
    names = [(c.get('name') or '').strip() for c in chars if c.get('name')]
    for a in range(len(names)):
        for b in range(a + 1, len(names)):
            x, y = _fold(names[a]), _fold(names[b])
            if len(x) >= 3 and len(y) >= 3 and x[:3] == y[:3]:
                tips.append({'kind': 'names', 'text': f'« {names[a]} » et « {names[b]} » se ressemblent à l’oreille : donne-leur des prénoms qui commencent autrement.'})
    endings = {}
    for s in scenes:
        for d in s.get('dialogue', []):
            w = [_fold(x) for x in words(d.get('text', ''))]
            if len(w) >= 4:
                endings.setdefault((d.get('speaker'), ' '.join(w[-2:])), []).append(d.get('text', ''))
    for (speaker, end), lines in endings.items():
        if len(lines) >= 3:
            name = next((c.get('name') for c in chars if c.get('id') == speaker), speaker)
            tips.append({'kind': 'tic', 'text': f'{name} finit {len(lines)} répliques par « {end} » : une fois c’est un caractère, trois fois un tic.'})
    fast = [i + 1 for i, s in enumerate(scenes) if scene_rate(s, seconds) > MAX_WORDS_PER_SECOND + 0.05]
    if fast:
        tips.append({'kind': 'pace', 'text': f'Ça parle vite aux plans {", ".join(map(str, fast[:6]))} (plus de 3 mots par seconde) : enlève une réplique plutôt que d’allonger le plan.'})
    crowded = [i + 1 for i, s in enumerate(scenes) if len(s.get('characters') or []) > 3]
    if crowded:
        tips.append({'kind': 'crowd', 'text': f'Plus de trois personnages aux plans {", ".join(map(str, crowded[:6]))} : les visages risquent de changer. Deux par plan, trois au plus.'})
    speakers = [i + 1 for i, s in enumerate(scenes) if len({d.get('speaker') for d in s.get('dialogue', [])}) > 1]
    if len(speakers) > max(2, len(scenes) // 2):
        tips.append({'kind': 'voices', 'text': 'Deux personnages parlent dans beaucoup de plans : Grok mélange souvent deux voix dans un clip. Un seul qui parle par plan est plus sûr.'})
    entering = [i + 1 for i, s in enumerate(scenes) if ENTRANCE.search(_fold(s.get('video_prompt', '')))]
    if entering:
        tips.append({'kind': 'entrance', 'text': f'Quelqu’un entre ou traverse aux plans {", ".join(map(str, entering[:6]))} : il apparaît souvent en transparence. Fais commencer le plan avec lui déjà là.'})
    long = [i + 1 for i, s in enumerate(scenes) if len(str(s.get('video_prompt', ''))) > MAX_VIDEO_PROMPT * 1.3]
    if long:
        tips.append({'kind': 'long_prompt', 'text': f'Texte de clip très long aux plans {", ".join(map(str, long[:6]))} : vers 1 500 caractères, les clips sont plus justes.'})
    return tips


def speech_rate(scenes, duration):
    """Words per second of the finished video (Atelier 1.0.40)."""
    total = sum(scene_words(s) for s in scenes or [])
    return round(total / duration, 2) if duration else 0.0


def speech_alert(rate, cut_silences):
    if rate <= SPEECH_ALERT:
        return None
    fix = 'remonte sans couper les silences, ou' if cut_silences else ''
    return (f'Ça parle vite : {rate:.1f} mots par seconde.'.replace('.', ',', 1) + f' Les histoires qui marchent restent vers 3 : '
            f'{fix} passe en débit « Lent » pour la prochaine.').replace(':  ', ': ')


# --- Lot D: « Dossier de création » ------------------------------------------------------------------------------
def creation_dossier(j, folder):
    """Zip that backs a TikTok appeal: the sheet, each scene's text with its dates, the characters and the boards."""
    folder = Path(folder)
    script = j.get('script') or {}
    lines = [f"# Dossier de création : {j.get('title') or script.get('title') or j.get('id')}", '',
             f"Projet créé le {j.get('created', '')}, histoire écrite par {(j.get('config') or {}).get('provider', '')}, "
             f"montage le {j.get('rendered_at', '—')}.", '', '## Fiche', '']
    sheet = j.get('sheet') or {}
    for k, v in sheet.items():
        lines.append(f'- **{k}** : {json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v}')
    lines += ['', '## Personnages', '']
    for c in j.get('characters') or []:
        lines.append(f"- **{c.get('name', c.get('id'))}** : {c.get('appearance', '')}")
    lines += ['', '## Scènes', '']
    for i, s in enumerate(j.get('scenes') or [], 1):
        lines.append(f"### Scène {i} — {s.get('title', '')}")
        lines.append(s.get('meaning', ''))
        for d in s.get('dialogue', []):
            lines.append(f"- {d.get('speaker', '')} : « {d.get('text', '')} »")
        for k in ('image_at', 'clip_at'):
            if s.get(k):
                lines.append(f'- {k} : {s[k]}')
        lines.append('')
    lines += ['## Journal de fabrication', '']
    lines += [f"- {e.get('at', '')} : {e.get('text', '')}" for e in j.get('events') or []]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('dossier.md', '\n'.join(lines) + '\n')
        z.writestr('scenario.json', json.dumps(script, ensure_ascii=False, indent=2))
        files = [c.get('file') for c in j.get('characters') or []] + [j.get('character_sheet_file')] + \
                [s.get('image') for s in j.get('scenes') or []]
        for name in files:
            if not name:
                continue
            p = (folder / Path(str(name)).name)
            if p.is_file() and p.resolve().parent == folder.resolve():
                z.write(p, ('personnages/' if name in [c.get('file') for c in j.get('characters') or []] or name == j.get('character_sheet_file') else 'planches/') + p.name)
    return buf.getvalue()
