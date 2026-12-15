# MIG-001 — Provenance et compatibilité des composants

- Type : audit
- Lot : 00-foundation
- Priorité : P0
- Complexité : L
- Risque : critique
- Statut initial : BACKLOG
- Dépendances obligatoires : —
- Tickets impactés / ADR / contrats : MIG-006, MIG-015 · ADR-005 · dossier légal
- Parallélisable avec / conflits connus : MIG-002, MIG-003, MIG-004 sous réserve de périmètres séparés. Sérialiser toute intervention sur dossier légal.
- Agent / branche / worktree : non assigné

## 1. Contexte vérifié et références

LICENSE, scripts/redistribution.py, release-inventory.py, native_redistribution.py et LICENSE_REVIEW.md. Retrouver ces repères sur le SHA réservé dans [l’audit](../../AUDIT_CURRENT_STACK.md) et les sources. Les chemins cibles éventuels sont proposés.

## 2. Objectif et comportement attendu

Comparer les deux archives 0.8.0, les en-têtes MuPDF, les sources embarquées, fonctionnalités, polices, langues, codecs et dépendances de build.

## 3. Périmètre et exclusions

Livrable limité à dossier légal. Hors périmètre, tout changement de rendu PDF.js, tout élargissement de fonctionnalité et toute publication.

## 4. Inspection préalable obligatoire

Appliquer [AGENTS](../../AGENTS.md) même hors documentation. Vérifier status, HEAD, worktrees, diff, instructions locales et intégration de la décision de plan. Comparer les références du §1 à la base. Après visa humain, obtenir READY et réservation. Consigner les inconnues, sans engager de choix irréversible.

## 5. Architecture et contraintes

Dossier reproductible, contrôlé par une personne distincte des auteurs. Séparer preuves du build et déclarations amont. Suivre [les contrats](../../TARGET_ARCHITECTURE.md) et les ADR cités. Réserver les interfaces communes avant modification.

## 6. UX, accessibilité et interactions

N/A pour la modification d’interface, ce livrable reste hors UI. Vérifier les effets consommés par les clients sans retoucher leur présentation.

## 7. Modèle, coordonnées et historique

N/A pour une mutation d’état, les données du banc ou du dossier sont des entrées en lecture seule.

## 8. Backend, intégrité et compatibilité

N/A pour une écriture produit. Ne modifier ni originaux ni décisions de distribution. Conserver la référence exploitable indépendamment du candidat.

## 9. Sécurité, licences et performances

Utiliser les fixtures autorisées, éviter contenu, chemins et secrets dans les traces. Consigner charge et limites applicables. Aucune dépendance majeure sans accord et fiche de redistribution préalable.

## 10. Ordre de travail et fichiers

1. Établir le témoin et le cas limite du §12 depuis les références du §1.
2. Reconstituer la chaîne de preuve par OS, vérifier les obligations AGPL et les conditions du CRT.
3. Vérifier les consommateurs et attacher les preuves au §16 avant revue.

## 11. Tests obligatoires

Profils de [TEST_STRATEGY](../../TEST_STRATEGY.md) obligatoires — DOC, inventaire des sources et licence par option, reconstruction documentaire du graphe sur machine propre. Le contrôle des binaires après assemblage relève de MIG-704. Tester les cas du §12 avec un témoin qui doit échouer. Joindre commandes, nombres et codes par plateforme, justifier chaque N/A. Relancer après dernier changement.

**Cas directeur obligatoire**

Retirer volontairement la notice d’une copie de test de l’inventaire et vérifier le motif bloquant. Comparer les composants activés avec et sans tesseract et docx-output.

## 12. Non-régression et acceptation

- [ ] C1 · Produire une ligne par artefact avec version, hash, licence, source correspondante, notice, décision et approbateur.
- [ ] C2 · Refuser un jeu témoin privé de notice ou de source.
- [ ] C3 · Toute ambiguïté suspend l’intégration du composant.
- [ ] Aucune régression inexpliquée sur la référence du §1. Les contrôles obligatoires du §11 sont prouvés ou couverts par dérogation nominative.

## 13. Documentation, dette et retour arrière

Retirer la proposition ou bloquer le paquet concerné sans toucher à la licence. Consigner limites, preuve, impact sur les dépendants et dette dans ce ticket. Arrêter en cas de risque de perte ou de contrat non approuvé.

## 14. Git, commits et intégration

Contrôler git status --short --branch, git diff --check, git diff --cached --check et le diff depuis la base réservée. Commits de réalisation puis rapport citant leurs SHA. Proposer REVIEW ou BLOCKED. Seul l’intégrateur autorisé modifie le registre, vérifie et clôt. Aucun push.

## 15. Amendements de périmètre approuvés

**15 décembre 2026 · [ARCH-003](../../ARCH-003_PLAN_REMEDIATION.md)** · Découpage, preuve et affectation proposés après [ARCH-002](../../ARCH-002_INDEPENDENT_REVIEW.md). Autorisation documentaire uniquement.

