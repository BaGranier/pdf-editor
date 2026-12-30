# Corpus synthétique QA-CORPUS-001

Les six PDF couvrent les trois profils génériques du [mandat](../../../docs/migration-native/tickets/QA-CORPUS-001.md). Les documents ont été construits de zéro à partir du mandat public. La disponibilité, l’intégrité et la représentativité des références privées restent à qualifier. Les contrôles portent sur le corpus et les oracles utilisés pour le relire.

| Profil | Témoin | Caractéristiques |
|---|---|---|
| C01-SYN | [Rapport de navigation](fixtures/report-navigation.pdf) | Huit pages, signets hiérarchisés, arbre de destinations à trois niveaux, liens directs, nommés et URL factice, labels, note et carré avec apparences, index visuels, image partagée, colonnes, Noto Sans CID Unicode, CropBox décalée et rotation 90° en page 4. |
| C02-SYN | [Diapositives](fixtures/slide-overlays.pdf) | Quatre pages 16:9, fond raster partagé, détail raster de dimensions distinctes par page, Form XObject partagé, textes natifs en trois styles et détails vectoriels. |
| C02-MISSING-OUTLINE | [Diapositives avec anomalie](fixtures/slide-missing-outline.pdf) | Le catalogue pointe vers un objet /Outlines absent. Le contenu des pages est celui du témoin sain. |
| C03-SCAN | [Scan raster seul](fixtures/scan-raster-only.pdf) | Trois pages à 300 DPI, dont une rotation PDF 90° et une page à contraste réduit avec inclinaison de 1,5° et rectangle vectoriel. |
| C03-LAYER | [Scan avec couche invisible](fixtures/scan-invisible-text.pdf) | Mêmes rasters et même rectangle. Couche de référence synthétique en mode `3 Tr`, rotation et inclinaison incluses. |
| C03-HYBRID | [Document hybride](fixtures/scan-hybrid.pdf) | Page numérique, scan seul tourné, scan dégradé avec couche préexistante et rectangle. |

Le [manifeste](manifest.json) fixe les versions, tailles, SHA-256, chemins, licences et identités. Les [attendus](expectations.json) fixent les géométries, relations, sondes de rendu, textes et scénarios. Ils sont relus séparément du mécanisme qui écrit les objets PDF. La réutilisation ciblée du [sérialiseur MIG-003](../MIG-003/generate.py) conserve les conventions historiques. Les glyphes non reproduits dans C01 incluent Type 3, déjà dans [MIG-003](../MIG-003/README.md). Pour AcroForm, utiliser [pdf-acroform](../../../apps/web/e2e/fixtures/pdf-acroform.pdf) et les cas GREF. Pour les PDF balisés, consulter les observations structurelles de [MIG-MVP-004](../MIG-MVP-004/corpus.jsonl). Les seuls fichiers de police consultés par le générateur sont les fontes suivies [Noto Sans sous OFL](../../../apps/web/public/fonts/LICENSE-OFL-1.1.txt) et [Liberation Mono sous OFL](../../../apps/web/public/fonts/LICENSE-LIBERATION.txt). Noto Sans est incorporée sans modification et Liberation Mono sert à rasteriser le texte.

## Rejouer depuis la racine

Le banc attend CPython 3.12.16, Pillow 11.3.0, pypdf 6.14.2, QPDF 11.3.0 et Poppler 22.12.0. Les tests emploient pytest 8.3.4. Les outils sont locaux à la QA. Installer les paquets Python dans un environnement propre au ticket, depuis un cache de roues préapprovisionné pour une reprise hors ligne. Une fois les dépendances disponibles, la régénération ne télécharge rien. Sur une nouvelle machine, la provenance des paquets et l’équivalence d’octets doivent être revérifiées.

