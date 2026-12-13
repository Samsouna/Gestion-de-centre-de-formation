# Projet de développement — mode ECC

Ce dossier est un projet de développement isolé, préparé pour le workflow **ECC**
(*agent harness optimization system*, paquet npm `ecc-universal` v2.2.3).

ECC n'est **pas** chargé comme plugin : le paquet d'origine utilise l'API de plugin
V1, qui ne fonctionne plus avec OpenCode 2.x. Ses commandes et ses agents ont donc été
convertis au format natif OpenCode 2 et vivent dans ce projet :

```
.opencode/
  commands/   35 commandes  →  /plan, /tdd, /code-review, /verify, ...
  agents/     12 sous-agents →  planner, tdd-guide, code-reviewer, ...
```

Rien n'est installé globalement : ces fichiers n'agissent que dans ce dossier et ses
sous-dossiers.

## Cycle de travail imposé

**plan → test → implémentation → revue → vérification**

- Fonctionnalité non triviale : commencer par `/plan`.
- Correction de bug : d'abord un test qui échoue, puis le correctif.
- Après implémentation : `/code-review`, puis `/verify`.

## Commandes principales

| Commande | Usage |
|---|---|
| `/plan` | planifier avant de coder (attend ta validation) |
| `/tdd` | cycle test-first, couverture 80 %+ |
| `/code-review` | revue qualité / sécurité / maintenabilité |
| `/security` | audit de sécurité complet |
| `/security-scan` | scan des surfaces agent, hooks, MCP, secrets |
| `/build-fix` | réparer les erreurs de build / typage |
| `/test-coverage` | analyser et combler les trous de couverture |
| `/e2e` | tests de bout en bout (Playwright) |
| `/refactor-clean` | supprimer le code mort, consolider |
| `/verify` | boucle de vérification finale |
| `/quality-gate` | contrôle qualité du projet |
| `/orchestrate` | coordonner plusieurs agents |
| `/update-docs` | mettre à jour la documentation |
| `/update-codemaps` | régénérer les cartes du code |

Commandes spécifiques à un langage : `/go-test`, `/go-review`, `/go-build`,
`/rust-test`, `/rust-review`, `/rust-build`.

Commandes d'apprentissage ECC : `/learn`, `/instinct-status`, `/evolve`, `/promote`,
`/projects` (elles s'appuient sur l'infrastructure « instincts » d'ECC, à activer
séparément si besoin).

## Règles

- Ne jamais modifier les dossiers de montage vidéo (`Documents\Projet par défaut\video`,
  `Documents\Mes videos`).
- Le store npm partagé vit dans `Documents\dev\node_modules` : **ne pas le supprimer**.
- Le projet doit rester **sous** `Documents\dev\` (le script de création le vérifie).
- Si un agent ou une commande manque, c'est que le projet a été déplacé : recrée-le
  avec `.\nouveau-projet.ps1`.
