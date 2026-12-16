# MIG-001 · Diagnostic de reprise du 16 décembre 2026

**Maintenir la proposition BLOCKED.** Le [registre](TICKET_REGISTRY.md) affiche encore READY, sans réservation. Le [§16](tickets/00-foundation/MIG-001-provenance-et-compatibilite-des-composants.md#16-journal-dexécution) rapporte une tentative autorisée exceptionnellement. Le coordinateur doit statuer sur cette proposition avant une reprise. Le présent diagnostic ne renseigne ni le §17 ni le registre et n’accorde aucun droit.

## Ce que le rejeu établit

La base commune est `a39a9681310ce610f82c8f454572e81ee39ce4fd`. Les objets d’origine ne sont pas résolus dans cette session. Les sujets, l’ordre, les 11 fichiers de réalisation et le seul ajout au §16 concordent avec la remise. Les empreintes des entrées et de l’inventaire concordent aussi. Cette correspondance de contenu reste à authentifier par le coordinateur.

| Rôle | SHA communiqué | Commit présent dans ce clone |
|---|---|---|
| Réalisation | `42a3e05787c40356d4400af9830ebd98b01b6826` | `b4e918de24e16ace3af88132112cdbd0d00562ca` |
| Rapport | `e4ee75b22329671bafd4fd6f6a2d1d56a285b38c` | `d5dbdffdb9b9ea2da10e62a7b2a66c1e96398fa1` |

Sur Linux x86_64, Python 3.12.15, cache initialement absent, les 165 entrées du [dossier](../../experiments/migration-native/MIG-001/README.md) ont été réacquises. Avec `D=experiments/migration-native/MIG-001`, `bash "$D/replay.sh"` retourne 0. Les deux reconstructions en environnement isolé coïncident. Les 82 archives, 2 863 blobs et 184 arêtes des deux locks sont reproductibles. Les 34 fixtures passent. Aucun binaire candidat n’a été inspecté.

| Critère | Lecture des preuves et suite |
|---|---|
| C1 · incomplet | Sur [479 lignes](../../experiments/migration-native/MIG-001/inventory.tsv), 48 ont une empreinte inconnue et 75 une notice commençant par `?`. Les ensembles se recouvrent. Aucun approbateur établi. Les 748 entrées complémentaires des locks incluent des candidats hors cible et des doublons. Rattacher chaque artefact à sa portée réelle ou à une exclusion justifiée, conserver les inconnues bloquantes. |
| C2 · reproduit | Sept mutations détectées. Sur copies, absence de OFL.txt puis de mupdf-0.8.0.crate refusée séparément avec code 1 et motif exact. |
| C3 · refus reproduit | `python -ISB "$D/audit.py" --gate` retourne 2. Dans [audit.py](../../experiments/migration-native/MIG-001/audit.py), Inventory.add fixe les quatre champs de décision et le mode de contrôle n’a aucun chemin d’approbation. Il démontre la suspension actuelle. Il ne valide pas de futurs visas. |
| A1 · matrice disponible | Les [20 combinaisons](../../experiments/migration-native/MIG-001/variants.tsv) croisent quatre triples et cinq variantes. Les autorisations sont distinctes mais non établies. Les empreintes après patch sont simulées. Les effets de liaison et le chargement restent inconnus. |

## Décisions du mainteneur et expertise indépendante

1. **Fixer les cibles d’étude.** Arbitrer la proposition Windows 11 x64 MSVC, Ubuntu 22.04 x64 GNU et macOS 14 arm64 et Intel. Se prononcer sur le socle B commun à MIG-006 et MIG-020 et sur le périmètre des essais T, D, TD et DEF. Définir les exclusions et la démonstration de parité exigée. Aucun minimum n’est qualifié.
2. **Faire instruire les droits.** Appliquer l’escalade §15 à Astra 6.3 Extra High et obtenir une seconde expertise si nécessaire. Examiner l’octroi indépendant du wrapper, de sys, des shims et des modifications, les modèles Extract, les ressources OCR, fontes, codecs, CRT et SDK. Faire établir par les autorités compétentes les droits et obligations pour chaque hash, usage et cible. Documenter séparément étude, intégration et redistribution avec décideur, date, preuve et limites. Une décision projet ne crée pas un droit manquant.
3. **Arbitrer la confidentialité.** Faire examiner l’attribution Producer et les contraintes de l’[ADR-004](adr/ADR-004-integrite.md). Ne réintroduire aucune métadonnée source dans la copie expurgée. Définir la voie du contrôleur hors ligne et ses droits avant MIG-010. Toute incertitude maintient la suspension.
4. **Rétablir l’autorité du plan.** Privilégier la restitution de l’historique approuvé. Si elle est impossible, seul le mainteneur peut ratifier explicitement une nouvelle référence après comparaison de contenu et examen des écarts. Conserver la décision initiale et la traçabilité. Aucun remplacement du SHA par simple ressemblance de sujet.

## Corrections et preuves techniques

- **Historique Git, préalable commun.** `python -B docs/migration-native/check.py` échoue avec le code 1 sur le commit approuvé `be3a13f56ba0c72282a040cc21c2118e9974bf20`, absent. Le coordinateur doit réconcilier aussi les deux paires de SHA ci-dessus, puis vérifier l’ascendance, les deux références de registre, l’identité et les ressources de la prochaine réservation. Le clone n’expose pas de branche main. Les comparaisons interbranches exigibles restent à réaliser dans le dépôt de référence.
- **Traçabilité.** Fournir sources correspondantes, textes et attributions complets, origine des ressources générées, patches, outils et conditions par cible. Relier les décisions authentifiées aux lignes de l’inventaire dans une preuve distincte ou un contrôle complémentaire. Tester qu’un visa d’étude seul, un mauvais hash, une mauvaise cible ou un avis manquant laissent les étapes non couvertes suspendues. Ne jamais rendre le contrôle positif par suppression des lignes inconnues.
- **Options.** En Release x64, MSBuild déclare les macros OCR et référence Tesseract et Extract malgré certaines options Cargo désactivées. Exposer ces références au décideur avant toute autorisation de banc. Sous Make, rapprocher les sélections et ressources générées. Si l’exclusion est requise et ne peut pas être démontrée, suspendre la variante et soumettre une correction de build ou une autre voie à nouvelle revue.
- **Ordre des preuves.** Le §11 demande la reconstruction documentaire sur machine propre. Le rejeu isolé est probant pour la reproductibilité locale. Documenter la propreté de l’hôte et rejouer sur une machine propre identifiée pour la revue. Après les visas et prérequis, MIG-006 et MIG-020 confrontent objets, transformations, ABI et modules réels. MIG-704 contrôle les paquets assemblés. Ne pas exiger ces paquets pour démarrer leur propre chaîne de prérequis. Leurs contrôles restent obligatoires à leurs étapes respectives.

## Documentation et clôture

Le contrôle global des liens retourne 1 sur les deux erreurs antérieures au ticket. La cible [RELEASE_006.md](../../RELEASE_006.md) existe à la racine. Soumettre une correction dédiée vers `../../RELEASE_006.md` dans docs/architecture/THIRD_PARTY_NOTICES.md ligne 32 et docs/getting-started/WINDOWS_PREVIEW.md ligne 61. La première notice est hachée par Inventory.project. Après correction, conserver la preuve ancienne, examiner le delta et actualiser la référence avec justification dans une reprise autorisée. Aucune dérogation DOC retenue.

Après résolution des préalables, le coordinateur confirme la réouverture et réserve la tentative suivante. L’auteur ajoute les nouvelles preuves C1–C3 et A1 au §16, rejoue DOC, le contrôle propre et les témoins négatifs, puis propose REVIEW ou BLOCKED. Le tiers indépendant renseigne le §17. Seul l’intégrateur peut inscrire DONE après contrôles et intégration autorisée.

## Ordre des prochaines sessions

Sur les 71 tickets, seuls les cinq suivants n’ont pas MIG-001 parmi leurs ancêtres. Leur éligibilité dans le graphe ne dispense pas de la [vérification de session](FIRST_WAVE.md#3-ouvrir-la-session). Aucun départ n’est actuellement confirmé dans ce clone.

| Ordre proposé | État observé et moyens requis |
|---|---|
| MIG-003 · corpus | READY. Manifeste synthétique, témoins GREF, générateurs, droits et lecteurs indépendants. Vérifier l’outillage avant affectation. |
| MIG-005 · contrat | READY. Exemples et parsing Pydantic, double génération TS et Rust hors produit, revue croisée. Peut passer avant MIG-003 si ses ressources sont prêtes. |
| MIG-009 · comparateur | BACKLOG. Réservable seulement après MIG-003 et MIG-005 DONE intégrés, vérification des SHA, des droits du banc et du passage à READY. |
| MIG-002 · mesures | READY, indépendant des trois précédents. Dès disponibilité d’un hôte exclusif et d’une référence desktop installée comparable. Faire arbitrer les cibles sans référence. |
| MIG-004 · anomalies | READY, indépendant de MIG-002. Sur référence historique avec navigateur, écran et WebView, dans une session séparée des mesures. |

Sur cet hôte, aucun affichage X11 ou Wayland configuré et ni Cargo, rustc, qpdf, pdftoppm ni LibreOffice dans le PATH constaté. Réévaluer les moyens dans chaque session. Les consommateurs directs de MIG-001 sont MIG-006, MIG-011 et MIG-020. Ils restent fermés avec leurs descendants. Aucune modification du graphe, du registre ou des critères.