Dans ce checkout, les lecteurs Debian 12 ont été extraits sous `.cache/QA-CORPUS-001/dev/apt/root`. Le dossier temporaires, le venv et une configuration Fontconfig locale avec les fontes Liberation de Debian sont dans le même cache ignoré. Pour réutiliser cette installation, exécuter les commandes suivantes. Pour une installation système de versions équivalentes, utiliser le Python de son venv et les exécutables QPDF/Poppler déjà configurés sur son `PATH`.

```bash
suite=experiments/migration-native/QA-CORPUS-001
qa="$PWD/.cache/QA-CORPUS-001/dev"
export PATH="$qa/apt/root/usr/bin:$PATH"
export LD_LIBRARY_PATH="$qa/apt/root/usr/lib/x86_64-linux-gnu"
export FONTCONFIG_FILE="$qa/fonts.conf"
export TMPDIR="$qa/tmp" LC_ALL=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
py="$qa/venv/bin/python"
mkdir -p data/output/QA-CORPUS-001
run=$(mktemp -d data/output/QA-CORPUS-001/rejeu.XXXXXX)
"$py" -B "$suite/generate.py" "$run/generated"
"$py" -B "$suite/oracle.py" suite --directory "$run/generated"
"$py" -B -m pytest -q -p no:cacheprovider --basetemp "$run/tests" "$suite"
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python3 -B docs/migration-native/check.py
python3 -B scripts/check-doc-links.py
```

La commande `suite` vérifie les empreintes des six entrées avant/après, les attendus et les neuf paires d’images rendues. Les tests régénèrent deux fois, avec comparaison aux SHA publics, et construisent des négatifs dans leur répertoire temporaire dédié. QPDF et Poppler exécutés ici proviennent des dépôts signés Debian Bookworm et Bookworm Security. Versions de paquets QPDF `11.3.0-1+deb12u1`, Poppler `22.12.0-2+deb12u3`, Liberation `1:1.07.4-11`, Fontconfig `2.14.1-4`. Les paquets Python proviennent de PyPI. Les binaires d’outillage et les sorties locales restent dans des répertoires ignorés selon la [politique de conservation](../../../docs/artifact-retention.md).

## Vérifier une copie future

```bash
"$py" -B "$suite/oracle.py" check C01-SYN
"$py" -B "$suite/oracle.py" check C01-MOVE-RANGE "$run/copie-deplacee.pdf" \
  --source "$suite/fixtures/report-navigation.pdf" --source-sha256 "$source_sha" \
  --visual-reference "$suite/fixtures/report-navigation.pdf"
"$py" -B "$suite/oracle.py" check C02-SYN "$run/copie-diapos.pdf" \
  --visual-reference "$suite/fixtures/slide-overlays.pdf"
```

Pour toute copie passée en argument, `check` exige un choix explicite. Avec `--visual-reference`, il compare le rendu de chaque page candidate à un PDF de référence distinct et renvoie `visual: RÉFÉRENCE_IDENTIQUE` si la comparaison passe. Une différence de pixels donne le code 1. Sans référence ni choix de mode, la commande s’arrête au code 2, avant de rendre un verdict.

Le mode `--profile-only` vérifie les attendus du profil, dont les sondes visuelles déclarées, et renvoie `visual: PROFIL_SEUL`. C’est le mode par défaut lorsque `check` ouvre la fixture intégrée sans chemin fourni. Le champ `structure` porte le résultat structurel, y compris `SAIN` dans le mode profil. Seule la comparaison avec une référence couvre les modifications visuelles situées hors des sondes.

Capturer `source_sha` avec `sha256sum` avant l’opération et le transmettre au check. Utiliser `--expectations CHEMIN` avant la sous-commande pour transmettre des attendus propres à une campagne. Les clés `profiles` et `pages` relient identités, occurrences, labels, destinations résolues, annotations et pixels. La destination cible désigne le numéro d’occurrence dans la sortie, à partir de 1. Pour le rendu, l’oracle compare par défaut deux documents de même longueur, page à page. Si l’ordre ou le nombre de pages change, `visual_reference_pages` fixe dans le profil le numéro de page de référence pour chaque page candidate. `C01-MOVE-RANGE` compare par exemple les pages 1 et 2 de la copie aux pages 3 et 4 du rapport d’origine.

