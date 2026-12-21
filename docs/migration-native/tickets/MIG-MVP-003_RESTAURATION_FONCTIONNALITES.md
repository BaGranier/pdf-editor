# MIG-MVP-003 — Restauration des fonctionnalités principales sur le backend natif

**Nature :** implémentation fonctionnelle majeure, dans la continuité de MIG-MVP-002.  
**Statut initial :** READY sous réserve de vérification du socle et des preuves disponibles.  
**Cibles prioritaires :** Windows x64 MSVC et Linux x86-64.  
**Modèle conseillé :** Sol Extra High ; escalade vers Astra High/Extra High si un problème d’architecture, d’ABI/FFI ou d’intégrité complexe le justifie.  
**Livraison :** commits locaux sur la branche de session existante ; aucun push ni changement de branche.

## Contexte

PDF Editor devient une application desktop locale AGPL v3. Le frontend reste React/TypeScript/Vite, affiché par Tauri/WebView ; PDF.js reste le moteur de rendu. Les opérations documentaires passent par IPC Tauri vers le PDF Core Rust indépendant de Tauri et React, puis MuPDF-rs/mupdf-sys 0.8.0 et MuPDF C 1.27.2 (versions rapportées, à vérifier dans le lockfile effectif). Le backend Python/FastAPI historique est une référence de comportement et de QA, pas un fallback ni une dépendance du runtime natif.

MIG-MVP-002 a remplacé le parseur Rust provisoire par MuPDF. Les fonctionnalités rapportées sont l’ouverture, la navigation, le zoom, les miniatures, la rotation, le déplacement et la suppression de pages, undo/redo et export transactionnel. Le multi-document n’est pas encore restauré ; les PDF comportant notamment des annotations, liens ou widgets peuvent être volontairement en lecture seule.

Le dernier résultat Windows communiqué par le mainteneur est un PASS de la recette automatisée : build x64 MSVC, archives MuPDF, suites Rust/TS, WebView2 et oracles, SHA-256 des quatre sources et contrôle QPDF du document exporté. Référence locale rapportée : `data/output/MIG-MVP-002/windows-20261220T234216340Z`. Ce n’est pas une preuve de recette manuelle complète, de packaging autonome, ni de clôture de MIG-001. Vérifier également l’intégration réelle et versionnée du correctif Windows `max_align_t`, sans supposer la solution retenue.

Le mainteneur autorise le passage à MIG-MVP-003. L’agent doit vérifier le socle, associer les preuves réelles à MIG-MVP-002 et signaler un éventuel point encore non qualifié ; ne pas relancer un audit global ni bloquer pour une recette manuelle indisponible si le socle est techniquement exploitable. Un échec critique d’intégrité, un build natif qui ne fonctionne plus, ou une dépendance non autorisée doit en revanche être résolu ou remonté avant d’empiler de nouvelles mutations.

Les 71 tickets de migration précédents constituent un backlog, des exigences et un référentiel technique, **pas une nouvelle séquence à exécuter intégralement**. La redistribution publique reste interdite jusqu’à validation de MIG-001. Le prototype local n’autorise pas à incorporer de nouvelles dépendances dont les droits ne sont pas établis.

## Objectif

Restaurer, dans une seule mission concrète, le socle fonctionnel du PDF Editor historique qui rend l’application utilisable au quotidien :

1. Plusieurs documents indépendants dans un même workspace, avec ouverture, bascule, fermeture et état/historique propres.
2. Organisation et export de PDF réels comportant des annotations, liens et formulaires, sur les cas dont la préservation est démontrée.
3. Restauration des principaux outils de modification historiques, avec un périmètre sûr et des preuves sur les PDF réellement exportés.
4. Parité d’utilisation Windows/Linux sur le périmètre pris en charge ; qualification explicite des cas non supportés.

