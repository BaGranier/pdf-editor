# WORKFLOW-001 — Structuration documentaire, orchestration multi-agent et politique de conservation des artefacts

**Projet :** PDF Studio Local / pdf-editor  
**Type :** organisation documentaire et gouvernance technique  
**Priorité :** P0  
**Statut initial :** à réserver  
**Modèle d'exécution demandé :** Sol Medium  
**Qualification indépendante :** Luna, si le lanceur autorise effectivement ce modèle pour un sous-agent  
**Recette finale :** mainteneur

> Le présent document est un mandat de travail. Ne pas confondre sa rédaction, sa réalisation, sa qualification et son intégration. Le dépôt et ses instructions applicables restent la source de vérité.

## 1. Contexte et objectif

La migration native est engagée mais non terminée. Les missions transversales MIG-MVP ont permis de mettre en place et d'éprouver le socle Rust/MuPDF/Tauri ; les fonctionnalités avancées et la compatibilité des PDF complexes restent partielles. Les futures évolutions doivent être conduites par fonctionnalité, avec des critères d'acceptation vérifiables et des recettes humaines courtes.

Architecture à préserver :

- React / TypeScript et PDF.js pour l'interface et le rendu actuel ;
- Tauri v2, IPC natif, PDF Core Rust et MuPDF-rs/MuPDF C pour le profil natif ;
- voie FastAPI/Python historique encore présente, sans réintroduire Python comme dépendance du runtime natif ;
- outils Python autorisés pour la QA et les oracles.

Le dernier audit documentaire (28 décembre 2026) a été réalisé sur le commit `da832a04e5799ae1d00db2ee33d1842e2833a22c`. Ce SHA est une référence d'audit, **pas** une obligation de revenir à cette version. Identifier le HEAD actuel.

Le dépôt dispose déjà d'un coordinateur, d'un registre de tickets, d'une réservation unique, d'une revue distincte et d'un protocole d'intégration. WORKFLOW-001 doit prolonger et simplifier ces mécanismes, sans créer de gouvernance concurrente.

Objectifs :

1. Organiser les nouveaux mandats par fonctionnalités.
2. Formaliser les rôles ORCHESTRATEUR, DEV, QA, FIX et USER.
3. Permettre l'exécution séquentielle des agents dans un même workspace Podman, sans recréation de conteneur entre les étapes.
4. Mettre à jour le modèle de ticket, le registre et les règles de qualification.
5. Établir une politique explicite de conservation, d'archivage et de nettoyage des fichiers générés.
6. Préparer les prochains tickets sans encore les implémenter.

## 2. Inspection préalable et sécurité Git

Lire les instructions applicables avant modification. Depuis la racine :

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -5 --oneline
```

Localiser et inspecter, selon leur existence :

- `AGENTS.md`, `docs/migration-native/AGENTS.md`, `CONTINUITE_GIT.md` ;
- `docs/migration-native/TICKET_TEMPLATE.md`, `TICKET_REGISTRY.md`, `FEATURE_PARITY.md`, `TEST_STRATEGY.md` ;
- `docs/README.md`, `docs/documentation-map.md`, `docs/features/`, `docs/product/MVP_STATUS.md` ;
- `docs/agent.md`, `docs/agent-security.md`, `docs/podman.md`, `docs/agents/AGENTS.template.md`, `CLAUDE.md` ;
- `scripts/agent.py`, `.template/make/agent.mk`, fichiers d'ignore et configuration des archives ;
- conventions et interfaces de sous-agents réellement disponibles.

Utiliser les index et synthèses pour cibler les lectures. Ne pas relire tous les tickets historiques.

Rester sur la branche de session. Ne pas changer de branche, créer de worktree, réinitialiser, nettoyer destructivement, amender un commit antérieur ou pousser. Préserver toute modification non liée. En cas de conflit, de réservation active incompatible ou d'ambiguïté sur l'autorité d'un document, arrêter la partie concernée et documenter le blocage.

Identifier le registre compétent et réserver WORKFLOW-001 conformément aux conventions existantes ; conserver son ID stable. Si la nomenclature impose un préfixe différent, établir une correspondance explicite sans renommer silencieusement le mandat.

## 3. Périmètre et livrables

### A. Organisation documentaire par fonctionnalité

S'appuyer sur `docs/features/` plutôt que créer une racine documentaire parallèle.

- Définir les familles de fonctionnalités : pages, viewer, texte, OCR, biffage, annotations, formulaires, export/conversions, desktop et robustesse.
- Pour chaque famille, prévoir un point d'entrée qui relie le contrat fonctionnel courant, le statut de la parité, les tickets et la dernière preuve datée.
- Définir la convention de nommage des nouveaux tickets et leur emplacement canonique.
- Conserver les ID, liens, dépendances, amendements, rapports, SHA et preuves des tickets MIG-NNN et MIG-MVP existants.
- Indexer les nouveaux tickets et établir une correspondance vers la matrice de parité et les chantiers historiques concernés ; ne pas recopier tous les anciens tickets.
- Définir clairement l'autorité des documents : registre pour le cycle de vie, matrice pour la couverture fonctionnelle, contrats pour le comportement, rapports pour les preuves, mainteneur pour le visa.
- Actualiser les index nécessaires. Ne pas créer de dossiers vides, ni déclarer des fonctionnalités implémentées sur la seule base de ce ticket.

La nomenclature indicative est WORKFLOW-001, QA-CORPUS-001, PAGES-001, PAGES-002, TEXT-001, OCR-001, REDACT-001 et INFRA-001. Adapter de façon minimale aux conventions déjà autorisées.

### B. Instructions permanentes multi-agents

Documenter le workflow suivant :

```text
Réservation sur SHA et périmètre explicites
                |
         ORCHESTRATEUR
                |
               DEV
                |
         QA indépendante
          /           \
      FAIL            PASS admissible
       |                  |
      FIX                USER
       |                  |
      QA             Visa mainteneur
                          |
                  Intégration autorisée
