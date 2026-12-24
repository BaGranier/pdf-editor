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

---

## Exécution du 21 décembre 2026

**Statut proposé et inscrit au registre — PARTIAL. Verdict — GO WITH CONDITIONS** pour les essais locaux sur le périmètre qualifié sous Linux x86-64. La revue par le mainteneur et la qualification Windows de cette version restent ouvertes. Pas de parité générale ni de redistribution. MIG-001 reste BLOCKED. Les cases du cahier initial sont conservées et les résultats sont consignés ci-dessous.

### Point de départ et décision de poursuivre

Branche fournie `agent/20261221T113740370277Z`, unique worktree dans `/workspace`, état propre, HEAD initial `4ca1ca2441dcd4d55cbd9f7e08933dcbe45b3220`. Contrôles de départ par `git status --short`, `git branch --show-current`, `git log -5 --oneline`, `git rev-parse HEAD` et `git worktree list`. Le nouveau mandat présent au HEAD manquait dans le registre et dans la liste des exceptions du contrôleur documentaire. Ajout explicite comme mission transversale sans changer les 71 tickets, leur graphe, les contrats générés ou les statuts de MIG-003 et MIG-005.

Le [complément au journal MVP002](MIG-MVP-002_MUPDF_NATIVE_BACKEND.md#16-vérification-du-socle-le-21-décembre-2026-pour-mig-mvp-003)
distingue le PASS Windows communiqué par le mainteneur des essais locaux. Le répertoire Windows rapporté n’est pas disponible ici. Le correctif `40c07c2` est bien versionné dans `vendor/mupdf-0.8.0/src/device/native.rs`, avec `cfg(target_env = "msvc")`, alignement 8 et assertion active. Aucun changement de crate, cache de sources Cargo, profil C, ACL, lockfile ou dépendance du produit.

Avant les mutations, les six tests Core de la base ont réussi. Lancement de l’ancien binaire QA construit avec les assets natifs, `TAURI_CONFIG` du profil et `cargo build --locked --features native-qa --bin pdf-studio-local --message-format=json-render-diagnostics`, avec les contrôles checkLock et checkArchives du dépôt. Étape 9 réussie, copie contrôlée par QPDF et pypdf. Les passages intermédiaires A et B ont encore atteint l’étape 9 (`desktop-UyKo4B`, `desktop-E5NMGG`), puis C l’étape 15 (`desktop-AKeKd1`). La preuve finale est distincte.

### Résultats fonctionnels

Les noms de fichiers seuls désignent les sorties du Core dans `data/output/MIG-MVP-003/core-YDKfbA`. **WebView** désigne ici Tauri/WebKitGTK avec le vrai moteur et les choix de fichiers instrumentés. **GTK** désigne le binaire normal avec Zenity piloté sous Xvfb. Les deux ont été exécutés sous Linux.

| Lot ou famille | Réalisation | Vérification Linux | Limite observable |
|---|---|---|---|
| A · Documents | Registre natif, réactivation du même chemin canonique comme dans le flux historique, homonymes distingués, historique de 100 actions, sélection, zoom et point sauvegardé par onglet | WebView étapes 9–15, quatre onglets dont deux copy.pdf, deux documents modifiés, bascule pendant une rotation, export, undo puis redo. GTK avec deux confirmations de fermeture. Playwright pendant une sauvegarde différée | Six sources, 50 Mio au total. Pas d’autosauvegarde, de reprise après redémarrage ni d’import d’anciennes sessions |
| B · Pages | Rotation, déplacement, suppression d’une plage contiguë. Duplication et page vierge sur document sans relations annotées | `gref-a.pdf`, `workspace.pdf` et `copies.pdf`, ordre, références, boîtes, ressources, image, vecteurs, annotation masquée, popup, widget, URI, destinations internes et auto-lien. Suppression de la troisième page libre. Refus des orphelins et des graphes ambigus | Pas de greffe entre documents. Pages de widgets et cibles de liens obligatoires, même si le lien devait disparaître. Pas de remappage implicite |
| C · Commentaires | Note Text, sélection, contenu, position, dimensions, couleur, suppression et restauration | WebView modifie DRAFT en QA COMMENT. GTK exporte QA GTK. pypdf vérifie Contents et Rect. Le pilote supprime puis restaure le surlignage | Édition des objets du plan courant. Les annotations importées ou rouvertes sont préservées, sans reprise de leur édition |
| C · Marquage et dessin | Highlight, Underline, StrikeOut et Ink | `edits.pdf`, QuadPoints, InkList, traits et rendu Poppler. Surlignage de la copie WebView sur page tournée | Zone manuelle, un tracé par objet, sans biffage sécurisé |
| C · Formes et texte ajouté | Rectangle, ellipse, ligne, FreeText, déplacement par glisser ou coordonnées, taille, couleur et opacité | `edits.pdf`, Rect, CA, C, BBox et apparences, rendu indépendant. Rectangle du parcours WebView et du navigateur | Ligne diagonale, texte Courier ASCII sur une ligne, pas de transformation arbitraire |
| C · Signature et filigrane | Paraphe dessiné Ink et tampon texte Stamp avec opacité | `edits.pdf`, Subj, points, texte, flux d’apparence et pixels visibles | Signature visuelle seule, sans certificat. Pas d’image importée ni de répétition automatique |
| C · Formulaires | Tx simple, case à cocher, boutons radio avec parent sur une page, liste et combo à choix unique | `pdf-acroform.pdf`, `radio.pdf`, contrôles de V, AS, AP, I, parent et champs intacts. ALPHA devient BRAVO dans la copie WebView et reste visible à la réouverture | Apparence texte régénérée en Courier, champs verrouillés, multilignes ou complexes préservés sans modification. Pas de création structurelle |
| C · Texte existant | Sélection de la première chaîne admissible, remplacement réel du Tj en conservant la position et le reste du flux | `edits.pdf` et copie WebView, extraction de EDIT 2 à la place de GREF A2, comparaison du flux décodé, voisin intact, test de dépassement | Un flux brut de 64 Kio au plus, première ligne BT /F1 … Tf … Td (…) Tj ET, Helvetica Type1 standard, A–Z, chiffres, espaces. Largeur bornée par les métriques Helvetica, sinon TextOverflow |

Les six familles ont un chemin d’export vérifié dans le Core. Seul un sous-ensemble a été manipulé de bout en bout dans la WebView. Le profil réutilise les onglets et styles historiques, les icônes, le sélecteur de couleur, les primitives du plan de pages, le chargeur PDF.js et les types utiles. L’inspecteur compact reste spécifique au profil natif. L’ensemble des popovers, raccourcis, modes de vue et opérations historiques n’a pas été porté. Le cadre pointillé est un brouillon. Seul **Appliquer** déclenche une mutation. Les brouillons ne sont pas sauvegardés.

### Contrat, transactions et protections

- [IPC 1.1 et limites](../NATIVE_API.md#contrat-effectivement-utilisé-par-mig-mvp-003-au-21-décembre-2026). Le shell n’accepte que la fenêtre principale locale. Il rattache les plans v2 mono-source et leur extension locale `changes` à la source, aux occurrences et à la révision. Un verrou non bloquant sérialise les travaux. L’interface autorise la bascule et adresse le résultat à son propriétaire. Une session libérée ou une révision obsolète échoue sans repli sur l’onglet actif.
- Les rotations, suppressions et insertions restent des mutations privées du graphe. Le Core conserve les objets indirects des pages, matérialise les ressources et boîtes héritées, pose les parents et reconstruit Kids et Count. Les références aux objets conservés restent donc valides. Une copie reçoit un dictionnaire de page propre. Les relations qu’il faudrait greffer ou remapper sans preuve sont refusées. Catalogues inconnus, labels, signets, actions actives, XFA et champs répartis sur plusieurs pages ne sont pas qualifiés. Les droits, le chiffrement, Perms, SigFlags et les types de champs sont contrôlés. Un fichier protégé peut être refusé dès l’ouverture.
- L’aperçu est reconstruit depuis la source immuable par le Core sans Tauri ni Rust unsafe. Après relecture du PDF, contrôle des objets et de leur ordre par le Core, PDF.js vérifie le nombre de pages et leurs rotations. L’acceptation exige le même JSON préparé. L’historique avance après acceptation. Un changement de vue ou un dialogue annulé ne déplace pas le point propre. Undo et redo comparent le contenu du plan au dernier export réussi. Chaque action admise produit une seule entrée.
- Le passage des coordonnées CSS à l’espace PDF utilise le viewport PDF.js et la taille réelle du cadre, indépendamment du DPR. Les annotations sont rendues dans la copie. Le calque interactif ne redessine pas les objets validés. Le profil garde les thèmes, miniatures, clavier et les raisons de refus. Les raccourcis de document laissent la saisie aux champs.
- Export des octets acceptés, ou de la source à la révision zéro. Cible PDF nouvelle, refus des alias et parents ambigus, temporaire voisin synchronisé et relu, publication sans écrasement, longueur et SHA-256 relus. Une écriture incertaine bloque les exports suivants. Les tests injectent un échec d’écriture et vérifient l’absence de copie finale. L’annulation concerne les dialogues. Le calcul du moteur n’est pas interruptible.
- Limites résiduelles dans la [dette technique](../../product/TECHNICAL_DEBT.md#prototype-mig-mvp-003). Une suppression logique peut laisser des octets récupérables. Le processus C n’est pas isolé. Le coût de la recomposition, la perte d’un accusé IPC et les changements concurrents de répertoires restent à qualifier. Aucune garantie de fidélité au-delà des témoins testés.

### Plateforme, commandes et résultats

Debian 12 GNU x86-64, GCC 12.2, libclang 14, GTK 3.24.38, WebKitGTK 2.50.6, Rust et Cargo 1.100.1, Tauri 2.12.5, MuPDF-rs et mupdf-sys 0.8.0, MuPDF C 1.27.2. Node 22.22.0, npm 10.9.4, Vite 6.4.3, PDF.js 6.2.108, Vitest 4.1.10 et Playwright 1.62.0. QPDF 11.3.0, pypdf 6.14.2, Poppler 22.12.0 et Pillow 13.0.0 pour la QA. SHA-256 de Cargo.lock `48e78bd245860dd58c3a32095a7cf4121097810457ecdf3ce7a71b44661ecc0e`. Les deux package-lock et Cargo.lock sont inchangés.

Outillage absent du conteneur fourni localement sous `.cache/m3`, avec caches, sysroot, profil, temporaires et cible Cargo dans le workspace. Build debug avec `CARGO_PROFILE_DEV_DEBUG=0`. Xvfb 1440 × 960, PRoot pour les emplacements des bibliothèques et processus WebKit, rendu logiciel. Le PATH du binaire QA ne contient que son dossier, celui du binaire normal uniquement Zenity. Aucune API HTTP, aucun Python dans le runtime natif. Les scripts Python ci-dessous sont réservés aux tests.

Résultats après la dernière correction pertinente, code 0 sauf mention explicite. Les journaux filtrés et empreintes des onze PDF du Core sont dans `data/output/MIG-MVP-003/core-YDKfbA/proofs`, ignoré par Git. Les commandes de reproduction sur machine équipée sont dans le [guide](../../getting-started/DEVELOPMENT.md#vérifier-le-profil-natif).

| Répertoire et commandes | Résultat |
|---|---|
| Apps web et desktop, `npm ci --no-audit --no-fund` dans chacune | Dépendances verrouillées installées |
| `apps/desktop/src-tauri`, `cargo fmt --all -- --check`, puis `export TAURI_CONFIG="$(cat tauri.native.conf.json)"` et `cargo test --workspace --locked --features native-mvp` avec PDF_CORE_QA_DIR neuf | 33 réussis, dont 13 Core, 12 bibliothèque du shell et 8 binaire natif. Aucun échec ou test ignoré. Voir finaltest.log |
| Même dossier, `cargo clippy --workspace --locked --features native-mvp --all-targets -- -D warnings`, `cargo clippy --locked --features native-qa --bin pdf-studio-local -- -D warnings`, `env -u TAURI_CONFIG cargo check --locked` | Les deux Clippy et la compilation du profil historique passent |
| Racine, `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs` | Bibliothèques contrôlées. GNU accepte 8 et 16, rejette 32 par E0080 comme attendu |
| `apps/web`, `npm run lint`, `npm run typecheck`, `npm run typecheck:e2e`, `npm run build`, `npm test -- --run --maxWorkers=2` | PASS, avertissement Vite sur la taille des chunks. 475 tests sur 85 fichiers, dont 20 du profil natif |
| `apps/web`, `PDF_CORE_QA_DIR=/workspace/data/output/MIG-MVP-003/core-YDKfbA ./node_modules/.bin/playwright test -c e2e/native/playwright.config.ts` | Chromium 1/1, DPR 2, octets issus des tests Rust, IPC simulée. Contrôle du changement d’onglet pendant sauvegarde et de l’annulation de fermeture |
| Racine, `npm --prefix apps/desktop run native:build` puis `npm --prefix apps/desktop run native:build -- --qa` | Profil et archives vérifiés pour les deux builds, `native-mvp-MeNjPf` et `native-qa-xIQXmV` dans `apps/desktop/build` |
| `$S/usr/bin/time -v timeout -k 5 60 $M/smoke /workspace/apps/desktop/build/native-qa-xIQXmV/pdf-studio-local` avec M égal à /workspace/.cache/m3 et S à son sysroot sys | WebView réelle, marqueur PASS étape 15 après destruction de fenêtre, sortie 0. Le lanceur local positionne le PATH et les chemins WebKit avant exécution. Sur poste équipé, `npm --prefix apps/desktop run native:qa` contrôle ce même marqueur |
| `bash .cache/m3/normal` puis pilotage xdotool du binaire normal avec Openbox et vrais dialogues GTK | Ouvertures pages, radio, workspace. Rotation de la page 2, déplacement en tête, ajout de QA GTK, annulation puis export, réouverture dans le 4e onglet. Confirmations annulées puis acceptées, fermeture 0. Captures locales dans `data/output/MIG-MVP-003/dialogs-KVz1Ek` |
| `ruff format` puis `ruff check experiments/migration-native/MIG-MVP-003` avec le Ruff du moteur historique, `python -B experiments/migration-native/MIG-MVP-003/generate.py` | Format et lint réussis, régénération des deux témoins synthétiques conforme aux SHA-256 attendus |
| PowerShell 7.4.19 GNU, `pwsh -NoLogo -NoProfile -File .cache/m3/checkps.ps1` | ParseFile réussi sur les deux scripts, propagation des codes de sortie contrôlée par /bin/true et /bin/false. Aucune exécution MSVC ici |

**Mesures ponctuelles.** Le passage final sous PRoot prend 55,22 s et atteint 179 100 Kio de RSS maximale rapportée par time, sans mesurer la somme des processus. Vitest tournait en parallèle. Le pilote mesure du clic à la fin de l’état occupé, avec attente initiale de 20 ms et sondage de 50 ms. Les trois premières ouvertures prennent 2 115, 991 et 979 ms. La réactivation prend 144 ms. Les deux publications prennent 181 et 173 ms. Le premier passage complet avant correction CSS prenait 43,63 s et 172 404 Kio. Les temps sont sensibles à la charge et proches du délai de 60 s dans ce conteneur. Aucune comparaison chiffrée équivalente n’existe pour les neuf étapes de la base. Aucun recul fonctionnel observé sur ce parcours. Les grands PDF et la consommation cumulée restent non qualifiés.

### Contrôles indépendants et référence historique

Depuis la racine, les chemins utilisés pour la passe finale sont les suivants. Les deux vérificateurs contrôlent chacun quatre empreintes de sources, avec GREF en commun, soit sept sources distinctes inchangées.

```bash
D=data/output/MIG-MVP-003/core-YDKfbA
T=data/output/MIG-MVP-002/desktop-MeWBIY
P=experiments/migration-native
for k in complex geometry pages
do
  python -B "$P/MIG-MVP-002/verify.py" --source "$k" "$D/$k.pdf"
done
python -B "$P/MIG-MVP-002/verify.py" --source complex "$T/copy.pdf"
python -B "$P/MIG-MVP-003/verify.py" "$D" --desktop "$T/edited/copy.pdf"
python -B "$P/MIG-MVP-003/visual.py" "$D"
qpdf --check data/output/MIG-MVP-003/dialogs-KVz1Ek/gtk.pdf
```

- **PASS QPDF et pypdf strict** sur les trois témoins historiques, les six copies de l’oracle MVP003 et les deux copies WebView. La copie WebView d’organisation a pour SHA-256 `efcc77e7e3cdf0b703be38b496c85c226a0b9947da04ccfb75f55837e6968134`. La copie éditée a pour SHA-256 `b08accf141929247f2055e92cd50eac2bc87336511afc41b7aa62f036ef84603`. Les comparaisons portent sur le contenu et les relations, une nouvelle sérialisation peut produire une empreinte différente.
- **PASS GTK** sur `gtk.pdf` de SHA-256 `dfb44cfb1710516388ebc738676ea5afa31728c51a301409e9dfe863148d2350`. Relecture supplémentaire par PdfReader strict avec assertions sur les trois pages, rotation 90°, GREF A2, dernier commentaire QA GTK, ALPHA, destination vers la deuxième page et auto-lien. Captures inspector.png, save.png, cancel.png, reopen.png, dirty-tab.png et dirty-global.png.
- **PASS Poppler** à 144 ppp sur CropBox. Les deux pages réordonnées sont identiques pixel par pixel à la source dont la rotation de référence est appliquée par pypdf avant rendu. Les neuf objets de la seconde page changent chacun 283 à 1 216 pixels dans leur rectangle. Seuls huit pixels des extrémités de deux traits dépassent, de 1 pixel à droite, avec écart maximal observé de 19/255. L’oracle limite cette frange à une colonne par trait et 20/255 par canal, exige l’égalité ailleurs et contrôle aussi `pdftotext -layout`. La tolérance de couleur dans pypdf est l’arrondi au canal 8 bits et celle d’opacité est inférieure à 0,0001.
- **Référence historique**, sans modification de son code. `uv sync --locked` dans `services/pdf-engine`, environnement isolé `$M/engine`. Les commandes ci-dessous ont donné respectivement **95**, **66**, **51** et **11** succès, avec des avertissements de dépréciation Python. Le premier groupe couvre les contrats et limites des fonctions portées. MIG-003 et MIG-005 vérifient le corpus et les contrats de référence. Les 11 scénarios Chromium utilisent les serveurs historiques. Ces résultats ne qualifient ni le desktop ni MIG-009.

```bash
M=/workspace/.cache/m3
(cd services/pdf-engine && "$M/engine/bin/python" -m pytest -q tests/test_{comments,export_organize,forms,native_text_edit,shape_export,text_markup_export,watermark_export}.py)
qa=data/output/MIG-003/mvp003-vyNtmz
PYTHONPATH=$PWD PYTHONDONTWRITEBYTECODE=1 "$M/engine/bin/python" -m pytest -q -p no:cacheprovider --basetemp "$qa/oracles" experiments/migration-native/MIG-003
(cd experiments/migration-native/MIG-005 && PYTHONPATH=$M/py:/workspace/services/pdf-engine "$M/engine/bin/python" -B -m pytest -q)
(cd apps/web && unset PYTHONPATH && ./node_modules/.bin/playwright test --project=chromium --workers=1 e2e/specs/{organize-pages,comments,pdf-forms,native-text-editing}.spec.ts)
```

Pour rejouer MIG-003, utiliser un nouveau répertoire QA dédié sous `data/output/MIG-003`. Les noms ci-dessus identifient cette exécution.

### Échecs rencontrés et corrections

1. Au départ, le contrôle du registre refusait le ticket non enregistré. Correction dans le commit de réservation. Rust, WebKitGTK et plusieurs outils manquaient dans l’environnement. Les premiers builds ont rencontré les en-têtes de clang, les fichiers pkg-config de libsoup/sysprof et la liaison D-Bus. Résolution dans le sysroot local. Le premier démarrage graphique avec EGL a expiré. Reprise avec chemins WebKit locaux et rendu logiciel. Le premier rendu Poppler nécessitait également la configuration locale des polices.
2. Cargo 1.100.1 plaçait des dépendances dans des dossiers séparés, d’où E0463 lors du test d’alignement. Le script extrait désormais les chemins des artefacts du build verrouillé. Les contrôles du wrapper, des archives et des échecs de compilation attendus sont conservés.
3. Les premiers contrôles TS refusaient deux API PDF.js indisponibles. L’éditeur utilise la tâche de chargement pour libérer le document et transforme les deux coins du rectangle. Le premier classement de GREF refusait un paramètre nul de XYZ. Le Core distingue désormais un paramètre nul à une position autorisée d’une cible absente.
4. Le premier lancement de MIG-003 a été arrêté par son contrôle des temporaires. Rejeu dans le dossier QA autorisé. L’environnement uv a également été relocalisé dans le workspace. Les protections d’origine sont restées actives.
5. Le premier oracle visuel tournait un bitmap déjà rendu et trouvait 1,400 % d’écart. La référence indépendante applique désormais la rotation au PDF, puis utilise la même grille Poppler. Les huit pixels d’anticrénelage décrits plus haut ont été localisés séparément. Le premier passage GTK montrait des champs trop bas. Une hauteur minimale et une assertion WebView ont été ajoutées, puis les builds, tests, deux parcours desktop et oracles ont été rejoués.
6. Le contrôle global `python -B scripts/check-doc-links.py` conserve une erreur préexistante dans `apps/desktop/src-tauri/vendor/mupdf-0.8.0/README.md` ligne 121. L’exemple `examples/shape_demo.rs` manque déjà à `4ca1ca2` selon git show et git ls-tree. Le vendor dont l’empreinte est verrouillée reste inchangé. Le contrôle final signale un lien cassé sur 1 367 et quatre exemptions de preuves locales.

### Recette Windows sur le PC du mainteneur

**Automatique — NOT_RUN. Manuel W1–W6 — NOT_RUN.** La session ne dispose ni de Windows x64 MSVC ni de WebView2. Les preuves Windows de MVP002 concernent une version antérieure. Prévoir 15 à 20 minutes de manipulation après compilation. Utiliser les [prérequis du guide Windows](QA_WINDOWS_MIG_MVP_002.md), notamment Developer PowerShell x64, C++ v143, SDK, Rust x86_64-pc-windows-msvc, LLVM x64, WebView2, Node 22, Git, QPDF et Python avec pypdf 6.14.2 pour les oracles.

```powershell
$env:LIBCLANG_PATH = 'C:\Program Files\LLVM\bin'
.\scripts\windows-mig-mvp-003.ps1
$qa = New-Item -ItemType Directory -Path ("data/output/MIG-MVP-003/manual-" + [Guid]::NewGuid().ToString('N'))
$qa.FullName
npm.cmd --prefix apps/desktop run native:dev
```

Le script réutilise le pilote MVP002 avec `-Mvp003`. Il conserve les contrôles de versions, profil, alignements (8 admis, 16 et 32 rejetés sous MSVC), archives, dumpbin, SHA-256 et codes de sortie. Il exécute les tests Rust, les tests Vitest natifs, le typecheck E2E, WebView2 étape 15 puis les oracles QPDF/pypdf. Relever le SHA Git et le résultat dans `data/output/MIG-MVP-003/windows-<UTC>/smoke.txt`. Les copies WebView restent dans le sous-dossier `desktop-*` de MVP002 indiqué par le script. En cas d’échec, conserver le journal local et la première erreur. Le contrôle Poppler optionnel séparé demande Pillow et les outils Poppler du guide de développement.

| Cas | Manipulation et critère de succès | État |
|---|---|---|
| W1 | Ouvrir par le dialogue `experiments/migration-native/MIG-MVP-002/fixtures/pages.pdf`, puis `workspace.pdf` et `radio.pdf` de `experiments/migration-native/MIG-MVP-003/fixtures`. Choisir 50, 100 et 150 %, changer de page et d’onglet, rouvrir le même chemin. Trois onglets, états propres, sans modification | NOT_RUN |
| W2 | Tourner B dans pages, déplacer une plage par Maj+clic. Dans radio, Modifier puis champ plan, choisir B et appliquer. Annuler et rétablir séparément. Annuler la fermeture de l’onglet modifié. Vérifier les deux indicateurs et l’autre historique | NOT_RUN |
| W3 | Dans workspace, tourner la page 2 de 90°, la déplacer en tête, supprimer la troisième page libre. La suppression des pages de destination ou de formulaire et la duplication restent bloquées. Vérifier ALPHA, le dessin, les liens et la page paysage | NOT_RUN |
| W4 | Sur la page tournée, créer et appliquer un commentaire, le déplacer et modifier sa couleur. Ajouter rectangle, surlignage, dessin, signature visuelle et filigrane. Sélectionner le champ code et appliquer BRAVO, puis le texte GREF A2 et appliquer EDIT 2. Essayer une valeur trop longue, contrôler le refus, undo et redo. Essayer thème sombre et Escape dans le sélecteur | NOT_RUN |
| W5 | Annuler l’export puis écrire `$qa\copie.pdf` avec un nom neuf. Rouvrir dans l’application et dans un lecteur indépendant. Vérifier ordre, rotations, objets, lien interne, texte et formulaire. Contrôler les sources et QPDF avec les commandes ci-dessous. Ne pas suivre l’URI externe de test | NOT_RUN |
| W6 | Fermer un onglet modifié, annuler puis confirmer. Vérifier l’autre onglet. Tester la fermeture globale avec deux documents modifiés, relancer sans reprise automatique. `experiments/migration-native/MIG-003/fixtures/signature-placeholder.pdf` doit interdire l’édition et `apps/web/e2e/fixtures/password-protected.pdf` doit être refusé | NOT_RUN |

Après fermeture, depuis le même terminal, ou dans un second terminal avec le même chemin QA, contrôler les témoins et la copie manuelle.

```powershell
python -B experiments/migration-native/MIG-MVP-002/verify.py
python -B experiments/migration-native/MIG-MVP-003/verify.py
qpdf --check (Join-Path $qa.FullName 'copie.pdf')
Get-FileHash (Join-Path $qa.FullName 'copie.pdf') -Algorithm SHA256
```

Ne consigner que des résultats sur témoins synthétiques. Le paquet autonome, l’installation sur poste vierge, l’édition générale de documents complexes et la diffusion publique restent hors validation.

### Livraison et contrôles Git

Documents mis à jour dans la mission — matrice FEATURE_PARITY, contrat NATIVE_API, guide DEVELOPMENT, registre et contrôleur migration, TECHNICAL_DEBT, journal MVP_STATUS, complément au ticket MVP002 et présent rapport. Le cahier initial reste inchangé.

| Commit local | Objet |
|---|---|
| `1279cfe99f90c87a4bea3c875c1ae7b6a8b0974c` | docs(migration): enregistrer le mandat transversal MIG-MVP-003 |
| `f5e41a7346dfcced241f8a46b9ee40b7dd14a3a0` | feat(native): isoler les onglets et valider chaque révision avant export |
| `63dfd0555d4a8de891a9d8f90ba4235f267de654` | feat(core): préserver les relations qualifiées et organiser les occurrences de pages |
| `c62d77a12af209802e8a1c5bcce7ad6547b1d857` | feat(editor): éditer les objets, champs et textes simples sur les copies natives |
| `bc45d808571857796b8e504d5db5002beea48932` | test(native): qualifier les copies du Core et le parcours multi-onglets Tauri |

Contrôles du dossier migration réussis avec `python -B docs/migration-native/check.py` (71 tickets, 104 arêtes, 1 006 liens locaux), `python -B -m unittest discover -s docs/migration-native -p 'test_session.py'` (6/6) et `sha256sum --quiet -c docs/migration-native/fixtures.sha256`. Les tickets MVP002 et MVP003 ont été comparés octet par octet à leurs versions de départ pour confirmer que les ajouts suivent le texte initial.

Dernier commit documentaire `docs(migration): consigner les preuves et limites de MIG-MVP-003`, HEAD communiqué séparément conformément au §22. Les résultats techniques portent sur les fichiers du commit `bc45d80`. Revue proposée au mainteneur. Contrôles de périmètre, statut, diff et index par chemins, un seul worktree, aucune modification de main ni de la branche d’intégration, aucun push. Les sorties QA, profils et caches restent locaux et ignorés.

## Complément du 22 décembre 2026

Le mainteneur a refusé la recette de MIG-MVP-003. **PARTIAL, recette initiale FAIL**.
L’inspecteur spécifique et les refus globaux d’édition sur ses PDF rendaient la
comparaison impraticable. Les réussites techniques Linux du 21 décembre restent
acquises sur leurs témoins. Le [correctif et sa campagne](MIG-MVP-003-REWORK-001_PARITE_INTERFACE_ET_COMPATIBILITE_PDF.md#exécution-du-22-décembre-2026)
reprennent l’interface commune et les capacités par opération. Windows et la nouvelle
recette personnelle R1–R6 sont NOT_RUN. Aucune clôture ni redistribution.

## Complément du 24 décembre 2026

Retour mainteneur sur REWORK-001 sous WSL, **22/23**. R1, R2, R3, R5, R6 et trois
points de R4 cochés. Le refus local reste à confirmer. Sous Windows, WebView2 a atteint
l’étape 15 puis l’oracle a échoué sur la note translatée de 0,75 pt. Recette manuelle
Windows NOT_RUN. Le [correctif ciblé](MIG-MVP-003-REWORK-002_STABILISATION_GEOMETRIE_TEXTE_FORMULAIRES.md#exécution-du-24-décembre-2026) traite aussi la confusion texte/note,
le cadre et les erreurs de taille, ainsi que le verrouillage radio après export.
Résultats Linux séparés de la recette mainteneur. **PARTIAL**, sans clôture de MIG-MVP-003.