```text
Ouvrir plusieurs PDF locaux → sélectionner un onglet → organiser et éditer
→ annuler/rétablir par document → exporter une nouvelle copie via dialogue natif
→ rouvrir dans PDF Editor et un lecteur indépendant → retrouver le contenu attendu
et les éléments du PDF non concernés par les opérations, originaux inchangés.
```

## Inspection préalable obligatoire (courte et opérationnelle)

Exécuter `git status --short`, `git branch --show-current`, `git log -5 --oneline` et relever le HEAD de départ. Rester sur la branche de session `agent/...` effectivement ouverte ; ne pas créer de branche ou worktree.

Lire les mandats réellement présents, notamment :

- `docs/migration-native/tickets/MIG-MVP-002_MUPDF_NATIVE_BACKEND.md`, le guide QA Windows, le rapport de correction Windows et les preuves accessibles ;
- `FEATURE_PARITY.md`, `NATIVE_API.md`, `TARGET_ARCHITECTURE.md`, `TEST_STRATEGY.md`, `LICENSE_REVIEW.md`, `TICKET_REGISTRY.md`, `CONTINUITE_GIT.md` et les tickets pertinents dans `docs/migration-native/` ;
- frontend `apps/web/src`, composants d’édition, tests et E2E ; shell `apps/desktop`, commandes IPC et scripts de compilation ; localiser le PDF Core, ses crates et fixtures effectives ;
- implémentation et tests historiques `services/pdf-engine/` uniquement pour retrouver les contrats, comportements et cas limites, ainsi que les fixtures MIG-003 et contrats MIG-005 ;
- versions verrouillées Cargo/npm, profil MuPDF et restrictions de licence effectives. Ne pas changer de moteur ni mettre à jour les dépendances sans nécessité, justification et revue de leur provenance.

Dresser une **matrice courte** fonctionnalité historique → comportement actuel → restauration prévue → critère et preuve. Ajouter seulement les lignes utiles au périmètre et mettre à jour un document de référence existant plutôt que produire un nouveau programme de migration.

# 1. Périmètre fonctionnel et ordre impératif des priorités

Les trois lots sont des étapes à implémenter dans le même ticket. Livrer chacun par commits cohérents et garder le code utilisable entre deux lots. Ne pas passer aux opérations les plus risquées si le socle multi-document et l’intégrité sont défaillants.

## Lot A — Multi-document et workspace (obligatoire)

- Restaurer le workflow historique multi-onglets : ouverture successive de plusieurs PDF via le dialogue natif, bascule rapide, réouverture et fermeture individuelle, sans remplacer le document actif par erreur. Réutiliser les comportements historiques pertinents (raccourcis, commandes de fermeture, présentation, état de navigation).
- Chaque document possède une identité et une session native distinctes ; le Core associe uniquement les mutations, plan d’organisation, export et ressources à cette session. Une requête obsolète ou un identifiant invalide ne doit jamais agir sur le document actif par défaut.
- Conserver par document au minimum navigation, zoom, sélection pertinente, historique undo/redo, dirty state et capacités. La bascule ne crée pas de mutation. Une fermeture dirty doit demander confirmation ou offrir export/annulation selon l’UX existante ; fermer un document libère ses ressources sans affecter les autres.
- Tester au minimum trois documents dont deux modifiés différemment, deux ouverts depuis un fichier de même nom dans des dossiers distincts, et des changements d’onglet pendant une opération en cours. Gestion déterministe de l’ouverture répétée du même fichier, conforme à l’historique ; aucun alias ne doit permettre un écrasement du fichier original.
- Restaurer la restauration de session/autosauvegarde historique seulement dans la mesure où elle est nécessaire et réalisable de façon sûre avec les identités natives ; aucune persistance implicite des PDF personnels vers un service externe. Si la restauration des sessions après redémarrage ne peut pas être garantie, conserver l’ouverture et le multi-document en session et documenter la limitation.

## Lot B — Organisation des PDF complexes et préservation (obligatoire)

