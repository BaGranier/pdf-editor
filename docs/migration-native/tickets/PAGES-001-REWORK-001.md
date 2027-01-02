# PAGES-001-REWORK-001 — Indépendance des pages, texte et fiabilité des tests

> Projet : PDF Studio Local / pdf-editor  
> Mandat proposé : 1er janvier 2027  
> Ticket parent : PAGES-001 — Modification structurelle des pages  
> Nature : correctif de régression et audit ciblé de qualification  
> Statut initial : à réserver selon le registre du dépôt. PAGES-001 reste non clôturé.

## 1. Contexte et motifs

La migration de l'ancien backend FastAPI/PyMuPDF vers le Core Rust/MuPDF-rs et Tauri est en cours. Le frontend reste React/TypeScript/PDF.js. Le code et la documentation du dépôt à la révision effectivement utilisée sont la source de vérité.

Acquis à préserver :

- PAGES-001 : 15/15 opérations réussies sur les trois profils privés (suppression, duplication, insertion vierge, déplacement et rotation) sur le candidat historique `2ac174d`.
- 30 tests Core réussis ; contrôles structurels, textuels et visuels avec QPDF, pypdf strict et Poppler.
- Correctif de verrou MuPDF qualifié sur `d264ecf` : intégrité du wrapper et du verrou Cargo contrôlée ; réserves MIG-001 maintenues.
- Lors de la recette mainteneur du 31/12/2026, compilation frontend et Rust/Tauri réussie sous WSLg et Windows MSVC, moteur MuPDF initialisé, mais le smoke réel échoue sur les deux plateformes à `native-qa FAIL step=9`. Il avait auparavant atteint `PASS step=15` dans une qualification historique MIG-MVP-004. La nature précise de l'assertion 9 reste à identifier.
- Recette manuelle WSL : déplacement, suppression et duplication de pages possibles. Deux anomalies bloquantes ou gênantes restent observées. Elles ne sont pas encore confirmées manuellement sous Windows.

| ID | Anomalie observée | Résultat requis |
|---|---|---|
| R1 | Après duplication, un texte ajouté sur l'une des pages apparaît aussi sur l'autre. | Chaque occurrence de page est éditable indépendamment, y compris après export et réouverture. |
| R2 | Le texte ajouté est affiché vectoriellement, mais le survol fait aussi apparaître un commentaire. | L'outil d'ajout de texte insère un véritable texte de page sans commentaire parasite. Les outils de commentaires restent distincts et fonctionnels. |
| R3 | Le parcours WebView automatisé s'arrête à l'étape 9 sur WSL et Windows, sans motif exploitable. | Identifier l'assertion, corriger la cause prouvée et retrouver le parcours complet, sans affaiblir ses exigences. |
| R4 | Les campagnes antérieures n'ont pas détecté R1/R2. | Évaluer la pertinence des tests, y compris leurs oracles, leurs interactions et leur adaptation à l'architecture native. |

Ces observations ne prouvent pas que les quatre anomalies ont une cause commune. Ne supposer ni l'identité partagée dans React, ni le partage d'objets PDF mutables, ni une annotation FreeText : ce sont des hypothèses à vérifier.

## 2. Objectif et limites du mandat

Rétablir les comportements ci-dessus et produire des preuves de non-régression reproductibles. Ne pas entreprendre une réécriture du moteur ou un audit exhaustif de toute la migration.

- Autoriser les correctifs limités aux couches responsables (modèle frontend, IPC, Core, export, parcours QA), uniquement après diagnostic.
- Consulter l'ancienne implémentation PyMuPDF comme référence fonctionnelle, pas comme obligation de reproduire son implémentation ni de réintroduire Python en production.
- Aucun chantier OCR, édition de texte existant, biffage, redesign, signatures, licence ou migration générale.
- Ne pas élargir le périmètre à toutes les anomalies historiques ; les consigner si elles sont pertinentes.
- Si une modification structurelle majeure du Core, du modèle d'identité ou de l'IPC est nécessaire, rendre un diagnostic et des options chiffrées qualitativement avant mise en œuvre ; demander l'arbitrage du mainteneur.

## 3. Organisation : diagnostic, DEV, QA, USER

Suivre les règles actuelles de `AGENTS.md`, `docs/agent-workflow.md`, du registre, des réservations et des guides par fonctionnalité. Vérifier si l'identifiant proposé est libre ; sinon coordonner le choix avec le mainteneur. Lire le rapport PAGES-001 et les qualifications historiques pertinentes.

| Phase | Modèle souhaité | Mandat |
|---|---|---|
| D0 — Diagnostic | Sol High | Reproduire, identifier les causes, auditer les tests pertinents, comparer la référence historique, formuler un plan limité. |
| DEV/FIX | Terra Medium ou Sol Medium si nécessaire | Réaliser les corrections et les tests convenus ; un correctif borné peut suivre D0 dans la même session. |
| QA indépendante | Luna si le lanceur la propose ; Terra Medium distinct sinon | Vérifier les résultats sur le candidat exact avec des attentes propres et une preuve indépendante. |
| USER | Mainteneur | Recette réelle Windows et WSLg, arbitrage et intégration selon les règles du dépôt. |

Le coordinateur vérifie les modèles réellement exposés et ne revendique pas un modèle si son identité effective n'est pas attestée. Si les relais ne sont pas disponibles, documenter le repli sans simuler l'indépendance.

Budget : analyse ciblée d'abord, tests rapides puis suites pertinentes ; pas de compilation complète répétée à chaque hypothèse ni de génération massive de rapports. Au maximum deux cycles FIX–QA après le premier candidat ; au-delà, demander un arbitrage selon le workflow.

## 4. D0 — Inspection et diagnostic avant modification du produit

Depuis la session réservée :

```bash
git status --short
git branch --show-current
git log -5 --oneline
git rev-parse HEAD
```

- Identifier la base réelle, les commits appliqués et les différences éventuelles de SHA après agent-apply.
- Inspecter `apps/web/src`, les tests Vitest/Playwright concernés, `apps/desktop`, le Core Rust, les commandes IPC, la logique de construction des PDF et les tests de qualification. Localiser les entrées `native:smoke` et les assertions du parcours instrumenté.
- Identifier le dernier candidat historique pertinent ayant passé l'étape 15 et un point de référence Python utilisable (SHA, fonctionnalités disponibles, limitations connues).
- Comparer en lecture seule le flux d'édition et d'export historique avec le flux natif : identité des pages / occurrences, propriété des modifications, historique, génération du contenu de page, annotations, sauvegarde et réouverture. Si une ancienne exécution est possible à coût raisonnable, rejouer les mêmes scénarios sur une fixture synthétique dans un espace isolé ; sinon distinguer comparaison statique et preuve exécutée. Ne pas rebaser, restaurer ou modifier silencieusement le dépôt courant.
- Reproduire R1 et R2 sur une fixture minimale synthétique avec un marqueur textuel unique. Déterminer si la divergence est visible dans l'état frontend avant export, le payload IPC, le document Core, le PDF exporté ou plusieurs de ces couches.
- Identifier précisément le code de l'étape 9 : nom du scénario, préconditions, assertion et valeur attendue ; collecter l'obtenu si le runtime le permet. Comparer à l'ancien passage step=15. Les logs mainteneur seuls ne prouvent pas la cause.
- Examiner l'hypothèse d'une erreur de test distincte d'une erreur produit. Si l'environnement est dépourvu de WebView, obtenir autant de preuves ciblées que possible hors UI et fournir une commande diagnostique courte pour le mainteneur, sans inventer de reproduction.

Livrable D0 : tableau R1–R4 avec hypothèse confirmée/infirmée/non vérifiée, localisation dans le code, preuve, impact, correctif proposé et risque. Ne pas modifier le produit à l'aveugle si la cause reste indéterminée.

