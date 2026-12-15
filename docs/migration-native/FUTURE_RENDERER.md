# Chantier distinct après validation du backend

Aucune dépendance vers ce chantier dans le graphe backend. Aucun développement d’afficheur, port UI ou WASM autorisé par ARCH-001. Un nouveau mandat, avec preuve d’un problème mesuré, est nécessaire.

## Conserver aujourd’hui

Maintenir PDF.js et son worker patché, l’identité de chaque occurrence source, les boîtes et matrices PDF natives, les quads et coordonnées sans zoom, les snapshots, révisions et annulations. Garder les textes Unicode et leurs mappings d’offsets, métadonnées des liens, formulaires, annotations, visibilité par couche et état de sélection indépendants des pixels. Conserver les cas de rendu et de présentation avec DPR, cadrage, zoom, temps à première frame, mémoire et accès clavier. Éviter de lier le Core à un canvas ou à une boucle de rendu.

## Études ultérieures conditionnelles

1. Profiler les documents lents et comparer d’abord aux deux buffers et à la virtualisation présents. Même corpus et mêmes plateformes. Mesurer raster, passage worker vers WebView, composition et affichage réel séparément. Arrêter si fidélité, latence, accessibilité ou maintenance régressent sans bénéfice validé.
2. Tester une page fixe avec MuPDF sur worker isolé, puis calque texte accessible, sélection exacte, recherche et surbrillance, copie, RTL, ligatures et biffage par glyphes. Vérifier signets, URI, annotations et widgets interactifs sans double rendu, puis impression et plein écran.
3. Étudier tuiles avec chevauchement de contours et niveaux de zoom. Clé de cache par empreinte/révision, occurrence, boîte, rotation, niveau, tuile, DPR, couleurs et politique d’annotations. Budget en octets, éviction LRU hors éléments visibles, invalidation immédiate à l’édition, fermeture ou révocation de session. Pas de cache persistant de texte déchiffré.
4. Prioriser pages visibles puis marge ajustée à la vitesse. Tester abandon des résultats obsolètes, rendu progressif sans flash et synchronisation des overlays. Parallélisme uniquement sur données immuables approuvées, contextes séparés et pas de document mutable partagé.
5. GPU uniquement après preuve qu’un stade précis domine et qu’une voie accélérée compatible existe. Mesurer coût des transferts et textures, mémoire, énergie, précision et stabilité des pilotes sur machines réelles. Prévoir voie CPU et perte de contexte. Abandonner l’option en l’absence de bénéfice de bout en bout.

Comparer à [la stratégie QA](TEST_STRATEGY.md), aux [mesures](BENCHMARKS.md) et à [l’étude API](NATIVE_API.md). Revoir les licences et coûts des nouveaux composants. Seule une décision indépendante pourra ouvrir des tickets d’implémentation.
