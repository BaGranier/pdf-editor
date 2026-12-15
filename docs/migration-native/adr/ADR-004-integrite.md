# ADR-004 — Dissocier calcul, publication et expurgation

**PROPOSED** · 15 décembre 2026 · décision réservée au mainteneur.

## Contexte et preuves

A10 produit des octets et peut écrire une copie secondaire. La destination Tauri est distincte. Un échec après rename peut cacher un engagement réussi. Voir [constats et limites](../TEST_STRATEGY.md) et [frontières validées](../ARCH-001_MISSION.md).

## Proposition

Seul le shell publie sur destination autorisée. Vérifier avant, réconcilier après, sans rejeu automatique. Export normal vectoriel, expurgation par reconstruction complète sur copie distincte et contrôle indépendant.

## Conditions de décision proposées par ARCH-003

La propriété exclusive du shell vise le profil natif. Avant MIG-011 décider du traitement de la copie secondaire historique, avec calcul sans effet ou suivi explicite de l’incertitude. Jamais de rejeu sur état inconnu. Séparer lecture et écriture. Lier chaque engagement au snapshot et à son effet, journaliser durablement avant remplacement et rapprocher après réautorisation. Refuser si identité ou atomicité non garanties. Appliquer la politique de signature MIG-100 même sans tampon. Une demande de téléchargement n’est pas une preuve disque.

Avant MIG-010 statuer sur le vérificateur de confidentialité embarqué et ses droits. Exiger pour chaque sortie le contrôle des zones et objets hors ligne, un reçu contextualisé et la vérification des octets par le shell. Contre-expertise hors MuPDF sur la voie A08 → UI → A10 et sur A09 séparément, sans activation avant MIG-406 puis G04. Un masque, un hash seul ou un OCR négatif ne suffit pas. Voir les protocoles [TX et EXP](../TEST_STRATEGY.md).

## Alternatives

Un rectangle noir est récupérable. Une suppression vectorielle seule ou une sauvegarde incrémentale ne satisfait pas la preuve recherchée. Une rasterisation universelle détruirait texte et formulaires.

## Conséquences et réexamen

L’expurgation perd interactivité et structure. Exiger information et conservation de l’original. Revoir si des zones ne peuvent pas être prouvées ou si une référence sensible subsiste.

Vérifications dans le [registre](../TICKET_REGISTRY.md) — MIG-107, MIG-405, MIG-406, MIG-409. Consigner la décision datée, auteur et preuves avant de passer à ACCEPTED ou REJECTED. En cas de remplacement, lier le nouvel ADR et les amendements des consommateurs.