- Modèle recommandé : Astra 6.3
- Effort de raisonnement recommandé : High
- Escalade : si la portée d’une licence, d’un correctif ou des métadonnées reste indécidable, passer à Astra 6.3 Extra High.
- Revue indépendante : obligatoire · droits des composants

**Critères complémentaires** · à prouver au §16 et à vérifier au §17.

- [ ] A1 · Distinguer étude, intégration et redistribution pour chaque composant, y compris wrapper, moteur modifié, Extract, OCR, fontes, CRT et contrôleur hors ligne du biffage. Consigner triples, OS minimaux, variantes et hashes de départ communs à MIG-006 et MIG-020. Un inventaire de sources ne vaut pas contrôle du binaire.

## 16. Journal d’exécution

Ajouter une entrée par tentative, sans effacer les précédentes.

- Date, agent, tentative, branche, worktree et SHA de départ —
- Prérequis intégrés, réservation, inspection et constats —
- Décisions, dérogations et écarts, lien ADR ou amendement —
- Implémentation, fichiers, contrats, compatibilité, sécurité et intégrité —
- Tests par couche (commande, environnement, nombre, résultat, code de sortie, preuve) —
- Mesures, protocole, référence, écarts et limites —
- QA manuelle, accessibilité et plateformes réellement couvertes —
- Chaque critère C1… et contrôle transversal, PASS / FAIL / NOT_RUN / BLOCKED / N/A motivé —
- Blocages, limites, documentation, dette et suites pour les dépendants —
- SHA des commits de réalisation, diff, état Git final et worktree —
- Proposition REVIEW ou BLOCKED, push non effectué —

### 15 décembre 2026 · Tentative 1 · BLOCKED proposé au coordinateur

**Base et exception.** Codex, branche `agent/20261215T221142207171Z`, arbre unique `/workspace`, Linux x86_64. Départ propre à `a39a9681310ce610f82c8f454572e81ee39ce4fd`, identique à `migration/python-to-native`. Aucun parent requis. Première tentative suspendue avant écriture, arbre et branche dédiés absents. L’utilisateur a ensuite explicitement autorisé cette base, cette branche et les commits locaux sans réservation préalable. Aucun changement de registre. Les deux lectures du registre par `git show` indiquent PLAN_APPROVED et MIG-001 READY, sans affectation IN_PROGRESS. Ni relecteur distinct, ni créneau réservé, ni identité de modèle et effort confirmés. Aucun port, profil utilisateur, build produit ou hôte de mesures mobilisé.

`git merge-base --is-ancestor be3a13f56ba0c72282a040cc21c2118e9974bf20 HEAD` retourne 128, objet absent du clone non superficiel. Le SHA de la décision reste invérifiable, sans substitution ni récupération Git. Aucune dérogation de test ou de droit. Les décisions ADR restent PROPOSED.

**Réalisation** · `42a3e05787c40356d4400af9830ebd98b01b6826`, 11 fichiers d’étude dans [le dossier MIG-001](../../../../experiments/migration-native/MIG-001/README.md). Le rapport ajoute uniquement cette entrée. Dossiers ignorés `.cache/MIG-001` et `data/output/MIG-001`. Aucun document personnel, données de test synthétiques, aucune dépendance ajoutée. Les modèles et fichiers livrés dans les archives sont examinés en tant que ressources de provenance, sans traitement de document.

| Critère | Constat d’auteur, à revoir |
|---|---|
| C1 · BLOCKED | [Inventaire](../../../../experiments/migration-native/MIG-001/inventory.tsv) de 479 lignes et 748 entrées des locks du projet reconstruites séparément. Versions, hashes, sources, notices, obligations et décisions renseignés à hauteur des preuves. Octroi sys et patchs, modèles Extract, conditions par fonte, fichiers correspondants, outils et runtimes exacts et approbateurs restent à établir. Aucun inventaire binaire disponible. |
| C2 · PASS documentaire | Sept injections en mémoire refusées avec motif, dont suppression séparée des champs notice et source. La copie privée de OFL.txt puis celle privée de mupdf-0.8.0.crate échouent chacune avec code 1 et le nom attendu. Deux reconstructions identiques après restauration. |
| C3 · PASS du refus | `--gate` retourne 2, aucune ligne autorisée, 20 configurations sans preuve binaire. Les états de suspension appliquent le principe de précaution de la fiche. Aucune décision juridique ou autorisation attribuée par l’auteur. |
| A1 · PASS documentaire, visas BLOCKED | Étude en banc, intégration et redistribution séparées. [Matrice](../../../../experiments/migration-native/MIG-001/variants.tsv) de quatre triples et cinq variantes B, T, D, TD et DEF. Minimums Windows 11 x64, Ubuntu 22.04 x64 et macOS 14 arm64 et Intel proposés, tous à arbitrer. Socle Base14 sans défauts et [hashes de transformation simulée](../../../../experiments/migration-native/MIG-001/patches.tsv) pour MIG-006 et MIG-020. Sous MSVC, macros OCR et références Extract subsistent dans le projet malgré les options Cargo coupées. Aucun droit déduit des sources. |
| Non-régression · FAIL DOC | Aucun delta applicatif, réglementaire ou de licence. Même erreur de plan et mêmes deux liens absents à la base et après modification. Aucun nouvel échec de liens. |