- Maintenir rotation, déplacement, suppression de pages et, si historiquement disponibles, réorganisation multi-sélection, ajout de pages, duplication et import/combinaison entre PDF ouverts. Pour import/combinaison, ne l’activer que lorsque les relations et ressources importées sont prouvées sûres ; si une variante ne peut pas être qualifiée, la laisser désactivée avec justification.
- Remplacer la restriction globale « document annoté ou avec formulaire = lecture seule » par des capacités **par opération et par document**, sur des cas supportés et prouvés. Ne jamais lever la restriction pour tous les PDF sur la seule base de l’ouverture réussie.
- Sur un PDF contenant annotations, liens et widgets, une opération autorisée doit préserver les éléments des pages conservées : textes, vecteurs, images, ressources, géométries, rotations, annotations et apparences, formulaires/valeurs, actions et destinations applicables, labels, signets et autres structures concernées. L’agent doit distinguer les relations que MuPDF maintient automatiquement de celles qui nécessitent un remappage ou un refus.
- Pour une destination vers une page supprimée, un widget partagé sur plusieurs pages ou une relation appartenant à un document importé, établir un comportement explicite et sûr (remappage démontré, traitement déterministe annoncé, ou refus), jamais une perte silencieuse ou un lien qui cible une mauvaise page.
- Prévoir des cas de lecture seule pour les structures inconnues, documents protégés, signés, formulaires XFA, relations complexes et autres configurations non qualifiées. Ne pas faire croire qu’une signature cryptographique reste valide après modification. Vérifier permissions, authentification, droits d’écriture et capacités réelles selon le type de document ; ne pas contourner les restrictions.
- Conserver les exports transactionnels : fichier original intouchable, cible indépendante, contrôle des alias/chemins, gestion de l’annulation et des erreurs d’écriture. Valider le document produit et pouvoir le rouvrir. Une suppression normale de page ou de contenu n’est pas un biffage sécurisé.

## Lot C — Restauration de l’édition principale (obligatoire sur les cas de base définis ci-dessous)

Réutiliser les outils historiques et les contrats appropriés au lieu de créer une nouvelle UI. Ne pas rendre visible un outil qui n’a pas de backend natif fonctionnel ou qui ne réalise qu’une modification visuelle non exportable.

| Famille | Minimum fonctionnel attendu | Limites à maintenir explicitement |
|---|---|---|
| Annotations / commentaires | Créer, sélectionner, modifier, déplacer (si applicable) et supprimer une annotation supportée ; retrouver ses propriétés dans le fichier exporté. | Types d’annotations avancés non qualifiés ; préserver ceux qui ne sont pas modifiés. |
| Marquage du texte et dessin | Surlignage, soulignement/biffure visuelle et dessin libre si historiquement présents ; propriétés principales et géométrie fidèles. | Le marquage n’est pas du biffage sécurisé. Ne pas confondre annotation et suppression du contenu sous-jacent. |
| Formes et texte ajouté | Insérer et modifier les formes et zones de texte usuelles ; sélection, déplacement, dimensions, couleur/opacité et export fidèle selon capacités historiques. | Pas de rasterisation de la page entière ; limitations de polices et transformations clairement indiquées. |
| Signature visuelle et filigrane | Réintégrer la signature visuelle et le filigrane historiques sur les cas usuels, en préservant les ressources et la géométrie. | Aucune prétention de signature électronique cryptographique ou de conservation des certificats après modification. |
| Champs de formulaire | Lire et modifier les valeurs de champs AcroForm courants (texte, case à cocher, boutons radio et choix si disponibles dans le produit historique), préserver widgets, apparences, valeurs et autres champs. | Création avancée de formulaires, scripts, XFA et structures non qualifiées désactivés ; ne pas exécuter les actions PDF actives au-delà de la politique existante. |
| Édition de texte existant | Restaurer au minimum les cas historiques simples réellement démontrables (texte sélectionnable, remplacement localisé avec géométrie et gestion d’overflow explicites) ; réutiliser les contrôles historiques. | Si encodage, police, layout ou structure ne permettent pas une écriture fiable, refuser localement ; ne pas remplacer un texte par un rectangle ou une image en prétendant l’avoir modifié, ni masquer une perte de fidélité. |