QPDF doit retourner 0 pour un profil sain. pypdf rouvre ensuite le document en mode strict et résout les relations attendues. Pour C02-MISSING-OUTLINE, QPDF 11.3.0 retourne 0 sur l’anomalie choisie. pypdf 6.14.2 ouvre le conteneur mais signale la référence absente quand le check tente de résoudre /Outlines. En mode tolérant, pypdf lit l’arbre de quatre pages. Poppler extrait les quatre identités et rend les quatre pages à l’identique. Le verdict `NÉGATIF_DÉTECTÉ` identifie le défaut diagnostiqué. Le verdict `SAIN` appliqué à ce fichier échoue. La politique de refus ou de réparation du produit reste à instruire.

Les sondes Poppler s’expriment en points sur l’affichage après CropBox et rotation, origine supérieure gauche, avec rasterisation à 144 DPI. Les couleurs sondées sont à l’intérieur des aplats, avec une tolérance de deux niveaux par canal pour l’arrondi. La comparaison de pages avant/après couche invisible exige les mêmes dimensions et les mêmes pixels avec le même moteur et les mêmes fontes. Cette comparaison inclut le rectangle vectoriel commun. Les zones de texte sont des enveloppes en points tenant compte des ascendantes, descendantes et de la rotation. Les zones `ground_truth_pdf_zones` de C03 sont en espace utilisateur PDF avant rotation, origine inférieure gauche. Les valeurs sont établies pour ces fixtures. Un nouvel export avec réencodage, changement de ressources ou changement de moteur appelle une attente et des seuils propres à son contrat. Les passes de structure contrôlent le sous-ensemble décrit ici, dont l’inspection directe des ressources de page et la peinture dans les Form XObjects.

## Vérité terrain OCR et biffage

La sous-commande `ocr` lit le texte reconnu et le compare à la transcription de l’identité indiquée. Elle fournit les comptes Levenshtein, le CER sur les caractères avec espaces et le WER sur les mots. La normalisation applique NFC, la casse Unicode, l’unification des tirets et des espaces. Elle conserve les accents, chiffres et signes de ponctuation. Une omission, substitution ou insertion contribue à la distance. Aucun seuil produit n’est appliqué.

```bash
pdftotext -f 1 -l 1 "$suite/fixtures/scan-invisible-text.pdf" "$run/texte-c03.txt"
"$py" -B "$suite/oracle.py" ocr C03-P01 "$run/texte-c03.txt"
```