**Contrôles** · Python 3.12.15, Bash, Ruff 0.8.4 isolé. Depuis la racine, `D=experiments/migration-native/MIG-001`. Les preuves versionnées sont filtrées, sans traces brutes ni archives. L’empreinte des [entrées](../../../../experiments/migration-native/MIG-001/inputs.tsv) est `fa94319d5ed60de79747e30bab2abadd25dad799e7a1e388f37e9bbea819b5e4`.

| Commande ou protocole | Résultat et code |
|---|---|
| Acquisition avec curl selon le dossier, comparaison des arbres et archives | 165 entrées contrôlées. Tentative complémentaire `curl --max-time 45` sur codeload du tag 1.27.2 expirée, code 28. Transfert écarté. Comparaison par arbres Git récursifs épinglés et blobs présents dans les crates, aucune revendication sur les fichiers absents. |
| `python -ISB "$D/audit.py"` | 0. Deux locks, 82 et 30 paquets, 141 et 43 arêtes. 2 863 blobs sur 20 arbres, 16 tableaux C de ressources, 48 motifs et 3 modèles OCR. SHA-256 inventaire `c9ecb4031cc4dd340f488bde3e9a08f4731cfb798ec264754603bf95ec80c756`, project-locks.tsv ignoré `0b2cd4ca479b225d3756c8a28812ca50bd7f03fc7537979bd8a99d112e4ca0ff`. |
| `bash -n "$D/replay.sh"`, `bash "$D/replay.sh"`, `python -ISB "$D/audit.py" --gate` | 0, 0 et 2 attendu. Reconstruction locale sous env -i, HOME et TMPDIR neufs, sans consultation réseau du contrôleur. Aucun test sur VM ou machine physique vierge. |
| `ruff check "$D/audit.py"` et `ruff format --check "$D/audit.py"` | 0 et 0, un fichier. |
| `python -B scripts/check-doc-links.py` | 1. 1 116 liens à la base, 1 135 après rapport. Deux erreurs RELEASE_006.md inchangées dans docs/architecture/THIRD_PARTY_NOTICES.md ligne 32 et docs/getting-started/WINDOWS_PREVIEW.md ligne 61. |
| `python -B docs/migration-native/check.py` | 1 dès la base, Approved plan unknown commit. Le contrôle officiel du registre est interrompu. En complément seulement, appel séparé par runpy de graph, links et coverage sur les colonnes ID et dépendances du registre, code 0, 71 tickets, 104 arêtes, 34 niveaux, 827 liens, 13 routes et 29 entrées uv. |
| `sha256sum --quiet -c docs/migration-native/fixtures.sha256` | 0 sur 34 empreintes synthétiques. |
| QA, accessibilité et qualification | UI et performance N/A pour cet audit. Builds, cartes de liens, correctifs effectifs, tests installés, fonctionnement hors ligne du produit et contrôle des paquets NOT_RUN sur les quatre triples. Cargo et rustc absents. Les bancs et MIG-704 gardent ces preuves à produire après autorisation. |

**Git et suites.** Contrôles `git status --short --branch`, `git worktree list`, `git diff --check`, `git diff --stat`, variantes `--cached` et `BASE..HEAD`, `git log` et `git show --stat` avant et après réalisation. Indexation explicite. Arbre propre au commit de réalisation, rapport séparé à retrouver par `git log -1 --format=%H --grep='^docs(MIG-001): record evidence and blockers'`. Seuls le dossier et cette fiche sont concernés. Aucun push, intégration ou publication.

**Escalade §15 requise.** Transmettre à Astra 6.3 Extra High les incertitudes sur les licences, la portée des correctifs et l’attribution Producer face à l’expurgation. Aucun transfert ou avis indépendant attesté. Ne rien réintroduire dans les métadonnées. Le coordinateur doit rétablir l’ascendance vérifiable, organiser la revue droits et distribution et faire arbitrer DOC par le mainteneur. Exiger les décisions par composant, phase, hash et cible, y compris pour le contrôleur hors ligne du biffage. Maintenir MIG-006 et MIG-020 fermés, puis rapprocher leurs preuves avant MIG-010. Aucune auto-validation.

## 17. Revue et intégration

À ajouter par relecteur puis intégrateur, avec date et identité.

- Commits relus, conformité au contrat, ADR et amendements —
- Couverture critère par critère, tests relancés, environnement, codes et artefacts —
- Écarts, risques, régressions, corrections attendues et décision motivée —
- Autorisation, résolution de conflits, anciens et nouveaux SHA, commit de rapport —
- Contrôles après intégration, état du registre, statut final et porte de lot —