Le minimum de chaque famille est attendu ; si une famille ne peut pas être rendue sûre pendant la mission, livrer les autres, maintenir l’outil concerné indisponible avec un motif précis et noter **PARTIAL** avec la liste des critères manquants. Les opérations plus avancées présentes dans l’application historique (par exemple édition structurelle de formulaires, création de champs, verrouillage des formulaires ou outils de mise en page sophistiqués) peuvent être réintégrées si elles sont proches des primitives déjà validées et n’élargissent pas les risques ; sinon les référencer explicitement comme différées. Ne pas multiplier les tickets ni tenter une parité intégrale à tout prix.

# 2. UX / interface

- Restaurer l’apparence et les interactions historiques pertinentes (onglets, barre d’outils, inspecteur, popovers, raccourcis), sans refonte globale, ni nouvelle interface séparée pour le MVP.
- Conserver thème clair/sombre, zoom, miniatures, navigation, modes de vue existants disponibles dans le périmètre natif ; ne pas présenter un outil absent comme opérationnel.
- Indiquer capacités et raisons de refus compréhensibles, sans erreur silencieuse. Prévoir progression/annulation lorsque l’opération existante le permet ; aucune promesse d’annulation si le moteur ne l’implémente pas encore. Garantir absence de mutation partielle visible après un refus.
- Une action de changement d’onglet, zoom, sélection ou lecture de propriétés ne doit pas déclencher une sauvegarde ni contaminer un autre document.

# 3. Modèle / état frontend et contrats IPC

- Réutiliser contrats MIG-005 et types existants ; étendre de façon cohérente les commandes et DTO neutres, avec identifiants document/session, pages stables et révisions lorsque nécessaire. Ne pas créer une deuxième source de vérité concurrente.
- Rejeter payloads invalides, sessions fermées et opérations sur révisions obsolètes ; garantir le résultat ou l’erreur d’une opération pour le bon document, même si l’onglet actif change. Sérialiser les mutations concurrentes d’une même session ou les refuser explicitement.
- Les états de vue restent propres à chaque document ; le Core pilote les états métier et capacités. Le frontend ne doit pas simuler un succès du moteur ou conserver une édition incohérente avec l’export.
- Conserver IPC native, pas de service HTTP ou de fallback Python. Adapter la gestion des octets et ressources PDF à l’architecture existante, sans copies inutiles ni exposition de chemins arbitraires. Valider les limites des permissions Tauri et des commandes.

# 4. Coordonnées et viewer

Conserver PDF.js pour l’affichage. Les opérations positionnelles et objets d’édition doivent rester exprimés dans l’espace PDF, avec conversion viewport/PDF vérifiée pour rotation, CropBox/MediaBox, pages portrait/paysage, zoom, DPR et redimensionnement. Réutiliser les transformations fiables historiques ; définir une identité de page qui ne devient pas incorrecte lors d’un reorder. Synchroniser aperçu et export sans laisser de calques obsolètes. Les annotations et widgets non édités ne doivent pas apparaître en double.

# 5. Undo / redo

Historique indépendant par document, incluant organisation de pages, mutations des annotations, formes, texte, signatures visuelles, filigranes et valeurs de formulaires supportées. Une action logique = une entrée (pas de mutation par pointermove). Les actions composées sont atomiques. Vérifier undo puis redo après reorder, changement d’onglet et export ; conserver l’état historique d’une manière cohérente. Un échec de mutation laisse les historiques cohérents.

# 6. Dirty state