Le mot factice `ALPHA-QA-7421` est dessiné dans le raster C03-P01 et présent dans la couche synthétique de C03-LAYER. `Nearby sample remains.` est hors de sa zone. La disparition d’un résultat d’extraction constitue un contrôle parmi les canaux du protocole [EXP](../../../docs/migration-native/TEST_STRATEGY.md#exp--preuve-dexpurgation). Le contrôle d’irréversibilité du biffage relève de REDACT-001. La rotation C03-P02 utilise le dictionnaire `/Rotate`. L’inclinaison C03-P03 est portée par les pixels et par la matrice de la couche de référence.

## Scénarios de réutilisation

Dans les plans ci-dessous, P01 à P08 désignent les identités C01. Les liens source P01 et P03 visent P06, et le lien P02 vise P05. Chaque future campagne vérifie aussi le hash des sources, les géométries, les contenus et l’apparence des occurrences conservées. Les décisions proposées sont des paramètres documentés à arrêter avant une qualification produit.

| Scénario | Ordre et invariants proposés | Décision ou couverture future |
|---|---|---|
| PAGES-001 · déplacement d’une plage | P03, P04, P01, P02, P05, P06, P07, P08. Les relations continuent à viser les mêmes identités et les labels suivent leur occurrence. | `C01-MOVE-RANGE` inclut les occurrences et les cibles explicites. Le test construit une copie de banc. Rejouer annulation, historique et publication sur candidat produit. |
| PAGES-002 · supprimer P04 | P01, P02, P03, P05, P06, P07, P08. Les deux cibles P05/P06 restent résolues. | Préservation ou reconstruction des labels sur sortie à arrêter. |
| PAGES-002 · supprimer P05 | P01, P02, P03, P04, P06, P07, P08. Aucun lien conservé ne peut être silencieusement redirigé vers une autre identité. | Définir devenir de la destination `eta-target` et du lien P02, ou refus avant mutation. |
| PAGES-002 · dupliquer P03 | P01, P02, P03, P03, P04, P05, P06, P07, P08. Les deux occurrences gardent la géométrie et les contenus. | Établir la politique des signets, annotations, labels et cibles par occurrence. |
| PAGES-002 · extraire P02, P05 | P02, P05 dans la copie. Si le catalogue de copie garde le lien de P02, il vise le P05 copié. | Signets, liens orphelins et reproduction des labels selon le contrat d’extraction. |
| PAGES-002 · importer P07 avant C02-P02 | C02-P01, P07, C02-P02, C02-P03, C02-P04. Le carré reste associé à l’occurrence P07 et sa boîte est relue. | Fixer préservation des AP et politique de noms et labels à la greffe. |
| PAGES-002 · fusionner C01 avec C02 | P01 à P08, puis C02-P01 à C02-P04. Si le lien de C02 est conservé, son signet vise la première occurrence C02. | Qualifier fusion des catalogues, conflits et refus de la variante C02 invalide. |
| TEXT-001 | C01-P04 pour CropBox/rotation, C01 pour CID Unicode et C02 pour texte natif au-dessus d’images. | Géométrie et texte voisin après édition, cas de débordement et de glyphes non supportés. |
| OCR-001 | C03-SCAN, C03-LAYER, C03-HYBRID et C02 pour les pages numériques à grand fond raster. | Qualifier OCR natif, profils pages, modèles, erreurs, seuils et réouverture. |
| REDACT-001 | C03-P01, secret et texte voisin avec zones distinctes, puis C01 pour les relations de navigation. | Appliquer tous les canaux EXP après export et réouverture. |
| EXPORT | Relire une copie C01 et C02, contrôler l’équivalence visuelle et le catalogue passif, comparer la source avant/après. | Fixer par format les contenus conservés et les conditions du refus. |

## Recette mainteneur sans compilation

1. Ouvrir les trois profils dans un lecteur distinct. Sur C01, vérifier le signet imbriqué `Calculation`, le lien interne P02 → P05, les labels et la note. Laisser le lien externe factice inactif.
2. Sur C02, sélectionner un fragment de texte par-dessus le fond et vérifier les éléments graphiques. Ouvrir les deux variantes C03 et comparer le rendu, puis rechercher `ALPHA-QA-7421` dans la version avec couche.
3. Depuis la racine et avec l’environnement ci-dessus, lancer `"$py" -B "$suite/oracle.py" check C02-SYN` pour voir `SAIN`, `PROFIL_SEUL` et le code 0. Lancer `"$py" -B "$suite/oracle.py" check C02-SYN "$suite/fixtures/slide-missing-outline.pdf" --profile-only` pour voir `FAIL` et le code 1. Lancer `"$py" -B "$suite/oracle.py" check C02-MISSING-OUTLINE` pour voir le verdict diagnostique.
4. Vérifier le manifeste public et le périmètre Git. Évaluer les références privées dans leur emplacement contrôlé selon la [procédure](../../../docs/agent.md#private-pdf-corpus-by-controlled-local-copy), puis consigner la portée et les réserves dans le ticket.
