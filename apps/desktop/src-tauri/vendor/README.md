# MuPDF 0.8.0 · rétroportage MSVC du 20 décembre 2026

Le workspace Cargo remplace le wrapper publié par cette copie locale sous
[AGPL v3](mupdf-0.8.0/LICENSE). Le rétroportage initial ajoute le bloc de
neuf lignes après `use mupdf_sys::*;` dans [native.rs](mupdf-0.8.0/src/device/native.rs).
Il provient du [commit amont b6220a0](https://github.com/messense/mupdf-rs/commit/b6220a0ec675f92068ca073fea4dab649151b39a)
et corrige le cas décrit dans [l’issue 284](https://github.com/messense/mupdf-rs/issues/284).
Le contrôle du constructeur reste une assertion constante. Les plateformes
hors MSVC continuent à utiliser le type généré par bindgen.

## Vérification de la copie

1. Télécharger [mupdf-0.8.0.crate](https://static.crates.io/crates/mupdf/mupdf-0.8.0.crate)
   dans un répertoire temporaire indépendant du registre Cargo. Vérifier son SHA-256
   `185fb74927a40c569b7152c01c73f4c0206059b8b3d37c7eb007cc3f63453b64` avant extraction.
2. À la révision du rétroportage initial, comparer les répertoires `src` avec `diff -ru`. Seul `src/device/native.rs` diffère.
   Le SHA-256 de ce fichier passe de `7c40fb8bc163fcc518ac2f381f3338c2fbd400cbcd4e245b60b058b0881d966b`
   à `91fb53a77bc7081dd02290f8f9c79db17d1b7ca32a14eb880e99debc32a8b186`.
3. Le README et la licence amont sont intacts. Le manifeste normalisé est privé
   (`publish = false`) et omet les cibles d’exemple, les tests externes et les
   dépendances de développement. Les données de test, exemples et fichiers de
   construction du projet amont sont exclus. Le workspace teste cette bibliothèque
   comme dépendance de PDF Core. Le registre continue à fournir `mupdf-sys` 0.8.0.
4. Depuis la racine, exécuter `node experiments/migration-native/MIG-MVP-002/check-alignment.mjs`.
   Le contrôle du profil vérifie aussi l’empreinte des fichiers et le manifeste utilisé.

Retirer la substitution lors du passage à une version publiée qui intègre le
correctif, après qualification du moteur, de son API et du profil natif. Adapter
alors le contrôle de provenance au nouveau verrou et rejouer le test d’alignement.

## Adaptations PAGES-001

Les commits appliqués `c030e98cfc594cae60df9fcdc4a962b338c3300e` et
`fb7a9b1fa24fba954d0f190f94f92f68a7e8cbeb` modifient ensuite
`src/pdf/document.rs` et `src/pdf/mod.rs` pour l'inspection de la xref ;
les autres fichiers du wrapper restent identiques à la révision précédant
`c030e98`. Ces SHA sont ceux de la branche actuelle, distincts des SHA
historiques des commits source avant application. Le moteur C et `mupdf-sys`
restent inchangés. Voir le [journal PAGES-001](../../../../docs/migration-native/tickets/PAGES-001.md).