Toute mutation réussie du document affecte uniquement son dirty state. Bascule, navigation, sélection, zoom, dialogue annulé et opération refusée ne le modifient pas. Undo jusqu’au point propre doit refléter l’état réel ; définir et tester ce que signifie un export réussi par rapport au point sauvegardé, sans prétendre avoir modifié physiquement l’original. Confirmer fermeture d’un document dirty et fermeture globale avec plusieurs documents dirty.

# 7. Backend / export PDF

- Étendre PDF Core Rust indépendamment du shell. Utiliser MuPDF-rs/mupdf-sys selon les APIs disponibles et vérifiées. Interdiction de Rust `unsafe` dans le PDF Core, conformément à MIG-MVP-002 ; si l’API sûre ne suffit pas, ne pas introduire silencieusement une FFI fragile, demander une décision documentée ou laisser l’opération non disponible.
- Ne pas contourner les garde-fous mémoire, le correctif Windows d’alignement, le profil compilé, les permissions ou les contrôles d’intégrité. Ne pas modifier le cache `.cargo/registry`.
- Conserver la séparation des primitives moteur, des règles métier et des opérations d’export, et les codes d’erreur stables. Autoriser des modifications locales uniquement sur un document de travail ou un plan transactionnel ; en cas d’échec, aucune édition partielle, aucun fichier final trompeur, aucune altération de l’original.
- Préserver objets non concernés, texte et contenu vectoriel autant que possible ; aucune rasterisation intégrale en guise de solution de compatibilité. Ne pas écrire de données personnelles dans logs/fixtures. Protéger les chemins source/cible et nettoyer les temporaires sans détruire une source ou un résultat valide.
- Export autonome de la copie ; vérifier le fichier final par réouverture, analyse structurelle et comparaisons adaptées. Un `qpdf --check` réussi n’est pas une preuve suffisante de fidélité.

# 8. Rétrocompatibilité

Réutiliser l’UX et les modèles historiques pertinents sans dépendre de l’API Python au runtime. Assurer la compatibilité des contrats versionnés utiles et de l’ouverture des documents déjà supportés par MVP002. Les données persistées dont le format change doivent être migrées de manière explicite ou refusées sans perte ; ne pas promettre la reprise d’une ancienne session non testée. Le profil de référence historique doit pouvoir rester disponible séparément pour les comparaisons.

# 9. Accessibilité

Navigation clavier entre outils et onglets, focus visible, aria-label des boutons symboliques, Escape pour fermeture de popover, raccourcis undo/redo et navigation n’interférant pas avec les champs texte. Ne pas coder l’état dirty/lecture seule exclusivement par la couleur.

# 10. Tests frontend

Couvrir l’isolation des documents et historiques, identité de page après reorder, fermeture dirty, changement d’onglet pendant IPC, erreurs et capacités, contrôles et modèles d’édition, géométrie, undo/redo, dirty state, export annulé et réussi. Réutiliser les tests historiques, mocks et fixtures pertinents mais ne pas confondre mock IPC et exécution native. Tester les composants partagés touchés, thèmes et modes de vue selon périmètre. Rapporter le nombre réel de résultats.

# 11. Tests backend et oracles indépendants

Couvrir :

- sessions distinctes, sessions obsolètes et opérations concurrentes, erreurs/annulations, original SHA-256 inchangé ;
- organisation du corpus MIG-003 et PDF synthétiques avec annotations, liens (internes/externes), widgets, valeurs, rotations et ressources héritées ;
- conservation/remappage des relations pour les cas supportés, refus des cas ambigus, formulaires non supportés, PDF protégés/signés/malformés et écritures interrompues ;
- chaque famille d’édition du lot C sur des fixtures synthétiques : type d’objet attendu, page, géométrie, propriétés, valeurs et export ; comparaison avant/après des objets non directement concernés ;
- comparaison structurelle indépendante (QPDF, pypdf, Poppler ou oracles déjà disponibles), extraction de texte, comparaison visuelle rendue si pertinente, mesures avec tolérances justifiées. Ne pas se limiter à un test MuPDF qui relit ce qu’il vient de produire. Comparer les comportements au backend historique quand cela fournit un oracle pertinent ; MIG-009 n’est pas considéré comme fini simplement parce que des contrôles ponctuels existent.

