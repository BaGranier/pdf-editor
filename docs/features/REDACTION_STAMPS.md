# Biffage sécurisé et tampons

## Inspection et architecture

Les objets d’édition sont persistés avec le document. Les zones groupées partagent
une étape d’annulation et de rétablissement. Le viewport PDF.js convertit les
coordonnées écran en points PDF, indépendamment du zoom et de la rotation.

## Biffage

« Biffer » permet de tracer une zone, de sélectionner du texte ou de rechercher
des occurrences. Les zones validées s’affichent en noir. La suppression du contenu
intervient lors de la génération du PDF. Sur Desktop, les trois commandes de
sauvegarde demandent une destination distincte lorsque le document est biffé.

Dès qu’une zone validée concerne une page du plan, le moteur produit un
**PDF sécurisé aplati**. Le profil Qualité maximale produit des images sans
perte à 200 DPI. Équilibré rend à 180 DPI et Taille réduite à 100 DPI. Ces
deux profils peuvent choisir JPEG 85 ou 65 respectivement lorsque le flux
JPEG est plus petit que le flux sans perte. La compression reçoit uniquement
les pixels déjà expurgés. Enregistrer, Enregistrer sous et Exporter utilisent
le même moteur. Un document sans zone validée conserve le parcours
PDF standard. Le prévisualiseur affiche les zones avant l’export et le rendu
peut être annulé pendant sa préparation.

Le moteur compose d’abord les pages et les éditions visibles. La recherche de
biffage utilise les coordonnées des glyphes plutôt que le texte de remplacement
des PDF balisés. Pour chaque page composée, le moteur remplace les échantillons
RGB de la zone par du noir opaque. Il arrondit les limites vers l’extérieur
et ajoute un pixel de marge quand la page le permet. Il construit un PDF neuf
avec ces images uniquement et conserve l’ordre, les dimensions affichées et la
rotation. Les annotations visibles peuvent rester dans l’image. Leur contenu
interactif, les formulaires, la couche de texte/OCR, les liens, les calques, les
balises, les pièces jointes et les métadonnées source disparaissent du PDF
livré. Un OCR externe peut lire le contenu encore visible.

Le moteur rouvre la copie, compare l’empreinte des images décodées à celle de l’encodage
des pixels expurgés, et contrôle le catalogue, les ressources et les flux de pages avant
d’envoyer la réponse. Sur Desktop, l’application compare aussi les octets relus
sur disque à la copie vérifiée par le moteur. En cas d’échec, la copie n’est pas
présentée comme enregistrée. Conservez l’original à part.

Les PDF réparés, chiffrés ou à formulaire dynamique XFA sont refusés. Les
calques avec configuration vérifiable sont rendus selon leur état source dans
un plan conservant l’ordre d’origine. Une configuration de calques inconnue
ou une réorganisation de ces calques déclenche un refus. Le garde-fou de
qualification vectorielle reste actif sur le parcours historique de résolution
des occurrences. La copie aplatie n’installe aucun objet de la source.

### Budgets et vérification

Le moteur rend une page à la fois, avec un plafond de 24 mégapixels par page
et 1,5 gigapixel cumulé. La requête de rendu sécurisée est limitée à 160 Mio
de sources et d’images. Les images comprimées sont limitées à 100 Mio dans la
copie. L’export refuse un dépassement ou un rendu impossible à vérifier.

Les tests génèrent des PDF synthétiques avec texte, scan/OCR, rotations, CropBox,
annotations, calques et texte alternatif. Ils rouvrent le PDF produit et
inspectent les pixels extraits, le texte, les objets, les flux et les anciennes
révisions. Les zones hors biffage sont comparées au rendu de la source.

## Tampons

Galerie française : APPROUVÉ, REFUSÉ, BROUILLON, CONFIDENTIEL, COPIE, REÇU.
Choisir un libellé personnalisé et éventuellement une date UTC, figée à l'insertion,
puis cliquer sur la page. L'inspecteur permet de modifier le texte, la police standard
(Helvetica, Times, Courier, avec repli écran explicite), la taille, l'alignement,
la couleur, le cadre, l'opacité et la rotation. Déplacement et dimensions utilisent
les poignées existantes ; les propriétés continues partagent une entrée d'historique.
Le texte est limité à 200 caractères Latin-1 imprimables (sans € ni Œ) et aux lignes
explicites : aucun retour automatique à la ligne. Si le texte dépasse le cadre,
l'export est refusé avec une invitation à agrandir le cadre ou réduire la police.
Le contenu tourné est ajusté proportionnellement à l'intérieur du rectangle PDF.
Les métriques des polices écran de repli peuvent différer légèrement du PDF standard.

