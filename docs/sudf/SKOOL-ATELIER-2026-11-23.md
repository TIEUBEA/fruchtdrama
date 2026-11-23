# Formation Atelier Gourmand (Skool) : lecture du 23/11/2026, écarts avec FruchtDrama

Source : espace membre Skool « Atelier Gourmand », lu avec le profil Chrome `fruchtdrama-chrome-debug`.
Texte brut extrait (usage privé, ne pas publier ni committer) :
- `~/Documents/AtelierGourmand/skool-formation-2026-11-23.md` : 24 cours, 154 leçons, 620 Ko.
- `~/Documents/AtelierGourmand/skool-communaute-2026-11-23.md` : fil de la communauté, dont les annonces des versions 1.0.25 à 1.0.43.

Lu en détail : cours 1 à 5, les 12 « tips en une minute » et toutes les annonces de version.
Survolé (titres et structure seulement) : la bibliothèque de styles, la monétisation, la direction artistique, l'UGC, le clipping, les lives, l'affiliation, Claude Code, les sites et le SaaS.
Les vidéos n'ont pas été regardées : seuls leurs chapitres ont été lus.

## Atelier aujourd'hui : version 1.0.43, du 23/11

Les nouveautés depuis la 1.0.22, déjà analysée dans LIVE-ATELIER-2026-11-03.md :

| Version | Nouveauté | FruchtDrama 0.1.96.36 |
|---|---|---|
| 1.0.28 | « Comment la refaire ? » : À l'identique, Proche, Différente (par défaut) ou Méconnaissable, avec des pastilles pour les personnages, le décor, le fil, la fin, les répliques et l'époque | Partiel : « À l'identique » existe |
| 1.0.28 | Dix idées tirées au hasard (lieu, relation, objet, moment, retournement), sans jamais reproposer une idée déjà vue | À vérifier (ideas.py) |
| 1.0.29 | Débit Lent / Normal / Rapide | **Absent** |
| 1.0.29 | Alerte « virale trop proche de l'originale » avant de payer | Présent (« trop proche ») |
| 1.0.29 | Texte sur un personnage (chiffre sur le front, badge) | À vérifier |
| 1.0.29 | « Déposer une planche » ou un clip dans une scène | Présent (Importer, Remplacer) |
| 1.0.31 | Encart « Pour une histoire plus forte » : trop de larmes, deux prénoms proches, tic de fin de réplique | **Absent** |
| 1.0.31 | Récapitulatif avant « Écrire l'histoire » ; ligne « prochaine étape » sur l'épisode | À vérifier |
| 1.0.32 | Série prévue d'avance (3, 4 ou 5 parties) | **Absent** (seulement « Écrire la suite ») |
| 1.0.32 | « Ce qui marche » : le lien TikTok collé sous la vidéo, les vues suivies et réutilisées par l'IA | Partiel |
| 1.0.32 | Jusqu'à 6 onglets Grok et 3 ChatGPT en parallèle ; la 1.0.43 redescend à 2 planches au plus | Multi-profils Flow existe |
| 1.0.33 | Outil de clips au choix : Grok, Discussion de Grok, kit (Seedance, Flow, Kling), dépôt de tous les clips en une fois | Partiel : un kit existe |
| 1.0.34 | Durée « Très courte » (30 s) ; fin « appel » ou « rebondissement » ; « Monter » sur une sélection de scènes ; miniature en 9:16 | À vérifier |
| 1.0.35 | « Image vivante » décochable au montage | Absent |
| 1.0.36 | Éditeur de scène : ton de chaque réplique, gestes et réactions des muets | Partiel |
| 1.0.37 | Partie suivante : ajouter ou retirer des personnages de la bibliothèque | À vérifier |
| 1.0.40 | **Alerte « ça parle trop vite »** (plus de 3 mots/s) avec deux remèdes : remonter sans couper les silences, ou débit Lent | **Absent** |
| 1.0.40 | Voix ElevenLabs par personnage, posées au montage (la bouche reste calée) | Absent |
| 1.0.40 | **« Dossier de création »** (fiche, textes datés, personnages, planches) pour un recours « contenu non original » | **Absent** |
| 1.0.41 | Montage : vitesse sans changer la hauteur des voix, et « Égaliser le volume des clips » coché par défaut | Partiel : loudnorm existe, pas de vitesse |
| 1.0.41 | « Régénérer le clip » demande ce qui ne va pas | À vérifier |
| 1.0.41 | Carte de niche « Comme la vidéo » ; ✕ dans le Filon pour retirer une vidéo ou un compte | Absent |
| 1.0.42 | « Meilleure heure pour poster », à l'heure locale | Absent |
| 1.0.43 | Alerte « échec de décodage » quand la vidéo ne passe pas au téléphone ; Google Flow pour les clips (50 crédits/jour gratuits) | Flow existe déjà chez nous |