```

Les agents partagent le même checkout, les dépendances, les caches et les rapports. La session Codex principale peut lancer des sous-agents séquentiels, sous réserve des capacités effectivement disponibles. La sandbox peut être arrêtée et reprise ultérieurement. Aucun `make agent-stop` ou `make agent-apply` n'est requis entre DEV, QA et FIX ; ces commandes relèvent du cycle de la sandbox et de la reprise des commits par le mainteneur.

| Rôle | Mission | Droits d'écriture |
|---|---|---|
| ORCHESTRATEUR | Réserver, transmettre les missions, vérifier les SHA, agréger les preuves, appliquer les portes d'arrêt | État, rapports et documentation de coordination ; pas de correctif produit hors mission |
| DEV | Implémenter le périmètre et ses tests unitaires, effectuer les contrôles rapides pertinents | Code, tests associés et rapport DEV |
| QA | Rejouer les critères et les oracles indépendants ; produire un verdict reproductible | Tests de qualification additionnels et rapport QA ; pas de modification du code produit ni d'affaiblissement des assertions |
| FIX | Corriger les anomalies confirmées dans le périmètre | Code et tests de régression nécessaires ; rapport FIX |
| USER | Réaliser les tests indépendants sur les postes et fichiers réels et décider de l'acceptation | Visa humain ; jamais simulé ou rempli par un agent |

Règles :

- Un seul agent modifiant le code de production à la fois. Attendre la fin de chaque phase.
- DEV et QA doivent être des exécutants distincts ; de préférence QA reçoit un contexte neuf, le ticket immuable, le SHA à vérifier et les critères, sans recevoir d'abord le verdict de DEV.
- L'agent QA peut ajouter des tests d'oracle indépendants ; ne jamais supprimer ou rendre moins exigeants les tests pour faire passer une implémentation.
- Toute correction du code après qualification invalide le verdict précédent pour le nouveau SHA. Rejouer les contrôles affectés et les non-régressions.
- Consigner les anomalies, changements de périmètre et impossibilités d'environnement ; ne jamais réécrire les exigences a posteriori.
- Conserver un état de reprise sur disque, avec le dernier SHA candidat, la phase en cours, les chemins des rapports et la prochaine action.
- Ne pas effectuer de push ni d'intégration définitive sans autorisation du mainteneur.

#### Modèles et limitation de la consommation

| Phase | Préférence |
|---|---|
| Orchestration | Terra ou Sol Medium |
| Implémentation courante | Terra ou Sol Medium/High selon difficulté |
| QA d'exécution | Luna, ou scripts déterministes pour les contrôles mécaniques |
| Correctif | Terra ou Sol, selon l'anomalie |
| Escalade | Astra ponctuellement pour architecture ou blocage complexe justifié |

WORKFLOW-001 lui-même est à réaliser avec Sol Medium. Vérifier depuis le lanceur actuel la possibilité de sélectionner modèle et effort de raisonnement par agent et la manière de transmettre un contexte ciblé. Ne pas inventer d'identifiants de modèles, de syntaxe de configuration, de capacités ou de résultats d'essai.

Si la configuration supporte des profils versionnés, documenter comment les utiliser ; ne créer que des profils dont le format est effectivement vérifié et sans importer de configuration personnelle. Sinon fournir des mandats réutilisables et une reprise manuelle séquentielle, en indiquant que la sélection automatique reste à qualifier. Préserver les règles de sécurité du bac à sable. Aucun accès aux secrets ni modification globale de Codex.

Par défaut :

- donner à chaque agent uniquement le mandat, les chemins et les preuves nécessaires ;
- exécuter des tests ciblés pendant DEV ; utiliser les campagnes appropriées au risque pendant QA ;
- limiter à deux cycles FIX → QA avant arrêt, rapport et décision du mainteneur ;
- ne pas escalader automatiquement vers Astra sans diagnostic et justification ; demander accord si l'escalade change significativement le coût ou le périmètre ;
- relever le modèle/effort effectivement utilisés et, seulement si le lanceur les expose, la consommation de tokens par rôle. Ne pas estimer une consommation non mesurée ;
- utiliser les caches de compilation actifs et conserver les logs sur disque plutôt que de les recopier intégralement dans les conversations.

### C. Nouveau template et statut de ticket

Adapter le modèle de ticket existant, ou introduire une variante clairement indexée si le modèle historique doit rester stable. Éviter les centaines de lignes de consignes répétées ; les obligations permanentes sont référencées dans les instructions.

Chaque nouveau ticket doit contenir au minimum :

1. ID, famille, objectif et source du problème.
2. Dépendances, profil concerné, périmètre et hors périmètre.
3. SHA de départ, branche, références et mandat immuable.
4. Critères d'acceptation mesurables : cas positif, cas négatif, invariants et attendus de non-régression.
5. Mission DEV, points d'inspection, livrables et contrôle rapide.
6. Protocole QA indépendant : témoin, commande, résultat attendu, oracle et environnement.
7. Règles FIX et preuve de nouveau contrôle.
8. Recette USER courte (cible 5–15 minutes hors build, à adapter) et commandes réellement existantes.
9. Résumé des preuves à conserver, exclusions éventuelles, Git et rapport final.

Conserver le cycle de vie existant du registre lorsqu'il est compatible. Introduire des champs distincts pour le résultat DEV, le verdict QA, la recette USER et l'intégration. Exemple indicatif :

```text
base_sha:
candidate_sha:
qa_tested_sha:
dev: PENDING | IMPLEMENTED | PARTIAL | BLOCKED
qa: NOT_RUN | PASS | FAIL | PARTIAL | BLOCKED
user: NOT_RUN | ACCEPTED | REJECTED | PARTIAL
integration: PENDING | AUTHORIZED | INTEGRATED
integrated_sha:
next_action:
```

Documenter la correspondance avec les états historiques. Un DEV IMPLEMENTED n'est pas un QA PASS ; un QA PASS n'est pas un visa USER. NOT_RUN est obligatoire pour une vérification non exécutée. Les statuts ne doivent pas contredire le verdict global. Pour une exception explicitement accordée par le mainteneur, conserver le motif et les critères restant ouverts. Ne jamais fermer un ancien ticket du seul fait de cette réorganisation.

Le support exact des rapports (un fichier avec sections ou fichiers séparés) doit s'aligner sur l'existant. Pour les deux options, les résultats de tentative doivent rester datés, indépendants, liés à un SHA et non écrasés par une correction ultérieure.

### D. Qualification et corpus

Adapter la stratégie existante, sans réécrire les contrats techniques.

- Définir la distinction entre tests unitaires, IPC simulée, vraie WebView Tauri, dialogues réels, paquet installé et recette matérielle.
- Pour une mutation PDF, prévoir une vérification de réouverture et des oracles externes proportionnés (QPDF, pypdf, Poppler, autre lecteur indépendant pertinent).
- Exiger les SHA des sources pertinentes et vérifier qu'elles ne sont pas modifiées.
- Couvrir les cas de refus légitimes et les invariants de préservation des contenus non ciblés.
- Ne pas transformer les refus systématiques sur des cas ordinaires en succès de compatibilité.
- Rappeler qu'un masque visuel n'est pas un biffage sécurisé et que l'OCR de QA hors produit ne valide pas l'OCR natif.
- Conserver les fixtures existantes et leurs manifestes. Prévoir le mandat QA-CORPUS-001 pour trois profils réels et leurs reproductions synthétiques : C01 structure/navigation, C02 complexité graphique et anomalies tolérables, C03 scan avec couche textuelle invisible et modification vectorielle.
- Les PDF originaux de recette restent privés ; aucune copie de documents utilisateur dans Git, les archives partagées ou fixtures publiables sans autorisation et provenance vérifiée.
- La génération effective du corpus et des oracles généraux est hors périmètre de WORKFLOW-001.

### E. Politique de nettoyage et d'archivage

Rédiger une règle permanente dans le document de développement/agents approprié et la référencer depuis le template. La politique doit couvrir le checkout de travail, la sandbox Podman, les caches, les archives d'expérimentation et les releases.

| Catégorie | Sandbox active | Archive de session ou expérimentation |
|---|---|---|
| Sources, lockfiles, scripts, configurations de build et recettes | Conserver | Conserver ou référencer par SHA accessible et précis ; conserver toute source non récupérable autorisée |
| Rapports DEV/QA/FIX/USER, logs significatifs et manifestes | Conserver | Conserver de façon sélective et vérifiable |
| Fixtures synthétiques autorisées et attentes/oracles | Conserver | Conserver ou référencer de manière reproductible |
| PDF réels privés, secrets, identifiants, configuration personnelle | Protéger localement | Exclure par défaut ; jamais publier |
| `apps/desktop/src-tauri/target/` et cible Cargo effectivement configurée | Conserver pour accélérer DEV/QA | Exclure par défaut, y compris debug/deps, debug/build, debug/incremental et debug/.fingerprint |
| `node_modules/`, `.venv/`, caches npm/uv/Python, builds intermédiaires | Conserver selon besoins | Exclure par défaut |
| `.cache/`, `data/output/`, captures et temporaires | Conserver selon besoins | Trier : promouvoir les preuves requises, exclure le reste |
| Exécutables de debug et symboles | Facultatif | Exception motivée : reproduction d'un crash, diagnostic indispensable |
| Installateurs et binaires de release | Selon besoin | Conservation sélective dans l'espace de release, avec version, SHA et provenance |

Principes impératifs :

1. Une recette décrit comment rejouer un test ; une preuve établit ce qui a réellement été exécuté. Conserver les deux pour les critères importants. Un rapport seul n'établit pas à lui seul l'intégrité de tous les exports.
2. Figer les références de reproductibilité : commit testé, versions des outils et dépendances, configuration/feature Cargo, plateforme, commandes, conditions, résultats et, si pertinent, empreintes des fichiers. Les builds reconstruits ne sont pas nécessairement identiques octet pour octet.
3. Identifier les fichiers significatifs encore sous `.cache/` ou `data/output/` avant nettoyage. Promouvoir les preuves nécessaires dans un emplacement de rapport approuvé, ou garder une référence récupérable. Ne pas exclure indistinctement un dossier susceptible de contenir l'unique preuve d'une campagne.
4. Distinguer ignore Git et exclusion d'archive : un fichier ignoré peut tout de même être copié par un mécanisme d'archivage du workspace. Inspecter et documenter le fonctionnement réel des scripts d'archive et les exclusions nécessaires. Ne pas présumer du format des archives.
5. Avant toute future suppression : vérifier la racine et les chemins exacts, la cible Cargo effective, l'état Git et les fichiers suivis, les montages/liaisons symboliques ou répertoires partagés, les processus utilisant les artefacts, les tailles et les preuves à préserver. Prévoir un inventaire/dry-run et la comparaison avant/après de la composition de l'archive.
6. Ne pas nettoyer les caches pendant une mission DEV/QA/FIX en cours par défaut. Ne pas supprimer un cache global ou partagé, ni employer `git clean -fdx`, un reset destructif ou une suppression récursive non bornée.
7. Si la commande `cargo clean` est proposée, expliquer qu'elle supprime les artefacts du répertoire cible Cargo configuré, pas seulement le profil Debug. Le lancement `native:start` peut nécessiter un nouveau build après nettoyage.
8. Tout nettoyage d'archives existantes ou suppression d'artefacts réels doit être explicitement autorisé et contrôlé. La taille récupérable est à mesurer, pas à inventer.
9. Pour un futur outil d'archivage, demander un test sur un workspace factice qui confirme les inclusions/exclusions, l'absence de fuite de données privées et la présence des preuves, avant application à des sessions réelles.

Exemples de contrôles non destructifs, à adapter au chemin réellement constaté :

```bash
du -h --max-depth=2 apps/desktop/src-tauri/target | sort -hr | head -30
git ls-files -- apps/desktop/src-tauri/target/
git check-ignore -v apps/desktop/src-tauri/target/
```

Il ne faut pas employer ces exemples comme preuve que les chemins existent ou que tous les profils Cargo utilisent ce répertoire.

**Limite de WORKFLOW-001 :** établir et documenter la politique, inspecter les scripts existants et lister précisément les écarts. Ne pas modifier le mécanisme d'archivage, lancer de nettoyage, modifier un ignore existant de manière non documentaire ni supprimer d'archive. La mise en œuvre et les tests de l'automatisation seront réservés à INFRA-001, sauf nouveau mandat explicite.

## 4. Hors périmètre

- Modification fonctionnelle du frontend, du PDF Core ou de l'IPC.
- Restauration de l'OCR, du biffage, de l'organisation des pages ou de la compatibilité de nouveaux PDF.
- Changement d'architecture, de dépendance majeure, de profil de build ou de moteur de rendu.
- Renumérotation ou déplacement massif des tickets historiques.
- Révision du statut de MIG-001, des ADR ou du gate de distribution. Les limitations et les statuts historiques sont conservés.
- Création d'un orchestrateur externe, installation de modèles, changement du harnais Podman ou modification des configurations personnelles.
- Génération effective du corpus PDF et des oracles généraux.
- Exécution du nettoyage ou modification des scripts d'archivage.

## 5. Ordre de réalisation

1. Inspecter et réserver le ticket, confirmer l'autorité des documents.
2. Proposer une structure minimale cohérente et consigner les décisions.
3. Mettre à jour les instructions permanentes, le protocole et le template.
4. Relier les familles fonctionnelles, le registre et la parité.
5. Formaliser les règles de conservation et relever les écarts d'archivage.
6. Effectuer les contrôles documentaires, analyser les éventuels échecs.
7. Demander une revue indépendante ciblée si le lanceur le permet, idéalement avec Luna ; transmettre uniquement le mandat et le SHA candidat. Sinon consigner NOT_RUN et la procédure de revue manuelle. Ne pas faire passer une autorevue pour une revue indépendante.
8. Produire le rapport de réalisation, les références aux preuves et la recette mainteneur. Attendre son visa.

## 6. Contrôles et critères d'acceptation

Exécuter les contrôles de documentation réellement disponibles et pertinents, notamment après confirmation de leurs chemins :

```bash
git diff --check
python scripts/check-doc-links.py
python docs/migration-native/check.py
```

Si le dépôt exige d'autres vérifications de registre, les exécuter. Ne pas lancer tous les tests Rust, Vitest, Playwright ou les builds Tauri pour un ticket exclusivement documentaire ; indiquer qu'ils sont hors périmètre et NOT_RUN.

Critères :

- [ ] Les documents d'autorité restent clairement identifiés et les anciennes références restent valides.
- [ ] Les nouvelles familles de tickets et leur articulation avec le programme de migration sont documentées.
- [ ] Une seule réservation de réalisation est active, sans conflit avec le registre existant.
- [ ] Chaque rôle a un mandat, des droits d'écriture, des critères d'arrêt et un protocole de relais explicites.
- [ ] Le workflow est séquentiel sur le même checkout et indépendant du redémarrage de la sandbox.
- [ ] Le choix de modèles est documenté sur la base de capacités constatées ; les limites et vérifications restantes sont nommées.
- [ ] Le template permet de rédiger un prochain ticket PAGES-001 sans recopier les instructions permanentes.
- [ ] Les états DEV, QA, USER et intégration sont distincts et les preuves sont rattachées au SHA correct.
- [ ] Une QA simulée/indisponible ne peut être présentée comme une validation effective ni comme un visa humain.
- [ ] Les politiques de nettoyage et de conservation distinguent cache actif, archive et release, protègent les preuves et les secrets, et prévoient explicitement l'exclusion des builds générés.
- [ ] Les lacunes réelles des scripts d'archivage sont recensées pour INFRA-001.
- [ ] Aucun artefact réel n'a été nettoyé, aucun fichier privé diffusé, aucun code produit modifié.
- [ ] Les vérifications documentaires exécutées et leurs résultats sont consignés.
- [ ] Les statuts et limitations préexistants, notamment MIG-001 BLOCKED et MIG-MVP PARTIAL, ne sont pas artificiellement changés.
- [ ] Les changements sont isolés dans des commits locaux cohérents, sans push.

### Recette mainteneur (5–10 minutes, sans compilation)

- Vérifier le point d'entrée documentaire et les chemins effectivement retenus.
- Lire les règles de relais des agents et vérifier qu'elles correspondent au fonctionnement dans une même session/sandbox.
- Parcourir le nouveau template avec un exemple conceptuel PAGES-001, sans réserver ce ticket.
- Vérifier qu'un verdict QA est distinct d'une acceptation personnelle et que le ticket reste ouvert en cas de test bloquant.
- Vérifier la politique d'archives : une session active conserve ses caches, une archive conserve sources/références, recette et preuves, mais pas les builds intermédiaires.
- Confirmer ou signaler les corrections à faire. Le mainteneur seul renseigne son verdict.

## 7. Rapport et Git

Inscrire le rapport au bon emplacement selon le registre existant, sans modifier rétroactivement le mandat.

Rapport attendu, concis :

- SHA de départ, branche, SHA candidat et commits locaux.
- Fichiers créés/modifiés et leur rôle dans l'organisation documentaire.
- Correspondance des anciens et nouveaux statuts / chemins.
- Capacités de délégation observées, modèle/effort réellement utilisés et limites.
- Exemple de passation et de ticket ciblé.
- Écarts d'archivage constatés : chemins, scripts, risques, preuves à protéger, améliorations pour INFRA-001 ; aucune estimation non mesurée.
- Commandes exécutées, résultats, contrôles non exécutés et raisons.
- Qualification indépendante : exécutant, SHA testé, verdict, anomalies et éventuelle requalification.
- État DEV / QA / USER / intégration, limitations et prochaine action.

Créer un ou plusieurs commits locaux cohérents, par exemple `docs(workflow): formalize feature-based multi-agent development` et, si utile, `docs(qa): define artifact retention and archive policy`. Ne pas imposer ces messages si la convention du dépôt diffère.

Avant la remise :

```bash
git diff --check
git status --short
git show --stat --oneline HEAD
```

Ne pas pousser, ne pas intégrer sur la branche de référence et ne pas inscrire un visa humain fictif. La clôture est subordonnée à l'approbation du mainteneur.

## Exécution du 28 décembre 2026

### Réservation et réalisation

Branche de session `agent/20261228T092307159530Z`, checkout unique `/workspace`
sous Linux x86_64. Le mainteneur a mandaté cette intervention documentaire.
La base centrale locale et le HEAD avant réservation étaient
`ff7880d9f47d2d73a89c6a4c62dce3eaadda160b`. La réservation unique est enregistrée
dans le [registre](../TICKET_REGISTRY.md) par `bf3e0912a1721ba4a48df775a3d214f53ede6b1e`.
La comparaison avec `main` est indisponible dans ce clone. La branche centrale est
restée sur la base de départ.

| Phase | Référence et résultat |
|---|---|
| DEV | `08e4aac3330b1e442b5254c6a6e08dab1644f1d9` · index des dix familles et sept briefs à instruire, relais séquentiels, modèle ciblé, niveaux de QA et politique de conservation. |
| QA initiale | `08e4aac3330b1e442b5254c6a6e08dab1644f1d9` · FAIL sur les deux contrôles documentaires obligatoires détaillés ci-dessous. |
| FIX | `64d00f1ced989bd33842ed9f000016922fe98362` · protocole Git des mandats directs et limites d’écriture de QA rendus explicites. |
| Nouvelle QA | `64d00f1ced989bd33842ed9f000016922fe98362` · clarifications vérifiées. FAIL réitéré sur les deux contrôles obligatoires. |

Codex a coordonné la réservation et les commits. DEV et FIX ont été confiés à
`workflow_dev` avec la sélection `gpt-6.2-sol` et l’effort `medium` acceptés
par le lanceur. La QA a été confiée à `workflow_qa`, exécutant distinct en
lecture seule avec un contexte neuf, le mandat et le SHA. Luna était absent du
catalogue. Le relecteur a utilisé les réglages par défaut du lanceur, dont la
variante et l’effort exacts restent indisponibles. L’effort exact de la session
de coordination et la consommation de tokens par rôle n’étaient pas exposés.
Les profils persistants du harnais Podman restent à qualifier.

- Les deux AGENTS.md et le [protocole de relais](../../agent-workflow.md)
  couvrent les rôles, la reprise et le passage des résultats au registre. Le
  guide contient une [passation PAGES-001](../../agent-workflow.md#exemple-pédagogique-pages-001).
- L’[index des familles](../../features/README.md), les index documentaire et
  migration et la [parité](../FEATURE_PARITY.md) relient les contrats aux preuves
  et chantiers historiques. Le [modèle par fonctionnalité](../FEATURE_TICKET_TEMPLATE.md)
  complète le modèle MIG. La [stratégie QA](../TEST_STRATEGY.md) garde les profils
  existants et précise la preuve attendue selon la couche et le plan de corpus.
- La [politique de conservation](../../artifact-retention.md) est référencée
  depuis les guides agents et développement. `retire_session()` déplace
  intégralement le clone et son état sous `.agent/archive/`, fichiers ignorés
  compris, tandis que les volumes dédiés restent à part. Il manque un inventaire
  et un export sélectif avec exclusions effectives. Les preuves uniquement
  présentes dans les sorties ignorées ou les temporaires doivent être promues.
  INFRA-001 devra démontrer ces propriétés sur un workspace factice. La
  taille récupérable reste à mesurer.

### Contrôles DOC et revue indépendante

| Contrôle | Résultat et portée |
|---|---|
| `git diff --check`, `git diff --cached --check` et contrôle des deltas depuis la base et entre candidats | Code 0. Périmètre Markdown vérifié. |
| `sha256sum --quiet -c docs/migration-native/fixtures.sha256` | Code 0. Empreintes des fixtures de référence. |
| `python -B scripts/check-doc-links.py` | Code 1 sur la base et les deux candidats. De 5 à 1 lien cassé et 4 liens de preuves locales exemptés. Les candidats contrôlent 1 533 liens. Quatre liens historiques ont retrouvé leur ancre dans DEVELOPMENT.md. Le lien du README MuPDF vers `./examples/shape_demo.rs` demeure cassé dans le vendor. |
| `python -B docs/migration-native/check.py` | Code 1, `Missing or unregistered tickets`, reproduit sur la base `ff7880d` et les deux candidats. Le contrôleur ignore les mandats directs dans le comptage automatique des réservations et son inventaire fermé rejette WORKFLOW-001 depuis l’ajout de la fiche. Une seule réservation active a été vérifiée par lecture du registre. Le profil `--session` de la première vague cible les IDs MIG-NNN et ne qualifie pas ce mandat direct. |

La revue indépendante a vérifié les deux SHA, la comparaison Git, le registre,
les portes, le template, le protocole de QA et les scripts d’archivage en lecture
seule. Ses deux verdicts sont **FAIL**. La nouvelle QA confirme l’absence
d’anomalie introduite par le FIX sur les deux documents revus. Les échecs
hérités restent bloquants pour le gate DOC. Aucune exception du mainteneur
n’a été enregistrée. Builds, compilation, tests produit, essais Podman,
génération de corpus, nettoyage et archivage effectif sont `NOT_RUN`.

### État de reprise

```yaml
base_sha: bf3e0912a1721ba4a48df775a3d214f53ede6b1e
candidate_sha: 64d00f1ced989bd33842ed9f000016922fe98362
qa_tested_sha: 64d00f1ced989bd33842ed9f000016922fe98362
user_tested_sha: null
dev: IMPLEMENTED
qa: FAIL
user: NOT_RUN
integration: PENDING
integrated_sha: null
next_action: Arbitrage mainteneur sur les deux échecs DOC avant reprise de la qualification.
```

Le registre porte `BLOCKED`. Pour rouvrir la qualification, autoriser la prise
en charge des mandats directs dans le contrôleur du registre et la résolution du
lien du vendor dans un périmètre approprié, ou consigner une décision explicite
et bornée selon [le protocole](../AGENTS.md). Les briefs restent à instruire.
MIG-001 reste `BLOCKED`, les missions MIG-MVP `PARTIAL` et les ADR `PROPOSED`.

### Recette mainteneur préparée (5 à 10 minutes)

Le mainteneur peut parcourir le dossier dès maintenant. Reporter le visa formel
jusqu’à une QA admissible sur un SHA explicite.

1. Depuis [l’index documentaire](../../README.md), retrouver les familles,
   les contrats et la fiche de parité. Vérifier que les tickets historiques
   restent accessibles aux chemins d’origine.
2. Lire le [relais PAGES-001](../../agent-workflow.md#exemple-pédagogique-pages-001)
   avec le [modèle](../FEATURE_TICKET_TEMPLATE.md). Suivre base, candidat, QA,
   FIX, requalification et visa dans un seul checkout. Le brief reste sans réservation.
3. Vérifier le [registre](../TICKET_REGISTRY.md) et les deux échecs DOC ci-dessus.
   Une QA bloquante laisse le ticket ouvert et le visa humain en attente.
4. Examiner un cas fictif dans la [politique de conservation](../../artifact-retention.md).
   Une session active garde sa cible Cargo. L’archive sélective garde une
   recette et les preuves récupérables, avec exclusion des builds, caches et
   fichiers privés. L’archive locale de reprise conserve le clone entier.
5. Après levée du blocage et nouvelle qualification, inscrire le SHA de recette,
   le résultat, les réserves éventuelles et la décision d’intégration.

## §15 Amendement approuvé le 28 décembre 2026

Le mainteneur autorise, dans son message « WORKFLOW-001 — Arbitrage mainteneur
et levée des blocages », l’adaptation du contrôleur du registre, ses tests
ciblés et une exception traçable pour le seul exemple MuPDF absent du vendor.
La qualification indépendante, le rapport et la recette sont à rejouer sur
le nouveau candidat. Les verdicts précédents et les réserves de MIG-001 sont
conservés. Le vendor, le produit et les archives restent hors périmètre.

Le maintien sur la branche fournie
`agent/20261228T095356153328Z` a été vérifié avec un worktree unique, propre,
sans autre réservation active. HEAD et la référence centrale locale
concordaient à `f2d261837d61b06ef4e383525a19335d3306a4d7` avant réservation.
Le clone courant présente les précédents commits de remise sous de nouveaux
identifiants. Les anciens SHA cités plus haut restent les références des
verdicts historiques et ne sont pas utilisés pour qualifier cet amendement.

## §16 Reprise et contrôles après arbitrage

La réservation `c7d4b1c592d171a82dc707daed710abec6d4539a` fixe le périmètre et
la base de reprise. Candidat `8650f23f008aba008b772959879aef47caff16ae`.
Dans le clone courant, les commits locaux de la remise précédente apparaissent
sous les références `dc8a067`, `c139b00`, `3f49eb0` et `f2d2618`, dans
l’ordre des mêmes sujets. Les verdicts datés ci-dessus restent attachés aux SHA
sur lesquels ils ont été rendus.

- [Contrôleur du registre](../check.py) · contrôle des identifiants, de la
  correspondance entre lignes et fiches, des états, de l’affectation et de sa
  dernière entrée au journal. Les mandats directs participent à la réservation
  unique avec les missions MVP et le graphe MIG-NNN. Le calcul du graphe et le
  contrôle de session de la première vague restent en place.
- [Tests ciblés](../test_session.py) · mandat inédit, cas nominal et conflits
  entre familles, fiche manquante ou non inscrite, chemin non canonique,
  doublon, état ou dernière réservation invalides et contrôles historiques.
- [Contrôleur des liens](../../../scripts/check-doc-links.py) · une seule
  occurrence de `./examples/shape_demo.rs` depuis
  `apps/desktop/src-tauri/vendor/mupdf-0.8.0/README.md` est signalée comme
  exception quand le fichier manque dans ce sous-ensemble vendored. Tout autre
  lien cassé et tout doublon restent des erreurs. Réexaminer l’exception à la
  prochaine mise à jour du vendor. Cette décision porte sur le lien
  documentaire. Le vendor et les réserves de MIG-001 sont conservés.

## §17 Requalification indépendante et recette

Le 28 décembre 2026, `workflow_unblock_qa` a rendu **PASS DOC** sur
`8650f23f008aba008b772959879aef47caff16ae` dans le checkout propre
`/workspace`, Linux x86_64 et Python 3.12.16. Luna étant indisponible,
le lanceur a exécuté la revue sur **Terra Medium (`gpt-6.1-terra`, `medium`)**
en contexte neuf, avec le mandat et le SHA candidat. Le relecteur était
distinct de l’auteur.

| Contrôle indépendant | Résultat |
|---|---|
| `git diff --check f2d2618..HEAD` et `git diff --cached --check` | Codes 0. Branche, ascendance, réservation et périmètre vérifiés. |
| `python -B docs/migration-native/check.py` | Code 0. 71 tickets, 104 arêtes, 34 niveaux, 1 083 liens locaux. |
| `python -B -m unittest discover -s docs/migration-native -p test_session.py -v` | Code 0. 9 tests réussis, avec régressions d’inventaire et de réservation. |
| `python -B scripts/check-doc-links.py` | Code 0. 1 548 liens contrôlés, 0 cassé, 4 liens de preuves locales exemptés, 1 exception MuPDF approuvée. |
| Simulation de liens manquants en mémoire | Autre exemple, autre README, autre version, fragment et doublon rejetés. |
| `sha256sum --quiet -c docs/migration-native/fixtures.sha256` | Code 0. Empreintes conformes. |

Build produit, campagnes fonctionnelles et nettoyage `NOT_RUN`.
Le [registre](../TICKET_REGISTRY.md) porte `VALIDATED` pour la QA du candidat.
DEV `IMPLEMENTED`, QA `PASS` sur `8650f23`, USER `NOT_RUN`,
intégration `PENDING`. Aucun SHA de recette ou d’intégration n’est renseigné.

### Recette mainteneur après amendement

1. Rejouer les deux contrôles documentaires et les tests ciblés ci-dessus.
   Vérifier le code 0, l’absence de lien cassé et la seule exception MuPDF.
2. Relire le registre. Vérifier la qualification de WORKFLOW-001, l’absence de
   réservation active et le maintien de MIG-001 à `BLOCKED`.
3. Reprendre [la recette documentaire initiale](#recette-mainteneur-préparée-5-à-10-minutes)
   pour l’index, le relais PAGES-001 et la conservation des artefacts.
   Examiner la politique sur un cas fictif, sans exécuter d’archivage.
4. Consigner le SHA de recette, le résultat et les réserves éventuelles.
   L’autorisation d’intégration appartient au mainteneur.