PNG transparent et JPEG locaux sont acceptés, avec contrôle du MIME réel/dimensions
avant décodage et validation backend. Budget existant : 32 Mio compressés par image,
40 Mpx, 20 000 pixels par axe ; budgets de session 512 Mio RGBA et 192 Mio encodés.
Le bouton image place le tampon sur la page active ; on peut ensuite le déplacer.
SVG et ressources réseau ne sont pas acceptés. Les images utilisent le même store
IndexedDB que les images/signatures existantes ; références conservées pendant
undo/redo et nettoyage des ressources orphelines lors des sauvegardes/suppressions.
Pas de nouveau format de base ni de migration des anciens documents nécessaire.

Les objets du document survivent au rechargement. Une bibliothèque personnalisée
globale entre documents reste une amélioration ultérieure (les objets peuvent être
copiés/collés dans la session). Les tampons exportés sont du contenu de page
imprimable : texte vectoriel ou bitmap embarqué, sans annotation masquable. Ils
restent éditables dans le travail original, mais la copie rouverte n'importe pas
ces marquages comme objets de tampon éditables. Un tampon n'est ni une signature
électronique ni une certification. Les PDF avec signatures/champs de signature
sont refusés lors d'un export avec tampon pour éviter toute invalidation silencieuse.

La protection desktop du biffage demande explicitement à Rust de refuser une
nouvelle destination correspondant à un PDF déjà enregistré dans son registre de
sources/destinations, y compris les alias résolus par canonicalisation.

## Évolution : palette et taille automatique des nouveaux tampons

Les nouveaux tampons texte utilisent un style versionné : texte et bordure liés
à la couleur principale, fond de même teinte à 10 %, opacités individuelles et
globale, option Aucun fond et couleurs déliables dans Style avancé. L'alpha global
multiplie une seule fois les alpha des primitives. Aucun recoloriage des images.
Les anciens objets sans `layoutVersion` gardent le rendu historique ; le bouton
« Adopter le style harmonisé et la taille automatique » est une conversion explicite.

La taille automatique utilise les avances et les boîtes d'encre de chaque glyphe,
les lignes explicites, les deux dimensions, la bordure et les marges. Le texte est
centré visuellement avant rotation ; les glyphes ne sont pas étirés. Le mode manuel
signale les débordements et l'export les refuse. Les très petits cadres peuvent
produire une police inférieure à 6 points en mode automatique, sans découpe cachée.

Le style nouveau emploie les polices existantes Noto Sans, Liberation Serif et
Liberation Mono (respectivement sous les choix Helvetica, Times, Courier).
Le viewer charge les mêmes fichiers que le backend. Les métriques frontend sont
générées par `scripts/generate-stamp-metrics.py` depuis ces fichiers ; un test
compare chaque métrique aux polices réellement utilisées à l'export. L'ancien
texte des limites de taille fixe ci-dessus ne concerne plus ce style nouveau.

## Rechercher et biffer

« Rechercher et biffer… » permet de choisir la casse, les mots entiers, la portée
et les occurrences. La validation groupée crée une seule entrée d’historique.
L’index conserve les coordonnées des glyphes natifs, du texte ajouté ou modifié
et de l’OCR des zones visuelles. L’interface indique la progression et les pages
où la reconnaissance est à vérifier ou a échoué. Les recherches successives
réutilisent l’index du fichier ouvert et les changements de texte réindexent les
pages éditées. La couche OCR ajoutée pour la recherche reste dans l’index local.

« Sélectionner le texte à biffer » permet de glisser sur un passage ou de
double-cliquer sur un mot dans une page indexée, puis de le biffer ou de le
commenter. Dans le mode Sélection, la barre
du texte natif propose également « Biffer » et « Commenter ». Un commentaire
ancré est conservé dans le PDF sous forme d’annotation de surbrillance avec note.

L’index accepte les PDF jusqu’à 100 Mio et 2 000 pages. Une opération de biffage
accepte jusqu’à 2 000 zones. Les accents restent significatifs. La reconnaissance
se limite aux langues française et anglaise disponibles et porte sur les images
présentes dans le PDF source.
