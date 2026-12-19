# Corpus PDF synthétique MIG-003

Le [manifeste](manifest.json) inventorie les 34 références du dépôt et 15 cas MIG-003, dont 14 figés. Une recette, les entrées, les versions et les attentes par page relient chaque cas à sa preuve. Les trois plans de pages réguliers sont évalués dans [test_corpus.py](test_corpus.py). Les numéros de page des scénarios commencent à 1. Les coordonnées suivent l’espace utilisateur PDF, avant mise à l’échelle par `UserUnit`.

| Famille | Entrées et preuves |
|---|---|
| GREF | `pdf-links-layout`, `pdf-acroform`, `gref-a`, `gref-b`. Inventaire des annotations et apparences, parenté du widget et de la popup, liens et renvois sur soi, boîtes et transparence, images partagées. Les mutations suppriment la note et sa popup, rompent le parent du widget ou redirigent un lien vers une autre page. |
| Géométrie et texte | Quatre rotations, boîtes décalées héritées, origine négative, `UserUnit=2`, pages à contenu identique. Article synthétique à deux colonnes, RTL, CJK, ligature, somme, fine ligne, alpha, cinq glyphes Type3 incorporés et fonte absente volontairement. |
| Images et OCR | PNG, JPEG, orientation EXIF, scans français et mixtes, rotations et skew historiques. `ocr-layer` est une image de page avec une couche de recherche invisible préexistante. |
| Droits et signature | `password-protected` avec droits ouverts, `restricted` avec impression basse résolution seulement, refus des accès sans mot de passe ou avec un mot de passe erroné. `signature-placeholder` a un ByteRange complet et une signature factice que Poppler refuse de valider. |
| Expurgation | `exp-a` et `exp-b` diffèrent par des sentinelles synthétiques. Le masque projeté couvre leurs différences visibles. Inspecter les 13 canaux structuraux et la révision antérieure. `exp-clean` montre un graphe fermé de cinq objets. `exp-residual` ajoute un flux non référencé à pixels constants. |
| Données invalides et volumes | `gref-truncated` conserve les objets mais perd entièrement xref et trailer. QPDF et pypdf strict le refusent, ainsi que l’ancien `pdf-corrupted`. `--heavy` génère localement un PDF de plus de 50 Mio, un flux compressé de 16 Mio décodés et trois images aux dimensions voisines d’une frontière synthétique. |

## Oracles et réutilisation

Le générateur écrit les petits objets PDF à partir de constantes explicites. Les attentes sont écrites dans le manifeste indépendamment du code du backend. QPDF contrôle la structure et les avertissements de réparation. pypdf lit les types, valeurs, références et flux décodés en mode strict. Poppler inspecte le texte et la signature factice et rend les pages à 144 DPI. Le contrôle de disparition de la note compare aussi les pixels sous PyMuPDF. Le verdict sur cette mutation dépend de l’inventaire structurel.

Les [scénarios](scenarios.json) décrivent les occurrences de copie, fusion et extraction, les décisions de droits, les terminaux d’annulation et les canaux d’expurgation attendus. Pour la fusion A2/B1/A2, les deux instances de A2 ont des widgets et des renvois sur soi propres. A1 manque dans la fusion. Le lien vers A1 ne doit ouvrir aucune page. MIG-006 doit établir le comportement historique exact de l’annotation devenue orpheline et comparer la greffe sur candidat. La mutation locale d’un champ d’une occurrence et le maintien des autres sont des attentes destinées à ce banc.

Le contrôle d’annulation vérifie le contrat sur fichiers synthétiques en injectant une publication indue, un terminal de trop et un temporaire résiduel. Les futures campagnes doivent fournir les événements et les états disque réellement observés sur leur moteur. Le graphe fermé stylisé d’expurgation et la projection A/B sont deux contrôles distincts. MIG-405 et MIG-406 doivent les appliquer à des sorties produit réelles.