## 5. Correctifs fonctionnels

### 5.1. R1 — Indépendance des pages dupliquées

- Deux occurrences dupliquées doivent avoir des identités logiques distinctes, stables dans les opérations de déplacement, rotation et historique.
- Les modifications et annotations nouvellement créées sur l'une n'affectent pas l'autre. Les objets préexistants copiés et éditables doivent être indépendants lors d'une modification, selon les sémantiques de duplication documentées.
- Inspecter l'association entre edits et occurrences, identifiants de pages, cache, payload, ressources et objets PDF. Ne pas utiliser un indice de page instable comme seule identité si cela crée des collisions.
- Empêcher les mutations partagées (aliasing) aux frontières réellement concernées ; la mutualisation de ressources immuables est acceptable. Ne pas dupliquer aveuglément tout le graphe PDF.
- Préserver les liens, signets, annotations, miniatures et autres relations qualifiées sous PAGES-001 ; ne pas relâcher les protections déjà mises en place pour les références invalides.
- Correctitude avant et après sauvegarde/export, annulation/rétablissement et réouverture.

### 5.2. R2 — Texte et commentaire

- Identifier le type d'objet et la représentation réellement produits par l'outil d'ajout de texte (overlay frontend, annotation PDF, flux de contenu ou combinaison).
- Un ajout de texte ordinaire doit rester vectoriel, lisible, extractible et non rasterisé ; il ne doit ni produire un commentaire parasite ni afficher son contenu dans une bulle au survol non intentionnellement.
- Après export et après réouverture dans un lecteur indépendant, vérifier que le texte appartient au contenu textuel de page et que l'ajout n'a pas créé de nouvelle annotation de commentaire. Si le comportement historique ou une contrainte technique impose une autre représentation, solliciter un arbitrage avant de changer la sémantique convenue.
- Préserver position et style qualifiés, coordonnées PDF, zoom/rotation, sélection, historique, dirty state et sauvegarde. Conserver intactes les annotations/commentaires existants et l'usage de l'outil commentaire explicite.
- Ne pas masquer globalement les infobulles, supprimer toutes les annotations ou aplatir/rasteriser le document pour faire disparaître le symptôme. Pas de nouvelle fonctionnalité d'édition de texte existant.

### 5.3. R3 — Parcours WebView

- Corriger le produit si l'assertion step=9 est valide et révèle une régression ; corriger le test uniquement si son attente ou son infrastructure est démontrée obsolète ou erronée.
- Conserver un diagnostic par étape : nom, condition attendue, valeur/état obtenu, statut, code d'erreur pertinent, et contexte minimal non privé.
- Les changements liés au harnais doivent être testables, et une erreur intentionnelle doit encore conduire à un échec.
- Ne pas supprimer l'étape 9, modifier arbitrairement ses attentes ou ajouter un délai sans preuve d'un problème de synchronisation. Ne pas transformer un échec réel en succès.
- La vraie WebView doit atteindre le critère historiquement requis (step=15, ou équivalent strictement justifié si les étapes sont renommées). Un E2E mocké ne suffit pas pour acquitter R3.

## 6. R4 — Audit de pertinence des tests existants

### Inventaire ciblé

Inventorier les tests et assertions qui revendiquent la couverture de : structure des pages et identité des occurrences, duplication/édition, ajout de texte et annotations, historique, sauvegarde/export, IPC natif, verrou MuPDF, smoke WebView, fixtures/oracles correspondants. Inclure les tests historiques Python et navigateur concernés, mais ne pas exiger une inspection ligne à ligne des centaines de tests sans rapport.

Pour chaque test pertinent, renseigner un tableau (regrouper les cas homogènes si leur justification est identique) :

| ID / fichier et cas | Contrat fonctionnel | Couche réellement exercée | Oracle / dépendances | État observé avant FIX | Classification | Justification | Action | Preuve après FIX |
|---|---|---|---|---|---|---|---|---|
| À compléter | | | | | | | | |

Classifications :

- **VALIDE** : contrat actuel, assertions significatives, couche appropriée ; conserver.
- **INCOMPLET** : contrat valide mais couverture insuffisante (p. ex. duplication seule sans mutation de la copie) ; compléter.
- **CADUC** : assertion fondée sur une architecture, un contrat ou une fonctionnalité explicitement remplacés ; preuve obligatoire du changement et couverture équivalente si le besoin fonctionnel demeure.
- **MOCK_LIMITÉ** : valide pour sa couche, mais incapable de prouver le comportement natif réel ; conserver avec portée explicite.
- **FLAKY / DÉFECTUEUX** : instabilité, faux positif, oracle erroné, dépendance à l'ordre, attente de timing ou fixture non représentative ; reproduire et corriger.
- **HISTORIQUE** : utile comme référence de parité mais non applicable tel quel au produit natif ; conserver et signaler son rôle.
- **NON_ÉVALUÉ** : manque d'accès, d'environnement ou de preuve ; indiquer la raison.

Règles :

1. Un test rouge n'est pas caduc parce qu'il est rouge ; un test vert n'est pas pertinent parce qu'il est vert.
2. Examiner les assertions et les oracles, pas seulement les noms ou les totaux de suites. Identifier les tests qui vérifient seulement une réponse IPC réussie, un nombre de pages, un snapshot ou l'absence de crash sans vérifier l'effet métier.
3. Vérifier notamment : indépendance après mutation, lien entre occurrence et résultat exporté, présence réelle du texte sur la page, absence de commentaire ajouté, préservation des commentaires existants.
4. Si une attente historique Python diffère de l'architecture actuelle, distinguer contrat fonctionnel toujours requis et détail d'implémentation abandonné. Ne pas déclarer caduque une fonctionnalité perdue involontairement lors de la migration.
5. Pour chaque test changé, expliquer l'ancienne attente, sa validité réelle et la nouvelle attente. Séparer autant que possible le commit de tests/harnais du correctif produit.
6. Aucun retrait silencieux, aucun skip ajouté sans motif ni remplacement du besoin couvert, aucun changement d'oracle dans le seul but de correspondre à un résultat erroné.
7. Si la suppression d'un test réellement caduc élimine une couverture sans remplacement, demander l'arbitrage du mainteneur. Conserver les preuves et verdicts historiques ; ne pas réécrire leurs résultats.
8. Définir les oracles à partir des exigences fonctionnelles, de la référence historique corroborée et/ou d'une inspection indépendante du PDF, pas exclusivement à partir des helpers DEV.
9. Produire un bilan chiffré par classification, les lacunes comblées et les lacunes restantes. Les comptages ne remplacent pas les preuves.

## 7. Scénarios de non-régression obligatoires

Utiliser des fixtures synthétiques minimales versionnables et déterministes, puis le corpus privé pour les vérifications autorisées. Les tests de défaut doivent, autant que possible, échouer sur la base avant correctif et réussir après celui-ci. Si un défaut n'est pas reproductible dans une couche, démontrer la limite et le couvrir dans la couche adaptée.

