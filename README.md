# Operational Intelligence — Factu V1.1.1

Portail de pilotage opérationnel. Factu et Driver sont des applications de consultation ; Liv reste différé.

**Factu : Excel reste la source de vérité et l'espace de traitement des KO.** Aucun fichier métier ne doit être publié, ni aucun secret, ni résultat réel. Le dépôt de code est public ; le site est protégé par une authentification commune. L'autorisation interne d'utiliser ce code et de traiter les données sur les postes autorisés reste nécessaire.

## Démarrage / recette
Node 22.x, npm, Python 3 et Chromium/Playwright pour les tests navigateur.
```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
npm test
```

- [Déploiement, sécurité et limites](README_DEPLOIEMENT.md)
- [Recette de certification et validation utilisateur](docs/RECETTE_FACTU.md)

La V1.1 est la référence en production au début de la stabilisation V1.1.1. La V1.1.1 ne change aucune règle métier ni agrégat ; sa publication requiert la recette réussie et l'autorisation de déploiement. Aucun déploiement n'est déclenché par cette documentation.
