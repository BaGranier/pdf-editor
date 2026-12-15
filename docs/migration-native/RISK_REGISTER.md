# Risques à suivre à chaque revue

Rôles à assigner, aucune personne engagée. C = critique, E = élevé, M = moyen. Les niveaux sont des estimations de gravité, pas des probabilités mesurées. Le [registre](TICKET_REGISTRY.md) porte l’état et le journal du ticket apporte la preuve de levée. Un déclencheur constaté suspend au moins la capacité et la porte indiquées.

| ID | Niveau et déclencheur | Conséquence | Prévention, preuve ou restauration | Rôle et porte |
|---|---|---|---|---|
| R01 | C, licence, feature ou archive de provenance inconnue | intégration ou distribution non autorisée | suspendre le composant, inventorier ou proposer une autre voie | responsable licences MIG-001, MIG-704, G00/G07 |
| R02 | C, authentification réduite à bool ou droits inconnus | autorisation excessive | preuve owner C, refus par défaut et tests d’interdiction | sécurité MIG-008, MIG-101 G01 |
| R03 | C, longjmp, erreur de fermeture, double libération ou ABI mixte | crash ou sortie tronquée | shim, destruction instrumentée, arrêt worker, aucune promotion | référent FFI MIG-006, MIG-008, MIG-603 G00/G06 |
| R04 | C, confusion de page, crop ou origine | zone sensible incorrecte | témoins quatre rotations et doublons, bloquer si ambigu | géométrie MIG-102, MIG-402, MIG-405 G04 |
| R05 | C, résidu, ancien flux ou résultat sans reçu | divulgation irréversible | suspendre, reconstruire et contrôler indépendamment jusque sur disque | reviewer intégrité MIG-406, MIG-409 G04 |
| R06 | C, alias ou crash après rename | perte source ou double écriture | conflit explicite, relecture et restauration sur copie, jamais de rejeu | shell MIG-107, MIG-603 G01/G06 |
| R07 | C, sessionOnly persistée, jeton ou contenu en logs | fuite locale | séparer les caches, inspecter traces après crash et fermeture | sécurité MIG-101, MIG-602, MIG-603 G06 |
| R08 | E, copies IPC et décodage non bornés | gel, mémoire excessive, déni de service | taille et pression mesurées, arrêt contrôlé et profils 25/50 Mio | performance MIG-002, MIG-007, MIG-601 G00/G06 |
| R09 | E, divergence des snapshots ou de l’ordre | perte d’édition, rendu double | cas de sauvegarde concurrente, fermeture et réouverture | frontend MIG-011, MIG-109, MIG-209 G02 |
| R10 | E, PDF.js ou couche inert différente après swap | H1–H4, présentation trompeuse | captures multi-source et par frame, suivi distinct des anomalies | QA UI MIG-004, MIG-016, MIG-409 G04 |
| R11 | E, greffe partielle, signets, flags ou widgets perdus | PDF apparemment correct mais inutilisable | contrôler le catalogue, objets hérités et deux lecteurs | domaine PDF MIG-103, MIG-104, MIG-303, MIG-304 G03 |
| R12 | C, signatures invalidées sans information | fausse confiance | test ByteRange externe, politique de refus et avertissement | produit MIG-100, MIG-204 G02 |
| R13 | E, polices ou segmentation différentes | texte erroné ou voisin altéré | empreinte, mapping et bbox, suspendre les spans incertains | texte MIG-203, MIG-403, MIG-404 G04 |
| R14 | C, modèle OCR ou deskew indisponible | fonction perdue, index incomplet | langues hachées, indicateur de couverture, arbitrage produit | OCR MIG-017, MIG-401, MIG-501 G00/G05 |
| R15 | C, writer DOCX non comparable ou fermeture silencieuse | perte de texte éditable | comparer structure, sections et rendu, OOXML spécialisé si nécessaire | conversion MIG-018, MIG-506 G05 |
| R16 | E, dépendance au PATH, WebView ou bibliothèque non livrée | démarrage hors ligne impossible | installation sur machines propres sans toolchain, tracer imports | distribution MIG-015, MIG-701, MIG-702, MIG-703 G07 |
| R17 | C, runner manquant ou référence invalide | parité non démontrée | bloquer, réserver machine réelle, distinguer profils et dérogations | QA MIG-002, MIG-014, MIG-902 G00/G09 |
| R18 | C, fallback implicite ou processus survivant | opération dupliquée ou fuite temporaire | génération, annulation et kill de l’arbre avec contrôle de bail | runtime MIG-012, MIG-603 G06 |
| R19 | E, dérive de main, deux contrats ou verrous concurrents | fusion incohérente | réserver, recalculer la fermeture et faire approuver la réconciliation | intégrateur MIG-005, MIG-019, MIG-909, chaque lot |
| R20 | C, retrait précoce ou Python transitif | fonction sans secours ou produit hors cible | sept verrous, répétition, analyse binaire après nettoyage | mainteneur et intégrateur MIG-801, MIG-809 G08 |
| R21 | E, xref image partagé ou profil non contrôlé | texte ou image dégradés | référence de compression, contrôles vectoriels et couleurs | images MIG-108, MIG-109 G01 |
| R22 | E, worker avec droits excessifs ou flux non borné | atteinte aux fichiers, panne de session | aucun chemin libre, capacités minimales, contrôle des descripteurs et de la CSP | shell MIG-012, MIG-603, MIG-802 G06/G08 |