| ID | Séquence | Oracle attendu |
|---|---|---|
| I01 | Ouvrir → dupliquer A → ajouter un texte unique à la copie B | A inchangée, texte présent une seule fois dans B. Vérifier avant et après export/réouverture. |
| I02 | Éditer A après duplication → éditer B avec un autre marqueur → exporter | Deux contenus indépendants ; aucune contamination croisée. |
| I03 | Dupliquer une page déjà éditée → modifier la copie puis l'original | Les modifications antérieures sont copiées selon le contrat historique ; les mutations ultérieures restent indépendantes. |
| I04 | Dupliquer → déplacer/rotater → éditer une occurrence → Undo/Redo → exporter | Bonne occurrence, ordre, géométrie, historique et dirty state cohérents ; document original intact. |
| I05 | Ajouter du texte via l'outil texte → survol → exporter → rouvrir dans un lecteur indépendant | Texte vectoriel extractible à la position attendue ; pas de bulle/commentaire involontaire ni d'annotation parasite nouvelle. |
| I06 | Créer un vrai commentaire, puis ajouter du texte sur la même page | Les deux outils ont des comportements distincts ; vrai commentaire conservé après export. |
| I07 | Dupliquer une page possédant annotations/liens, puis modifier uniquement la copie | Navigation et relations préservées, absence de mutation partagée, structures valides. |
| I08 | Rejouer le parcours WebView complet, en particulier étape 9 | Assertion métier valide, diagnostic informatif en cas d'échec, parcours terminé. |
| I09 | Injecter un résultat volontairement faux dans un test isolé (p. ex. même identifiant ou texte sur les deux pages) | L'oracle de régression refuse le résultat ; restaurer la fixture, sans altérer la production. |
| I10 | Deux documents ouverts : dupliquer/éditer dans l'un | Autre document inchangé, historique/export isolés. |

Contrôles des PDF exportés : inspection textuelle et des annotations sur chaque page, nombre et ordre, rendu approprié, QPDF, pypdf strict et/ou Poppler selon la propriété recherchée. Une égalité binaire des exports entre moteurs n'est pas requise ; les invariants fonctionnels le sont. Tenir compte des textes invisibles et rotations sur les fixtures complexes. Comparaison avant/après de l'intégrité de la source, sans reporter d'empreinte privée dans Git.

Rejouer les 15 opérations PAGES-001 sur les trois profils lorsque le corpus est autorisé et monté. Les résultats historiques restent rattachés à leurs candidats ; pas de report automatique de PASS sur une nouvelle révision.

## 8. Qualification technique et indépendante

Adapter les commandes aux scripts réels et versions verrouillées du repo ; n'inventer aucun script. Ordre conseillé :