# 12. E2E Playwright et desktop natif

Ajouter ou adapter un scénario E2E multi-document, organisation/édition, undo/redo, export et réouverture. Exécuter les tests après leur dernière modification, et maintenir les tests historiques ciblés. La preuve majeure est un smoke test dans une **vraie fenêtre Tauri** sur Linux et, si environnement disponible, Windows WebView2. Un scénario Playwright web ou mocké ne qualifie pas le desktop. Si Windows n’est pas disponible côté agent, fournir une recette W1–W6 courte et un script reproductible adapté à MIG-MVP-003 (réutiliser les mécanismes MVP002 de vérification de profil, d’oracles et de journalisation, ne pas les affaiblir). Marquer `NOT_RUN` et distinguer preuves automatisées de contrôles manuels.

# 13. QA manuelle (cible mainteneur : environ 15–20 minutes, hors build)

| Test | Actions et résultat attendu |
|---|---|
| W1 | Ouvrir trois PDF par le vrai dialogue, basculer entre eux, vérifier zoom et navigation propres. |
| W2 | Modifier deux documents distincts, réorganiser des pages, undo/redo ; aucune mutation croisée, fermeture dirty confirmée. |
| W3 | Ouvrir fixture annotée avec liens et formulaire, effectuer une rotation/reorder autorisé ; vérifier préservation et signalement des opérations non autorisées. |
| W4 | Créer une annotation, une forme/zone de texte, un marquage supporté ; modifier un champ de formulaire et un texte existant simple ; tester les outils restaurés, undo et redo. |
| W5 | Annuler puis effectuer un export natif vers une nouvelle copie ; rouvrir dans l’app et un lecteur indépendant, contrôler page/objets/valeurs, original inchangé. |
| W6 | Fermer un onglet dirty sans perdre un autre document, fermer l’application et la relancer ; vérifier comportement des documents protégés/non supportés. |

Ajouter les variantes utiles (50/100/150 % de zoom, page tournée, paysage) et le statut `PASS/FAIL/NOT_RUN/BLOCKED` par test. Les PDF personnels ne doivent pas être archivés comme preuves sans autorisation ; utiliser les fixtures synthétiques pour la recette documentée.

# 14. Non-régression

Conserver intégralement les garanties et fonctionnalités de MIG-MVP-002 : ouverture, affichage, navigation, miniatures, zoom, rotation/déplacement/suppression, undo/redo, copie transactionnelle, fermeture normale, moteur MuPDF, contrôles d’intégrité et build Linux/Windows. Pas de fallback vers Python ni retour du parseur provisoire. Surveiller les performances et les ressources au moins lors d’ouverture de plusieurs documents et d’export (constats mesurés, pas de promesse de gain). Rapporter toute régression par rapport à la baseline disponible.

# 15. Hors périmètre

- Remplacement de PDF.js par un renderer MuPDF ; migration vers une UI native alternative.
- Restauration OCR, DOCX et conversions documentaires avancées ; biffage sécurisé (reste désactivé) ; signatures cryptographiques ; édition généralisée spécifique à des structures PDF non supportées.
- Worker natif supervisé, sandbox moteur, packaging autonome et qualification macOS : chantiers ultérieurs. Ne pas faire passer l’application pour isolée contre les crashes C ; conserver les protections déjà présentes.
- Audit global de redistribution MIG-001, optimisation Vite, refonte visuelle, montée de version non justifiée, nouvelle roadmap de dizaines de tickets, fermeture artificielle de MIG-MVP-002.

# 16. Ordre recommandé d’implémentation