## Règles mesurées par l'Atelier, à reprendre dans les prompts (studio et FRUIT-Z)

1. Titre de 2 à 5 mots, qui nomme un tort ou une anomalie.
2. Rythme : au plus 3 mots par seconde, au moins 2 s par réplique, au plus 2 répliques par plan de 6 s. Aucun plan de 15 s dans les épisodes qui ont marché.
3. Cadrage différent à chaque plan, et chaque plan commence au milieu d'un geste.
4. Au moins 1 minute (seuil des récompenses TikTok) ; de 1 à 2 minutes ne fait pas moins de vues.
5. Partie 2 en quatre temps : payer (la réponse dans les 6 premières secondes), monter, retourner (un retournement neuf), rouvrir (une question à 2 réponses). Garder un secret visible dès la partie 1.
6. Refaire la mécanique, pas la vidéo : garder l'objet anormal, changer tout le reste.
7. Un seul personnage parle par clip. Les muets ont la « bouche fermée » : un muet qui « crie » se met à parler 5 fois plus souvent.
8. Visages : 1 personnage par plan, aucun changement ; 2, un clip sur 4 ; 3, deux sur 3. Donc 2 personnages par plan, rarement 3.
9. « Un seul plan continu, cadré comme l'image » : le « gros plan puis recul » change les visages.
10. Décrire, ne jamais interdire (« sans écran » fait apparaître un écran). Pas de personnage qui traverse la pièce ; pas de réplique qui place quelqu'un ; pas de mot qui transforme le corps.
11. Bloc vidéo d'environ 1 500 caractères (6 clips justes sur 6 ; plus long, 4 sur 6).
12. La voix fixe vient de la bibliothèque Audio de Grok (@voix), pas de la description.
13. Récit : un seul secret révélé, les larmes sur les 2 derniers plans au plus, des prénoms qui ne commencent pas par les mêmes 3 lettres, pas de tic de réplique.
14. Les genres qui marchent : un secret de famille autour d'un enfant. La vidéo médiane du Filon est à environ 42 000 vues.
15. Le son d'origine suffit : vidéo médiane à 9 200 vues avec les seules voix, contre 6 500 avec musique.

## Lots proposés (à valider par Arnaud avant de coder)

- **Lot A, prompts (sans risque)** : règles 1, 2, 3, 5, 7, 8, 9, 10, 11 et 13 dans les prompts du studio. Le même lot pour le MOTEUR FRUIT-Z, mais seulement en fin de vidéo, puisque le moteur ne change pas pendant une production.
- **Lot B, contrôles avant de payer** :
  - encart « Pour une histoire plus forte » (larmes, prénoms, tics) ;
  - compteur de mots par seconde par scène ;
  - alerte « ça parle vite » sur la vidéo finie ;
  - réglage Débit Lent / Normal / Rapide.
- **Lot C, montage** : vitesse (atempo), égalisation du volume par défaut, alerte de décodage sur téléphone (profil H.264, yuv420p).
- **Lot D, protection** : « Dossier de création » en zip (fiche, textes datés, personnages, planches).
- **Lot E, série** : série prévue de 3 à 5 parties, partie 2 en quatre temps, casting modifiable d'une partie à l'autre.