1. Inventaire/audit des tests, reproduction minimale et vérification du verrou (test `mupdf-profile.test.mjs` s'il est toujours disponible).
2. Tests ciblés Core et frontend/IPC ; preuve avant/après des scénarios I01–I10 applicables.
3. Suites de non-régression des couches touchées (Core, Vitest/Playwright ciblés, typecheck/lint pertinents), vérification des exports.
4. Qualification privée autorisée et QA indépendante sur le SHA candidat. La QA peut réutiliser les outils/runners DEV, mais doit vérifier au moins R1 et R2 par des assertions propres et via une inspection PDF indépendante. Vérifier également l'audit de caducité et les tests modifiés/retirés.
5. Vérification du vrai build et parcours WebView dans l'environnement disponible. À défaut, NOT_RUN et recette mainteneur ; ni la réussite de la compilation seule ni un mock ne valent une réussite graphique.
6. Vérifications Git et documentaires, sans rebuild redondant.

Pour chaque commande : SHA testé, OS/runtime, résultat, nombre de tests, durée si disponible, preuve locale et limites. Séparer PASS, FAIL, NOT_RUN, PARTIAL et défaut de l'environnement conformément au workflow en vigueur. Aucune validation fictive.

Préserver le verrou MuPDF et Cargo.lock. Si un changement autorisé du wrapper couvert par l'empreinte est indispensable, identifier et vérifier les octets divergents puis actualiser le verrou en cohérence avec la procédure existante ; ne jamais désactiver son contrôle. MIG-001 reste BLOCKED.

## 9. Données privées et stockage

- Utiliser exclusivement le corpus autorisé monté en lecture seule à `/workspace/data/input/qa-private/` et les profils logiques C01/C02/C03 ou T1/T2/T3. À défaut, traces synthétiques et qualification privée NOT_RUN.
- Ne pas écrire dans le corpus, ne pas créer de copie suivie, ne pas envoyer de documents ni de contenus/empreintes privées dans les commits, rapports partagés ou archives sélectives. Les preuves détaillées privées restent dans l'espace local ignoré prévu ; synthétiser les résultats sans contenu sensible. Respecter les restrictions INFRA-001/002.
- Aucun nettoyage réel de sessions/archives/caches, ni téléchargement de dépendances non maîtrisé, ni modification de l'environnement hôte sans autorisation. Ne pas conserver de build volumineux supplémentaire sans raison.

## 10. Recette mainteneur WSLg et Windows MSVC

Intégrer localement le candidat testé uniquement selon la procédure autorisée et relever le SHA effectif. Synchroniser les deux checkouts par le mécanisme choisi par le mainteneur ; aucun push automatique. Vérifier que le binaire lancé correspond au build de la bonne révision (attention à la sélection du dernier binaire par native:start).

WSL, depuis la racine hôte en session graphique :

```bash
git rev-parse HEAD
npm --prefix apps/desktop run native:smoke
npm --prefix apps/desktop run native:start
```

Windows, depuis Developer PowerShell x64 avec MSVC :

```powershell
git rev-parse HEAD
npm.cmd --prefix apps/desktop run native:smoke
npm.cmd --prefix apps/desktop run native:start
```

Installer les dépendances web si absentes selon la procédure du repo. Le smoke reconstruit avant lancement ; ne pas substituer un ancien binaire à la qualification du candidat. Si le smoke échoue, relever le premier diagnostic précis et le journal ; le lancement manuel éventuel reste une preuve distincte.

Sur chaque OS :

1. Dupliquer une page d'un PDF ; ajouter un texte sur la copie uniquement ; puis un texte différent sur l'original.
2. Vérifier miniatures, indépendance visuelle, Undo/Redo et réordonner les pages.
3. Survoler le texte ajouté (aucun commentaire parasite), ajouter un vrai commentaire (fonctionnement normal).
4. Exporter sous un nouveau nom, rouvrir dans l'éditeur et dans un lecteur indépendant ; vérifier pages, texte, liens et commentaires.
5. Réaliser au moins le scénario duplication/édition sur chacun des trois profils et consigner les écarts ; effectuer les autres opérations PAGES-001 de non-régression.
6. Remettre les verdicts de smoke et de recette séparément par plateforme. Ne pas écraser les originaux.

## 11. Critères d'acceptation et rapport attendu

- [ ] R1 et R2 : causes démontrées, corrections limitées et preuves avant/après ; scénarios composés I01–I07/I10 réellement vérifiés à leurs couches pertinentes.
- [ ] R3 : étape 9 identifiée ; diagnostic exploitable ; assertion valide restaurée ou correction de test justifiée ; parcours réel réussi sur les plateformes exigées, sinon réserve explicite.
- [ ] R4 : inventaire ciblé des tests, classifications motivées, écarts de parité, modifications de tests justifiées et preuves de sensibilité des oracles (I09).
- [ ] Les 15 opérations PAGES-001 et les tests Core/frontend pertinents sont requalifiés sur le candidat lorsque les moyens sont disponibles ; toute absence de requalification est explicite et interdit de revendiquer une qualification complète.
- [ ] Les fichiers originaux, annotations légitimes et protections de provenance sont préservés.
- [ ] QA indépendante sur un candidat identifié, avec preuves distinctes et état des cas non exécutés.
- [ ] Recette USER WSL/Windows et décision d'intégration distinctes des résultats DEV/QA.
- [ ] `git diff --check`, contrôles documentaires et registre passés ; commits locaux propres, aucun push.

Rapport dans ce ticket (ou emplacement imposé par le repo) : causes et preuves, références historiques, tableau d'audit des tests et bilan, modifications et justification, résultats par scénario/couche, preuves QA, limites de l'environnement, risques résiduels et recette USER. Actualiser le registre et PAGES-001 par référence sans effacer les verdicts historiques.

La réussite du Core seule ne clôture pas PAGES-001. Ne pas lancer TEXT-001/OCR-001/REDACTION-001 pendant cette mission. Si un problème structurel ou des essais bloquants empêchent la clôture, présenter des options au mainteneur. Les preuves non réalisées restent NOT_RUN ; seul le mainteneur peut accepter explicitement les réserves et décider de la suite. Respecter la convention de clôture explicite en cas de passage à un autre ticket, sans transformer un échec connu en PASS.

## 12. D0 · 1er janvier 2027

Base centrale et de session `49826fb91a2c8add548a20d9e42e7c1054e270b1`, réservation `32bb2d6d2b088c917a2c36d60c80302cb2c0620d`, branche `agent/20270101T194125956258Z`. La base contient les applications locales `fb7a9b1` et `03e40a7` des reprises T2 et démarrage. Les SHA historiques `2ac174d` et `d264ecf` désignent leurs propres candidats. Le contrôle documentaire a été étendu au suffixe `-REWORK-NNN` pour inscrire l’identifiant demandé. D0 assuré par Codex, profil effectif non attesté. Environnement Debian 12 x86-64, Node 22.22.0, Python 3.12.16.

| ID | Conclusion avant FIX | Preuve et portée | Correctif borné et risque |
|---|---|---|---|
| R1 | Partage **confirmé dans le frontend**. Collision des `OrganizedPage.id` infirmée. | `App.addOrganizedPages` crée un ID neuf. En lecture, `PdfViewer` indexe les éditions par `edit.page` et fournit le même tableau aux deux occurrences. En export, `native/adapter.itemsFor` distribue aussi ce tableau à chaque `pageId`. Le test ciblé ajoute `ONLY-COPY-4201` sur B, navigue sur A et trouve le champ parasite. Le Core reçoit déjà des listes par occurrence et `lib.rs` crée un nouvel objet Page. Le partage de ressources PDF n’explique pas la reproduction. | Réutiliser l’ID existant pour l’affectation des éditions natives, la copie des modifications et la sélection. Garder la coordonnée source pour le rendu PDF.js et le même IPC. Risque sur les notes importées, le copier-coller, les calques, l’historique et les formulaires. |
| R2 | Représentation **confirmée**. | `native/adapter.convert` émet `Mark(text)` et `pdf-core/editing.add_mark` inscrit `/Subtype /FreeText`, `/Contents` et `/AP`. Le témoin synthétique suivi `crates/pdf-core/cardinal-text.pdf` contient quatre de ces annotations. Le test Core historique compte seulement les notes éditables filtrées par `notes::list`. Le survol de la WebView réelle reste à vérifier. | Émettre le même texte vectoriel en contenu de page, isoler ressources et flux de chaque occurrence, préserver les vraies notes. Le texte source qualifié utilise une grammaire de flux bornée dans `text.rs`. Préserver sa qualification lors de l’ajout et de la réouverture, ainsi que l’ordre des vérifications et les limites de géométrie. |
| R3 | Assertion **identifiée et contredite** par le contrat PAGES-001. | `qa.js` ouvre le troisième document (`gref-a.pdf`), attend un rendu, ouvre Organiser puis exige suppression A1 désactivée, titre contenant `destinations`, duplication A2 désactivée. Le test Core `preserves_forms_and_refuses_to_delete_or_duplicate_widgets` prescrit sur ce même fichier `can_delete == [true, false]`. L’ancien Core gardait A1 car elle était cible d’un lien A2. Depuis `26fe643`, il autorise sa suppression et nettoie les références, tout en protégeant le widget A2. La première condition `!remove.disabled` suffit à faire échouer l’ancien test sur le contrat courant. Le retour des deux postes n’identifie pas la sous-condition réellement atteinte. | Vérifier les capacités courantes du GREF, conserver au minimum le refus réel de suppression/duplication du widget, le refus indépendant du graphe hors contrat et l’état inchangé après tentative. Donner un diagnostic précis sans modifier le critère de sortie 15. |
| R4 | Lacunes **confirmées**. | Le test frontend historique de duplication vérifie ordre, source, historique et isolation d’onglet sans ajouter d’édition. Le scénario Python combiné exige le même texte aux deux sorties de B car il adresse leur source commune. Les oracles MVP-003 contrôlent explicitement une annotation FreeText et sa peinture. | Conserver ces résultats dans leur périmètre et ajouter des oracles d’occurrence et de contenu par page, avec vrais commentaires et témoin négatif. |

Reproduction R1 sur le produit de base, avec le test de diagnostic seul, `TMPDIR=/workspace/.cache/pages-rework/tmp npm test -- --run src/NativeOrganizeApp.test.tsx -t 'keeps text'` depuis `apps/web`. Un échec fonctionnel, deux tests filtrés, 3,69 s. Trace `.cache/pages-rework/r1-base.log`. Les itérations précédentes ont ajusté la géométrie simulée et la navigation vers l’original afin d’atteindre l’assertion métier.

Référence historique PyMuPDF sur `49826fb` (`services/pdf-engine`, dernière modification de `main.py` à `28acc53`). La composition via pypdf indexe les éditions par couple document/page source, puis PyMuPDF applique un `Shape.insert_textbox` au PDF composé. Le test `test_applies_text_to_reordered_duplicated_and_rotated_output_pages` prouve la duplication et la rotation d’une page portant déjà du texte ajouté. L’ancien contrat d’export n’adresse pas deux éditions indépendantes sur deux occurrences de la même source. L’éditeur partageait aussi les overlays par page source. La parité utile est le texte vectoriel dans le contenu et la transmission de l’état antérieur lors d’une duplication. La séparation après duplication est l’exigence explicite du présent ticket.

Dernière campagne historique pertinente documentée à `94b893d`, parent produit `03e0ef8`, MIG-MVP-004 du 27 décembre 2026. Le rapport associe le vrai `PASS step=15` à la campagne, sans publier un SHA de test distinct du parent produit. `qa.js` et `gref-a.pdf` sont identiques à cette référence. Le changement de contrat est dans le Core et sa projection UI.

### Preuves complémentaires D0

- Référence exécutée avec `uv sync --locked --no-python-downloads` dans un environnement local ignoré. Depuis `services/pdf-engine`, `python -B -m pytest -q -p no:cacheprovider tests/test_export_organize.py -k 'duplicate or multiple_text_blocks or overlapping_visual_edits'` avec `--basetemp` local. 4 PASS, 19 filtres, 1,85 s, PyMuPDF 1.26.3, pypdf 6.14.2. Trace `.cache/pages-rework/py-reference.log`. Cette campagne exerce le backend historique sur ses fixtures synthétiques, sans prétendre au ciblage d’une occurrence éditée indépendamment.
- R2, `PdfReader(strict=True)` sur le PDF cardinal versionné. Quatre pages avec `/FreeText` et `/Contents (QA ANGLE)` dans les annotations. Zéro page avec `QA ANGLE` dans `extract_text()`. Trace `.cache/pages-rework/r2-base.log`. Cette lecture indépendante établit le type d’objet du témoin historique et sert de défaut injecté pour un oracle d’extraction.
- `node --test apps/desktop/mupdf-profile.test.mjs` sur `071d834`, 1 PASS, 0,37 s. Le verrou détecte le changement contrôlé dans le wrapper avant lancement. `sha256sum --quiet -c docs/migration-native/fixtures.sha256` et `python -B scripts/check-doc-links.py` au code 0, 1 630 liens contrôlés, aucune rupture, une exception documentée préexistante.

### Inventaire ciblé des tests avant FIX

Chaque ligne représente un groupe homogène pour le décompte. Les verdicts datés restent liés à leur SHA. Les lignes modifiées doivent être recoupées sur le candidat DEV et par la QA.

| Groupe, fichier et cas | Contrat et couche réellement exercée | Oracle et état avant FIX | Classification et justification | Action attendue |
|---|---|---|---|---|
| A01 · `NativeOrganizeApp.test.tsx`, duplication de plage, rotation/annulation, page vierge, second onglet | Organisation et état React, ouverture simulée | Indices source, ordre, dirty, historique. Historique PASS | INCOMPLET · absence de modification sur une copie | Conserver, ajouter création et mutation sur deux occurrences et vérifier les changements IPC |
| A02 · `NativeOrganizeApp.test.tsx`, restriction de signet | Refus UI et historique, capacités IPC simulées | Contrôles désactivés et plan/Undo inchangés. Historique PASS | MOCK_LIMITÉ · métadonnées imposées par le test | Conserver et vérifier la capacité native sur des témoins indépendants |
| A03 · `native/adapter.test.tsx`, `native.test.ts`, texte, note, propriétaire, preview/save | Sérialisation des édits et transaction frontend | Rectangles, angles, texte, validations, snapshot de corps et annulation simulée. Historique PASS | MOCK_LIMITÉ · un bon corps IPC ne démontre ni l’effet réel ni la réouverture | Ajouter un témoin à deux occurrences, conserver les cas de forme et annulation |
| A04 · `editing/state.test.ts`, `native/importHistory.test.ts` | Historique, dirty, imports transitifs et cycles | Snapshots et révisions en mémoire, interdiction de fermeture du donneur concerné. Historique PASS | VALIDE · invariants locaux vérifiables à cette couche | Conserver, couvrir la copie d’éditions dans le même instant d’historique que la copie de page |
| A05 · `e2e/native/workspace.spec.ts`, `geometry.spec.ts`, `reader.spec.ts` | Parcours navigateur, géométrie à plusieurs zooms, formulaire et dialogues | Bbox, gestes, corps d’export, historique, lectures PDF.js. IPC simulée sur les interactions natives. Historique PASS | MOCK_LIMITÉ · la fixture de sortie ne provient pas des gestes de ce test | Conserver, tester la génération de PDF et la vraie WebView séparément |
| A06 · `pdf-core/tests/pages.rs`, `independent_copies_and_blank` | Construction de pages distinctes en Rust | Rotations en réouverture et export témoin. Historique PASS | INCOMPLET · ni mutation ciblée ni recherche d’un texte parasite | Ajouter un texte différent par occurrence et vérifier le contenu réellement exporté |
| A07 · `pdf-core/tests/pages.rs`, `duplicates_popup_and_edits_only_the_copied_annotation`, tests `relations.rs` et `verify{,_compat}.py` | Duplication de note/Popup, liens, vignettes et autres relations | Xrefs distinctes, révision de la note de copie seule, oracle indépendant pypdf/QPDF/Poppler et injection d’un lien erroné. Historique PASS | VALIDE · inspecte l’effet sur le graphe copié | Conserver, rejouer sur le candidat |
| A08 · `pdf-core/tests/pages.rs`, `courier_fit_and_note_are_distinct_on_rotated_crop`, `cardinal_free_text_on_intrinsically_rotated_crops` | Fit Courier, coordonnées et angles du texte exporté | Compte des notes via un filtre qui exclut FreeText, rectangles, rotation, refus d’angle et de débordement. Historique PASS | INCOMPLET · l’oracle n’impose aucune extraction depuis le contenu de page | Garder les invariants de géométrie et vérifier extraction, style et liste réelle d’annotations |
| A09 · `pdf-core/tests/pages.rs`, `preserves_forms_and_refuses_to_delete_or_duplicate_widgets`, refus de graphes et références non qualifiés | Protection des champs, destinations et catalogues | `Access`, capacités par page, erreurs avant composition, rotations acceptées. Historique PASS | VALIDE · référence directe pour l’étape 9 | Conserver, dissocier le widget protégé du lien remappable |
| A10 · `src/native/mod.rs`, `rejects_extra_edits_and_mismatched_occurrences`, `rejects_foreign_occurrences_and_ambiguous_edits`, `revisions_are_exclusive_and_bound_to_the_prepared_plan` | Contrat et atomicité IPC | Rejet d’un autre propriétaire ou d’un changement ambigu, réservation de révision. Historique PASS, exécution locale à qualifier | VALIDE · contrôle les frontières d’autorisation en entrée | Conserver, vérifier que les nouveaux édits empruntent cette interface inchangée |
| A11 · `mupdf-profile.test.mjs` | Provenance du wrapper au lancement | Divergence injectée et échec avant lancement. PASS 1/1 | VALIDE · sensible à l’altération contrôlée | Rejouer sur le candidat et vérifier l’absence de changement du verrou |
| A12 · `qa.js` étape 9, `qa.rs` | Droit de suppression d’A1, refus widget A2, absence de mutation | Échec USER à l’étape 9, prédicat A1 devenu incompatible avec `can_delete`. `catch` sans motif | FLAKY / DÉFECTUEUX · attente obsolète démontrée et diagnostic insuffisant | Réancrer le refus sur le widget, garder le graphe hors contrat et exiger un résultat `step=15` |
| A13 · `qa.js` étapes 5–8 et 10–15, `smoke.mjs` | Sauvegarde, dialogues instrumentés, formulaire, texte existant, conversions, greffe | Vraie WebView, copies, fermeture et présence d’artefacts, PASS historique MIG-MVP-004. NOT_RUN local | VALIDE · exerce les composants avec le vrai moteur | Conserver les assertions et exiger la recette WSLg/Windows |
| A14 · `test_export_organize.py`, texte et duplication/rotation PyMuPDF | Parité historique de rendu et masque d’adresse par page source | pypdf strict/PyMuPDF, texte par page, style et contenu source intact. PASS ciblé 4/4 | HISTORIQUE · la même modification est attendue sur les deux sorties car elle précède la duplication | Conserver comme référence de reprise du texte et du style |
| A15 · `experiments/migration-native/MIG-MVP-003/{verify,visual}.py` et `MIG-MVP-003-REWORK-003/verify.py`, assertions ajout de texte | Oracles indépendants du texte natif historique | Annotation `/FreeText` obligatoire, vérification de `/AP`, rectangles et pixels. PASS historique | CADUC · oracle FreeText pour le présent contrat, valide pour les sorties historiques | Conserver les scripts et preuves historiques. Remplacer ce contrôle dans la campagne courante par extraction et rendu du contenu, avec les mêmes invariants de placement |

Bilan de l’inventaire initial · 6 VALIDE, 3 INCOMPLET, 3 MOCK_LIMITÉ, 1 FLAKY / DÉFECTUEUX, 1 HISTORIQUE, 1 CADUC. Les preuves synthétiques détectent déjà R1 et R2 sur le produit de base. La vraie WebView et les essais de publication et réouverture côté mainteneur nécessitent leurs propres preuves.

## 13. Remise DEV et cycle FIX–QA · 1er janvier 2027

D0 `071d834`, audit historique `6133a4e`. Relais DEV `pages_dev` sur le harnais (`016d2bd`), puis Codex sur les compléments du harnais `035c60d`, l’affectation des éditions `e0f5db0` et le contenu de page `d0eac90`. La variante Terra Medium a été demandée au lanceur pour les agents DEV et QA en contexte neuf. Le profil de Codex et le modèle effectif de chaque agent ne sont pas attestés par une télémétrie indépendante. Aucun arbitrage architectural nécessaire. L’ID d’occurrence, le plan Rust, le schéma IPC et les références d’annotation du Core existaient déjà.

- **R1.** Les outils actifs attachent leurs éditions à l’ID de l’occurrence native initiant le geste. Les éditions remontées de la source restent attachées à ses occurrences originales. Dupliquer inscrit le plan et ses éditions copiées ensemble dans l’historique. Une copie reçoit des identifiants d’édition distincts, y compris pour les notes importées. Leur xref d’origine reste disponible pour la réaffectation déjà assurée par le Core. Les miniatures et PDF.js continuent à lire la géométrie de la page source. La sélection des commentaires, les calques et le collage utilisent désormais le plan courant.
- **R2.** Le texte est peint par des opérateurs PDF dans un Form XObject référencé depuis le flux de contenu de la page. Les dictionnaires de ressources et tableaux de flux édités sont propres à cette occurrence. Le Core contrôle après réouverture l’appel du Form, son texte et le compte des annotations. Le chemin du span source qualifié sait relire le flux original préservé dans cette enveloppe. Les annotations légitimes gardent leurs propres apparences et restent au-dessus du contenu de page dans le PDF.
- **R3.** L’étape 9 vérifie A1 autorisée et vérifie le refus réel de suppression et de duplication d’A2, où réside le widget. Les tentatives refusées doivent laisser plan, état dirty et historique intacts. Le témoin synthétique `pdf-links-layout.pdf` rétablit un contrôle séparé d’un graphe hors contrat. Les étapes 10 à 15 conservent leurs vérifications, notamment `EDIT 2` sur la copie réouverte. Le harnais remonte le nom, l’attendu, l’obtenu et un code borné pour les refus, interactions et délais instrumentés. Les autres exceptions ont un diagnostic de repli par étape et ligne si disponible. Le lanceur exige toujours une fermeture réelle et `PASS step=15`.

### Compléments à la référence et à l’audit

Le même marqueur `ONLY-COPY-4201` a été soumis au moteur historique sur deux occurrences adjacentes d’une page synthétique. Le plan Python n’a que l’adresse de la source. PyMuPDF retrouve le marqueur une fois sur chacune des deux sorties et aucune annotation. Les occurrences exportées ont le même xref dans ce cas particulier, et pypdf strict refuse l’arbre. La source est intacte. Dans R1, le frontend natif partage les modifications avant export, puis le Core écrit des objets Page distincts. Trace `.cache/pages-rework/py-reference-duplicate-replay.log`, Python 3.12.16, exécution 2,39 s. Le test Python historique comportant deux sources et une rotation maintient son résultat PASS dans ce périmètre.

Les groupes A01/A03 reçoivent une assertion d’indépendance dans l’interface et une vérification d’adresse IPC après copie, rotation et Undo/Redo. A06/A08 gagnent les assertions de publication avec notes légitimes et réouverture du span source. Le nouveau [vérificateur synthétique](../../../experiments/migration-native/PAGES-001/verify_rework.py) reprend les assertions indépendantes de la QA et ajoute le contrôle de correspondance des destinations, deux témoins négatifs et la comparaison de la position de l’encre sur les quatre rotations avec Poppler. Les oracles A15 historiques restent utilisables sur leurs sorties historiques. A12 remplace uniquement l’attente de blocage sur A1 et conserve le refus sans mutation sur le widget et sur un graphe hors contrat. Aucun skip ni retrait de test.

A16 · `ExportPresentationApp.test.tsx`, navigation et présentation après des actions de sauvegarde, DOM/canvas simulés. L’attente d’ouverture à la ligne 105 a échoué dans la suite complète sur `d0eac90` puis les trois tests ont passé en isolé et dans la suite sur `de4b202`. Classification FLAKY / DÉFECTUEUX pour l’intermittence observée. La cause n’est pas établie. Le symptôme précis diffère du test de sauvegarde intermittent rapporté dans PAGES-001. Aucune modification de ce test. Bilan avec A16 · 6 VALIDE, 3 INCOMPLET, 3 MOCK_LIMITÉ, 2 FLAKY / DÉFECTUEUX, 1 HISTORIQUE, 1 CADUC pour le présent contrat.

### Contrôles et preuves

Debian 12 x86-64, Node 22.22.0, Rust/Cargo 1.101.0, MuPDF 1.27.2 / mupdf-rs 0.8.0, Python 3.12.16, pypdf 6.14.2, QPDF 11.3.0, Poppler 22.12.0, Pillow 11.3.0. Les outils de qualification ajoutés ont été installés dans `.cache/pages-rework/`, sans changer les dépendances du produit. Le premier essai Core a échoué faute d’en-têtes C pour bindgen. Le rejeu a utilisé le chemin d’en-têtes de GCC dans `BINDGEN_EXTRA_CLANG_ARGS` et le profil Core verrouillé. Un appel npm avec un nom de script inexistant a écrit son journal par défaut hors du dépôt. Les commandes suivantes ont utilisé le cache npm local.

| SHA exécuté | Commande ou essai | Résultat et preuve locale |
|---|---|---|
| `016d2bd`, Core de base | `cargo test --locked -p pdf-core --test pages preserves_forms_and_refuses_to_delete_or_duplicate_widgets` | PASS 1/1. Confirme réellement le contrat qui contredit l’ancien prédicat A1. `.cache/pages-rework/core-d0-retry.log` |
| `d0eac90`, QA indépendante `pages_qa` | `cargo test --locked --offline -p pdf-core` avec sorties synthétiques. Vitest `NativeOrganizeApp.test.tsx` et `adapter.test.tsx`. `node --test` sur QA et profil MuPDF | Core 31/31, Vitest 12/12, Node 2/2. QA pypdf strict, QPDF et Poppler sur les sorties, contrôle négatif FreeText. `.cache/pages-rework/qa-independent.md` |
| `d0eac90`, contrôles coordinateur | Build `VITE_NATIVE_MVP=1 VITE_LINUX_DESKTOP=1 npm run build -- --outDir build/native` et `npm test -- --run --maxWorkers=2` | Build FAIL pour `bold` requis dans le témoin TypeScript. Vitest FAIL 507/508 en 165,81 s, cas présentation à l’ouverture. Rejeu isolé PASS 3/3 en 6,67 s. `.cache/pages-rework/{web-build-final,vitest-full,presentation-isolated}.log` |
| `de4b202`, FIX et QA indépendante | Seule modification depuis `d0eac90` · `bold: false` dans le style Courier du test. `npm run lint` et Vitest adaptateur | QA FIX PASS, 9/9 en 4,02 s. Les preuves Core et PDF de QA restent rattachées à `d0eac90`. Aucun fichier Core, harnais ni code produit modifié dans le FIX. `.cache/pages-rework/qa-independent.md` |
| `de4b202`, contrôles coordinateur | Build natif web ci-dessus, `npm run typecheck:e2e`, `npm test -- --run --maxWorkers=2`, Core `cargo test --offline --locked -p pdf-core` et `node --test` sur QA et profil MuPDF | PASS. Build Vite 5,43 s, avertissement de taille préexistant. Vitest 508/508, 91 fichiers, 72,46 s. Core 31/31, Node 2/2. `.cache/pages-rework/{web-build-fix,web-e2e-typecheck,vitest-fix,core-fix,node-fix}.log` |
| Core `d0eac90`, contrôles coordinateur | `verify.py --negative`, `verify_compat.py` sur les sorties synthétiques, `verify_rework.py` sur les sorties QA | PASS. Respectivement 21 et 36 exports contrôlés pour les deux campagnes PAGES précédentes. Nouveau vérificateur · texte indépendant, note, cibles A1/A2, réouverture, quatre projections Poppler de 308 × 392 et boîtes d’encre identiques au témoin historique. Les deux cas négatifs attendus sont détectés. `.cache/pages-rework/{public-pages-retry,public-compat,oracle-replay}.log` |
| Core `d0eac90`, rejoué après FIX de type | Sonde Core et oracle privé locaux `.cache/pages-rework/{private_probe.rs,private_check.py}` | PASS 15/15 et trois refus de suppression totale, C01/C02/C03 montés en lecture seule. QPDF, pypdf strict, unicité des pages et annotations, boîtes et rotations, contenu et texte par page, pixels sur l’occurrence témoin de chaque export. Sources intactes. Comparaison visuelle échantillonnée et contrôle de cibles de liens directs, sans requalification exhaustive des signets/libellés privés. Journaux et exports ignorés. |
| `d0eac90`, lanceur graphique | `npm --prefix apps/desktop run native:smoke` | Prérequis affichage FAIL, build Tauri et vraie WebView **NOT_RUN**, WSLg et Windows non disponibles. Le test Playwright navigateur et le survol réel n’ont pas été exécutés. `.cache/pages-rework/smoke-final.log` |

Premier rejeu privé · 14/15. L’oracle comparait l’extraction Poppler d’un scan tourné à un scan non tourné. Sur C03, la rotation QPDF seule produit la même différence d’extraction sur la page tournée, les autres pages restant identiques. Le second oracle compare le résultat Core à cette référence QPDF à orientation égale, avec vérification indépendante des pixels à 72 DPI et du flux de contenu inchangé. Le premier résultat et le rejeu sont conservés dans `.cache/pages-rework/private-summary.log` et `private-replay-summary.log`. Aucun extrait, chemin d’origine ni empreinte du corpus n’est consigné dans Git.

### Portée par scénario

| Scénario | Preuve obtenue | Réserve |
|---|---|---|
| I01–I02 | R1 échec reproduit avant FIX, PASS test d’interface après. Marqueurs isolés vérifiés en IPC et dans les deux occurrences du PDF réouvert. | Parcours continu WebView puis export du geste réel NOT_RUN. |
| I03–I04 | Édition préexistante copiée avec deux ID, modifications isolées, Undo/Redo, état dirty et présence de l’occurrence tournée après déplacement. Source Core intacte. | Enchaînement UI complet avec réouverture et nouvelle édition à réaliser en USER. |
| I05–I06 | pypdf et Poppler extraient le texte de page, quatre placements préservés, aucune nouvelle FreeText et vrai commentaire conservé. | Survol en WebView à réaliser en USER. |
| I07 | Tests Core Popup et copies de liens, deux destinations contrôlées indépendamment sur le GREF combiné. | Vérifier les interactions de navigation sur les postes utilisateurs. |
| I08 | Refus légitimes et assertions de l’étape 9 recoupés par Core et test de harnais. | PASS graphique `step=15` NOT_RUN. La cause de l’assertion obsolète est démontrée. La sous-condition atteinte sur les deux postes reste inconnue. |
| I09 | Rejet du témoin historique FreeText et d’un marqueur parasite injecté dans l’oracle d’occurrences. Le test de harnais refuse des contrôles actifs ou manquants. | Aucun changement du produit ni du corpus pour injecter ces défauts. |
| I10 | Vitest vérifie deux onglets et la portée de l’export IPC simulé. | Cycle graphique complet avec export par onglet à rejouer. |

## 14. USER · recette à effectuer

Candidat `de4b202b5c0baa72281873ef3f12a2b3a52ced42`. QA indépendante PASS sur les contrôles exécutés du FIX, qualification globale PARTIAL. Rapport indépendant local `.cache/pages-rework/qa-independent.md`. La recette WSLg et Windows MSVC du §10 reste requise. Après export, rouvrir dans l’éditeur et ajouter d’abord un nouveau marqueur à la copie, puis contrôler l’original, la note et les liens. Conserver par plateforme le SHA, `PASS step=15` ou le premier diagnostic d’échec et le verdict manuel. Le mainteneur décide de l’acceptation et de l’intégration.

```yaml
base_sha: 49826fb91a2c8add548a20d9e42e7c1054e270b1
candidate_sha: de4b202b5c0baa72281873ef3f12a2b3a52ced42
qa_tested_sha: de4b202b5c0baa72281873ef3f12a2b3a52ced42
user_tested_sha: null
phase: USER_PENDING
dev: IMPLEMENTED
qa: PARTIAL
user: NOT_RUN
integration: PENDING
integrated_sha: null
```

## §15 Amendement · miniatures du mode Organiser

Le mainteneur rapporte 11/11 contrôles réussis sous WSL, dont `PASS step=15`, pour la livraison précédant ce correctif. Sous Windows, la compilation a réussi et le contrôle des archives est bloqué car `dumpbin` est absent du PATH. SHA réellement exécutés non fournis. Le retour ne change pas les verdicts historiques. Le nouvel essai graphique porte sur les miniatures périmées après édition et sur les miniatures blanches observées.

Mandat du 1er janvier 2027 · rétablir les miniatures par occurrence après édition, duplication, déplacement, rotation et Undo/Redo. Conserver un rendu asynchrone sûr et une invalidation locale, préserver les correctifs du Core, de l’édition et du texte de page. Les contrôles MuPDF restent obligatoires. Recette courte par plateforme, aucun push.

## §16 Correctif miniatures · diagnostic du 1er janvier 2027

Base centrale et de session `3d4b6eaae92640c9c057fbad552c318332bffbe5`, commit de réservation `ab8815574da3b22b3b15b662c2cc78c29f9c17e4`, branche `agent/20270101T213414221890Z`. Les commits de la livraison précédente ont été appliqués sous d’autres SHA sur cette branche. Le reçu de recette ne fournit pas le SHA effectivement exécuté. D0 par Codex, profil effectif non attesté.

| Symptôme | Cause reproduite | Frontière du correctif |
|---|---|---|
| Éditions absentes | `OrganizePages` donne à `OrganizePageThumbnail` le PDF source et la page du plan. Le composant rend le bitmap PDF.js de cette source. Les éditions locales et leurs identifiants sont déjà disponibles dans l’état utilisé par `PdfViewer`. Le test ajoute `COPY-7` à la copie, confirme l’original vierge d’édition en lecture puis échoue en Organiser, où la copie n’affiche pas le marqueur. | Passer l’état dérivé de l’occurrence au rendu passif. Réutiliser la géométrie des outils existants. Séparer l’image PDF source de la couche des modifications. Aucun besoin d’appeler le mécanisme IPC de préparation d’un export pour chaque vignette. |
| Miniature blanche | En rendu différé Linux, la sortie de la marge déclenche le nettoyage du canvas à 0 × 0 et laisse l’interface dans l’état `ready`. À la réentrée, un nouveau rendu repart. Le test pilote l’observateur après une peinture et obtient un canvas vide sans placeholder. Une autre fragilité est le rendu PDF.js directement dans le canvas visible, dont le redimensionnement efface l’image avant la fin d’une rotation ou d’un changement de DPR. Le chemin de rendu de la vue principale dispose déjà d’une zone de travail hors écran et ne présente la nouvelle image qu’une fois prête. La cause exacte des images blanches observées sur le poste reste à confirmer en WebView. | Rendre hors écran, publier seulement le dernier résultat valide et traiter visibilité, annulation et libération sans conserver `ready` pour un canvas vide. Réutiliser le bitmap source quand rotation, échelle et source concordent. Les éditions d’une occurrence ne doivent ni contaminer une autre occurrence ni invalider les bitmaps des autres pages. |

Reproduction sur `ab88155` avec les deux tests de diagnostic seuls. Linux x86-64, Node 22.22.0, `npm test -- --run --maxWorkers=1 src/NativeOrganizeApp.test.tsx src/components/OrganizePageThumbnail.test.tsx` depuis `apps/web`. Deux échecs métier sur quatre tests en 6,59 s. Trace locale `.cache/pages-thumbnails/base-vitest.log`. La reproduction contrôle l’état DOM et les interactions asynchrones simulées. La confirmation visuelle sur WSLg reste distincte.

### Remise DEV et cycle FIX–QA

`pages_thumbnail_dev` a livré `3fdc0b7681d449341e6acb0a487f069110a7e61a` le 1er janvier. Les éditions de la grille sont indexées une fois par ID d’occurrence native. La vignette assemble ce rendu passif avec le bitmap source. Le cache garde au plus 64 bitmaps ou 8 millions de pixels par document, selon la limite atteinte en premier. La clé associe le proxy PDF, la page source, la rotation effective, le DPR et le statut vierge. Un changement d’édition ou d’ordre ne relance pas le rendu PDF.js. La rotation recherche le bitmap correspondant. Une miniature différée hors de la marge libère le canvas visible et repasse en attente tout en conservant ses dimensions CSS. Les rendus travaillent sur un canvas séparé, puis le résultat est copié dans le canvas visible si la tâche est encore courante. Une tâche annulée ne publie ni image ni cache.

Le contrôle Chromium du travail DEV a relevé un décalage d’un texte tourné. L’origine de transformation a été alignée sur celle du lecteur avant `3fdc0b7`. La QA `pages_thumbnail_qa` a ensuite relevé que la couche de texte ajouté se trouvait hors de la séquence des objets superposés. Le FIX `01926b3c11a2a55cb0f8f997d92d01ecc37bfdf2` du 2 janvier l’inscrit dans la séquence de `PdfEditLayer`. Le témoin inverse l’ordre du texte et du rectangle et vérifie que le bitmap source n’est pas repeint. Les deux relais ont utilisé des contextes neufs avec le profil Terra Medium demandé au lanceur. Luna ne figurait pas parmi les profils exposés. Le modèle effectif n’a pas été attesté par une télémétrie indépendante.

La grille présente un aperçu simplifié des remplacements de texte et des valeurs de formulaire. Ceux-ci recouvrent la zone source par un fond blanc et les widgets cochés sont représentés par un signe. Un graphisme sous cette zone peut être masqué dans la miniature. La qualification de ces cas porte sur la présence et l’état des modifications. Les comparaisons de placement et de pixels en Chromium portent sur le texte ajouté et le bitmap source. Les entrées de la barre latérale servent à la navigation et partagent le rendu du bitmap source. La couche d’édition passive est appliquée dans la grille Organiser.

## §17 Qualification et recette USER des miniatures

Candidat `01926b3c11a2a55cb0f8f997d92d01ecc37bfdf2`, Debian 12 x86-64, Node 22.22.0, Playwright 1.62, Chromium Headless Shell 151.0.7922.34. Les preuves locales sont sous `.cache/pages-thumbnails/`. Les comparaisons Chromium utilisent PDF.js réel, la fixture synthétique GREF A et le transport d’ouverture Tauri simulé. Le conteneur ne dispose pas de session d’affichage WSLg ou de WebView Windows.

| SHA et essai | Résultat et preuve |
|---|---|
| `3d4b6ea` archivé · `source .cache/pages-thumbnails/browser-env.sh` puis `node .cache/pages-thumbnails/browser-with-server.mjs /workspace/.cache/pages-thumbnails/baseline/apps/web` | FAIL attendu. Le marqueur est visible dans le lecteur sur la copie et absent de sa miniature Organiser. La copie archivée conserve la révision source et utilise les dépendances verrouillées du checkout. `browser-baseline.log` |
| `3fdc0b7` · QA Vitest `NativeOrganizeApp.test.tsx`, `OrganizePageThumbnail.test.tsx` en série | PASS 7/7 en 7,98 s. Chromium PASS sur les principaux comportements. Lecture QA du code · ordre relatif texte/forme à corriger. `qa-independent.md`, `browser-candidate.log` |
| `3fdc0b7` · Vitest `App.test.tsx`, `native/adapter.test.tsx`, `editing/state.test.ts` en série | FAIL 64/65 en 26,29 s. Un test de zoom attendait 110 %. Rejeux isolés PASS sur `3fdc0b7` et sur `3d4b6ea` (1/1 chacun). Cause exacte non établie, aucun changement de l’oracle. `regression-vitest.log`, `zoom-candidate.log`, `zoom-baseline.log` |
| `01926b3` · QA Vitest `--run --maxWorkers=1 src/NativeOrganizeApp.test.tsx src/components/OrganizePageThumbnail.test.tsx` | PASS indépendant 8/8 en 8,35 s. Isolation de l’occurrence, rappel des pixels après sortie de marge, cache par source et rotation, résolution tardive, page volontairement vierge, cases/radios et empilement. DOM/canvas simulés. `qa-independent.md` |
| `01926b3` · Vitest `--run --maxWorkers=1 src/App.test.tsx src/native/adapter.test.tsx src/editing/state.test.ts` | PASS 65/65 en 18,16 s. `regression-fix1.log` |
| `01926b3` · `node .cache/pages-thumbnails/browser-with-server.mjs /workspace/apps/web` avec l’environnement ci-dessus | PASS. Pixels PDF.js présents et marqueur limité à la copie. Déplacement sans nouvelle copie de bitmap sur les deux tuiles, rotation et alignement de la couche, aucune nouvelle copie de bitmap sur la tuile voisine, Undo/Redo, héritage à la duplication. Défilement sur 16 tuiles, libération hors de la marge, reprise de la miniature peinte et de son édition au retour. `browser-fix1.log`, `browser-thumbnails.png` |
| `01926b3` · `npm run typecheck:e2e`, `VITE_NATIVE_MVP=1 VITE_LINUX_DESKTOP=1 npm run build -- --outDir build/native` | PASS typecheck et build du frontend. `typecheck-e2e-fix1.log`, `build-native-fix1.log` |
| `01926b3` · `node --test apps/desktop/mupdf-profile.test.mjs apps/desktop/src-tauri/src/native/qa.test.mjs`, diff de `apps/desktop` et `services/pdf-engine` depuis `3d4b6ea` | PASS 2/2, aucune différence sur ces chemins. Contrôle du verrou et témoin d’échec du smoke conservés. Les tests Core de la livraison précédente gardent leurs propres SHA. `mupdf-lock-fix1.log` |
| `3fdc0b7` · `npm --prefix apps/desktop run native:smoke` | Prérequis d’affichage absent. Build Tauri, archives de la reprise et vrai parcours graphique NOT_RUN dans ce conteneur. `local-smoke.log` |

**Recette mainteneur · environ 5 minutes hors build.** Utiliser le candidat ci-dessus et consigner le SHA de la session sur chaque poste.

- Sous WSLg, lancer `npm --prefix apps/desktop run native:smoke` depuis une session graphique, relever la sortie `PASS step=15` ou le premier diagnostic, puis lancer `npm --prefix apps/desktop run native:start`.
- Sous Windows MSVC, ouvrir Developer PowerShell x64, vérifier `Get-Command dumpbin -ErrorAction Stop`, puis utiliser `npm.cmd --prefix apps/desktop run native:smoke` et `npm.cmd --prefix apps/desktop run native:start`. Le retour Windows précédent reste bloqué au contrôle des archives tant que `dumpbin` est indisponible.
- Dans un PDF de plusieurs pages, dupliquer A et ajouter `B-1` à la copie B. Dans la grille Organiser, vérifier que seule B montre `B-1`. Dupliquer B à son tour, déplacer et tourner une des copies, puis annuler et rétablir. Vérifier le texte, l’ordre, la rotation et une tuile voisine. Faire défiler hors de la zone puis revenir. Insérer une vraie page vierge pour distinguer ce cas d’une vignette manquante.
- Exporter une copie de contrôle, rouvrir dans l’éditeur et vérifier l’indépendance des pages et la présence du texte. Reporter le verdict graphique séparément du smoke et du contrôle des archives.

QA indépendante PASS sur les contrôles exécutés, qualification globale PARTIAL. USER du candidat miniatures NOT_RUN. Intégration PENDING. Le retour WSL 11/11 concerne la livraison précédente.
