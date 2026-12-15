# ARCH-001 · Mandat et décisions acquises

P0, architecture et planification documentaire du programme Python vers natif. Mandat du mainteneur reçu le 15 décembre 2026. La mission s’achève au dépôt des preuves, ADR, tickets et commits locaux. Le statut technique de la mission figure au [point d’entrée](README.md). L’approbation du plan est une décision humaine distincte, indispensable dans une **nouvelle demande**. Ni cette synthèse ni un ADR proposé ne l’accordent.

## Orientations validées

| Axe | Contrainte durable |
|---|---|
| A · Produit | Desktop-first local, hors ligne, multiplateforme. Priorité à l’intégrité, la fidélité, la stabilité et la performance. Navigateur réservé aux essais et à la QA. Core réutilisable en interne, sans publication, dépôt séparé ou obligation d’API publique. |
| B · Backend | Éliminer Python distribué, auxiliaires et transitifs compris. Rust privilégié, C ciblé si justifié. Étudier MuPDF-rs en priorité et comparer les lacunes. Core testable sans GUI ni serveur. Remplacer HTTP par IPC, étudier isolation et concurrence. |
| C · UI | Conserver React, TypeScript, Vite, WebView, Tauri et PDF.js. Refactoriser les appels seulement quand nécessaire. Pas de GPUI, Iced, viewer natif ou cible WASM dans le programme backend. |
| D · Méthode | Migration fonctionnelle incrémentale après accord, coexistence temporaire, différentiel, retour explicite, référence Python possible en QA. Aucune suppression précoce ou extension silencieuse. |
| E · Parité | Inclure expérimental, OCR et conversions. Protéger les sources, révisions et coordonnées. Vecteurs par défaut, copie irréversible contrôlée pour les biffages, signatures visuelles distinctes des certificats. Suivre séparément les bugs historiques. |
| F · R&D | Mesurer avant modification, comparer à charge égale, observer tous les processus. Étudier limites, annulation et diagnostic dev. Aucun gain automatique promis. GPU seulement sur preuve, tuiles dans un autre chantier. |
| G · Qualification | Vitest, Playwright, pytest puis Cargo et CI, corpus synthétique, contrôles indépendants et E2E installés sur Windows, Linux et macOS. Tests exécutés ou dérogation humaine traçable. |
| H · Livraison | Permissions minimales, temporaires et reprise maîtrisés. Aucun interpréteur ou outil de développement imposé à l’utilisateur. Licences, notices, provenance et fonctionnement hors ligne vérifiés avant distribution. |
| I · Audit | Code, manifests, locks et tests comme sources de vérité. Distinguer mesure, fait historique, hypothèse et proposition. Les blocages ont responsable fonctionnel, ticket et porte. |
| J · Exécution | Une branche et un worktree par ticket, agents indépendants sur contrats stabilisés. Réservation et intégration centralisées, rapports append-only, contrôles par lot, main ouverte aux autres travaux. |
| K · Autorité | Corriger un périmètre par amendement approuvé. Aucun push, merge vers main, opération destructive ou release sans autorisation explicite. Validation du plan, retrait Python et publication sont des décisions différentes. |

## Isolation et relevé avant intervention

Commandes exécutées dans /workspace avant création de la branche. Relevé sans fichiers modifiés ni non suivis.

```text
$ git status --short --branch
## agent/20261215T002804993013Z
$ git branch --show-current
agent/20261215T002804993013Z
$ git log -5 --oneline
6f7ad88 docs(architecture): record Rust migration audit and measurements
8b27dbf perf(desktop): return native opens over binary IPC
0c9deb6 docs(qa): record compression and Ubuntu 0.2.4 results
38ff8bf fix(export): restore PDF compression profiles
8d6a41c docs(qa): record Linux 0.2.3 secure export qualification
$ git worktree list --porcelain
worktree /workspace
HEAD 6f7ad881c9c6084d225e5a1d19b5435e306035b5
branch refs/heads/agent/20261215T002804993013Z
$ git branch --list
* agent/20261215T002804993013Z
  main
$ git rev-parse --show-toplevel
/workspace
$ git rev-parse HEAD
6f7ad881c9c6084d225e5a1d19b5435e306035b5
$ git tag --list
v0.1.0
v0.2.0
$ git rev-parse refs/heads/main
6f7ad881c9c6084d225e5a1d19b5435e306035b5
```

Le HEAD de l’agent et main coïncident et incluent déjà le pilote d’ouverture binaire. Aucune branche migration ni autre worktree avant intervention. La base locale est plus pertinente que le tag historique, notamment pour compression et IPC. Pas de synchronisation distante. Après contrôle d’absence du chemin, exécution de `git worktree add -b migration/python-to-native /workspace/.cache/arch-001 "$(git rev-parse refs/heads/main)"`. Le chemin imbriqué dans .cache ignoré permet de rester exclusivement dans /workspace sans rendre le checkout d’origine sale. **Conserver ce worktree** et ne pas purger ce dossier comme un cache ordinaire. Les commits sont accessibles par la référence Git même hors du dossier de travail. Ne pas présumer que le workflow hôte de récupération de la branche agent récupère cette branche secondaire.

Consignes consultées dans [AGENTS racine](../../AGENTS.md), [développement](../getting-started/DEVELOPMENT.md), [agent](../agent.md) et [sécurité](../agent-security.md). Recherche dans les chemins suivis par git ls-files de ticket, template et AGENTS. Le fichier docs/agents/AGENTS.template.md décrit des consignes d’agent, aucun modèle de ticket PDF Editor autonome identifié. [Modèle local](TICKET_TEMPLATE.md) reconstitué selon les exigences du mandat. L’ancien [ARCH-005](../architecture/RUST_MIGRATION.md) documente une autre mission qui excluait le backend et envisageait WASM. Ses mesures donnent du contexte, ses orientations ne remplacent pas ce mandat.

## Limites d’action

Documents, contrôle de cohérence, mesures et bancs isolés sur données synthétiques seulement. Aucun changement de code, UX, contrat, dépendance, licence, packaging, lock ou configuration applicative. Aucun correctif opportuniste, suppression de test ou migration de route. Les expériences ne deviennent pas du produit par renommage. Ni nouvelle distribution, ni lancement ou délégation d’un ticket prévu. Les choix détaillés restent PROPOSED tant qu’ils ne sont pas arbitrés. Les manques de qualification sont explicités et bloquent les tickets concernés.