1. Inspection courte, état MVP002 et matrice de parité utile ; refaire un smoke test du socle.
2. Lot A : contrats/sessions natives, workspace et historique par document, intégrité, tests.
3. Lot B : classification de capacités, organisation de documents annotés et formulaires préservés, refus explicites, oracles, tests.
4. Lot C : réintroduire par famille les composants historiques, adapter IPC/Core, coordonnées, export, undo/redo, tests sur PDF réel.
5. Non-régression Rust/TS, lint/typecheck/build, native Linux, E2E, preuves indépendantes du PDF, recette Windows ou instructions adaptées.
6. Documentation, rapport d’exécution, commits propres et résultats effectifs. Si risque critique, interrompre l’extension de fonctionnalité ; livrer un état cohérent et qualifier la limitation au lieu de désactiver une protection.

# 17. Documentation

Mettre à jour uniquement les références réellement concernées : matrice de parité, NATIVE_API/capacités, guide de développement natif, script/recette Windows, documentation des restrictions et dette. Référencer provenance éventuelle des modifications de crates et profil de compilation. Inscrire les preuves de MIG-MVP-002 récupérées dans le ticket correspondant, sans réécrire son cahier des charges ni inventer de validation manuelle. Actualiser le registre de tickets existant, sans marquer les 71 tickets comme automatiquement terminés.

# 18. TODO / dette technique

Classer les limites et fonctionnalités différées dans la référence historique existante. Distinguer cas refusé volontairement, défaut, test non exécuté et fonctionnalité hors périmètre. Prioriser pertes de données/erreurs d’intégrité avant améliorations visuelles. Le lot C non terminé doit être nommé et localisé, pas dissimulé sous une mention générale de dette.

# 19. Git — avant modification

Rester sur la branche de session `agent/...` active, montée depuis `.agent/workspace/` dans `/workspace`. La branche hôte visée est `migration/python-to-native` mais **ne jamais y basculer dans le conteneur**. Ne pas créer de worktree, ne pas modifier main, ne pas altérer les métadonnées du gestionnaire d’agents. Préserver les modifications non liées. Ne pas amender, reset, rebase destructif ou reconstruire des objets Git manquants. Aucun push. Le mainteneur récupérera les commits via `make agent-diff`, `make agent-stop`, `make agent-apply` depuis le dépôt hôte.

# 20. Vérifications avant commit

- `git status --short`, `git diff --check`, `git diff --stat` ; contrôler le périmètre des hunks.
- Suites Rust du PDF Core et du shell selon les manifestes effectifs, compilation native et vérification du profil MuPDF ; commandes de build verrouillées présentes dans le repo. Tester lint/types/tests/build frontend (Vitest, Playwright selon les scripts réellement disponibles).
- Exécuter les oracles et smoke/E2E natifs sur les fixtures ; tests historiques ciblés là où utiles. Windows natif si disponible, sinon qualifier précisément le statut et les instructions de validation. Ne déclarer vert qu’un test réellement exécuté sur la version finale.

# 21. Commit

Créer des commits locaux cohérents, au minimum un lot fonctionnel indépendant lorsque pertinent, puis documentation et rapport. Exemples indicatifs : `feat(native): restore isolated multi-document sessions`, `feat(core): preserve supported annotations during page organization`, `feat(editor): restore native editing tools`, `test(native): cover multi-document export and structure preservation`, `docs: record MVP003 qualification`. Ne pas inclure des artefacts de build, PDF personnels, fichiers de logs confidentiels ni caches. Conserver les preuves reproductibles et les chemins des rapports.

# 22. Après commit

Vérifier `git branch --show-current`, `git status --short`, `git log -5 --oneline`, `git show --stat --oneline HEAD`. Worktree propre sauf exceptions explicitement conservées et documentées. Branche de session inchangée. Aucun push. Le rapport d’exécution doit être directement annexé à ce ticket, sans effacer le cahier des charges initial ; le commit de rapport final peut naturellement être identifié par le HEAD communiqué à part.

---

# Critères d’acceptation