Les données chiffrées varient à chaque génération par construction. L’oracle vérifie l’algorithme déclaré, le rôle de l’identifiant d’accès, les permissions et le témoin lu avec l’autorisation prévue. Les huit scans OCR historiques peuvent varier uniquement par le champ trailer `/ID`. Les autres fichiers figés doivent retrouver exactement leurs octets sur l’environnement épinglé. Une recette introuvable provoque une erreur. Les PDFs de test contenant des actions URI, Launch ou JavaScript sont inspectés en tant que données. Les tests de ce banc lancent uniquement les lecteurs et vérificateurs hors UI.

## Provenance et droits

Le dépôt fournit tous les textes, vecteurs, pixels et données de test. Les glyphes Type3 sont dessinés dans le générateur. Helvetica et Times sont des références PDF Base14 sans fonte ajoutée aux fichiers. Le rendu Poppler utilise localement Liberation. `pdf-native-text` incorpore le Noto Sans existant. Son fichier source et sa licence OFL 1.1 figurent dans les notices du dépôt. [Notice des fontes](../../../docs/architecture/NOTICE.md) · [Licence OFL](../../../apps/web/public/fonts/LICENSE-OFL-1.1.txt) · [Licence du dépôt](../../../LICENSE)

PyMuPDF 1.26.3 et pypdf 6.14.2 proviennent du [lock uv](../../../services/pdf-engine/uv.lock) du backend. Le premier est utilisé selon la voie AGPL du dépôt et le second est distribué sous BSD-3-Clause. Les utilitaires locaux sont QPDF 11.3.0 (Apache-2.0), Poppler 22.12.0 (GPL-2.0-or-later avec notices par composant), Tesseract 5.3.0 (Apache-2.0 pour le profil PY) et leurs dépendances de Debian bookworm. L’extraction des paquets et les modèles OCR épinglés restent en cache ignoré. Les versions et empreintes des paquets principaux sont dans le [journal du ticket](../../../docs/migration-native/tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md#16-journal-dexécution). Les composants du candidat restent sous la décision de droits MIG-001. [Notices du dépôt](../../../docs/architecture/THIRD_PARTY_NOTICES.md) · [Paquet QPDF](https://packages.debian.org/bookworm/qpdf) · [Paquet Poppler](https://packages.debian.org/bookworm/poppler-utils) · [Paquet Tesseract](https://packages.debian.org/bookworm/tesseract-ocr)

## Rejouer les preuves

Depuis la racine, mettre QPDF et les outils Poppler épinglés sur le `PATH`. Sur la session de remise, les paquets Debian ont été téléchargés dans un état APT isolé puis extraits dans le cache propre au ticket. `LD_LIBRARY_PATH` pointe sur les bibliothèques extraites. `FONTCONFIG_FILE` utilise le répertoire Liberation de ces paquets et un cache local. Prévoir plusieurs centaines de Mio disponibles pour les outils, environnements et sorties locales du profil PY complet.

```bash
qa=data/output/MIG-003/rejeu
mkdir -p "$qa"
export UV_CACHE_DIR="$PWD/.cache/MIG-003/rejeu/uv"
export UV_PROJECT_ENVIRONMENT="$PWD/.cache/MIG-003/rejeu/venv"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8
uv sync --locked --project services/pdf-engine
"$UV_PROJECT_ENVIRONMENT/bin/pytest" -q -p no:cacheprovider \
  --basetemp "$qa/oracles" experiments/migration-native/MIG-003
sha256sum --quiet -c docs/migration-native/fixtures.sha256
python -B docs/migration-native/check.py
python -B scripts/check-doc-links.py
```

Le répertoire de base pytest doit être dédié à un rejeu, car pytest gère son contenu. La suite réalise deux générations complètes et une génération lourde dans des répertoires frais. Le générateur autonome accepte également une destination neuve sous `data/output/MIG-003/`.

## Revue

Commencer par le [§16 du ticket](../../../docs/migration-native/tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md#16-journal-dexécution). Comparer le manifeste et les scénarios avec les observations, rejouer les témoins négatifs, puis renseigner le [§17](../../../docs/migration-native/tickets/00-foundation/MIG-003-manifeste-du-corpus-et-oracles-synthetiques.md#17-revue-et-intégration).