## Fonctionnel et UX

- [ ] Lot A : au moins trois PDF ouverts simultanément ; isolation d’identité, vue, historique, dirty state et export ; fermeture propre.
- [ ] Lot B : rotation/reorder/suppression sur les PDF complexes supportés ; les annotations, liens et widgets non concernés restent corrects ; refus sûr des cas non qualifiés.
- [ ] Lot C : chacune des six familles du tableau fonctionne sur le périmètre de base et produit un résultat PDF vérifiable ; toutes les limites sont signalées ; outils non réalisés désactivés.
- [ ] UX historique réutilisée, thèmes et interactions préservés, pas de chevauchement ni confusion entre une modification affichée et une modification exportable.
- [ ] Coordonnées correctes malgré zoom/rotation/reorder ; navigation, sélection et changement d’onglet sans mutation.

## État, architecture et intégrité

- [ ] Undo/redo et dirty state indépendants par document ; opérations invalides sans modification partielle.
- [ ] IPC et PDF Core natifs, pas de Python/FastAPI au runtime, pas de fallback, contrôles mémoire et permissions conservés.
- [ ] Fichiers originaux SHA-256 inchangés ; export transactionnel et réouverture indépendante ; fidélité structurelle et visuelle démontrée pour les cas supportés.
- [ ] Aucun contournement du profil MuPDF ni des obligations de provenance, aucune redistribution publique.

## Tests et livraison

- [ ] Tests Rust/TS, lint/typecheck/build et contrôles indépendants réellement exécutés et réussis sur le périmètre obligatoire.
- [ ] E2E desktop Linux réel réussi, non-régression MIG-MVP-002 ; Windows build et recette automatisée/manuelle qualifiés sur le résultat final ou statut explicite temporaire `PARTIAL` jusqu’à validation.
- [ ] Documentation et rapport dans le ticket, matrice de parité mise à jour, commandes et résultats réels, limitations classifiées.
- [ ] `git diff --check`, commits locaux, branche de session inchangée, worktree propre ou exceptions documentées, aucun push.

# Rapport final attendu — à remplir par l’agent (sans supposer les résultats)

**Statut :** DONE / PARTIAL / BLOCKED.  
**Verdict :** GO pour les fonctionnalités qualifiées / GO WITH CONDITIONS / NO GO ; distinguer prototype, parité et redistribution.  
**Démarrage :** branche, SHA de départ, état du worktree, preuves MVP002 effectivement constatées.  

| Lot / famille | Implémenté | Testé / plateforme | Preuve (commande, résultat, chemin) | Limitations |
|---|---|---|---|---|
| A — Multi-document | | | | |
| B — Organisation et préservation | | | | |
| C — Annotations/commentaires | | | | |
| C — Marquage et dessin | | | | |
| C — Formes/texte ajouté | | | | |
| C — Signature visuelle/filigrane | | | | |
| C — Formulaires | | | | |
| C — Texte existant | | | | |

Ajouter :

- Résumé des changements d’architecture, capacités et types, invariants d’intégrité, restrictions et décisions justifiées ; différences avec l’historique, dette et risques restants.
- Résultats par suite : commandes exactes, nombre de tests, date, plateforme, versions/lockfile, fixture, oracles, output ; `NOT_RUN` avec raison, pas de résultats inventés. Échecs et corrections clairement décrits ; ne pas écraser l’historique des échecs.
- Preuves Windows et recette W1–W6, éventuelles validations mainteneur encore nécessaires. État de MIG-MVP-002 et MIG-001 distinct.
- Fichiers de documentation modifiés ; liste des commits (hash + message), HEAD final, état du worktree, push non effectué.

**Consigne finale :** une mission d’implémentation concrète, pas un audit de planification. S’appuyer sur les données du repository ; si un critère obligatoire reste non démontré, ne pas déclarer DONE. Préserver la sûreté des documents plutôt que produire une apparence de parité.
