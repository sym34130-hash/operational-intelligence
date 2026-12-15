# Recette de clôture Factu V1.1.2 — interne

## Identités et périmètre métier
- Grain OTIF : position selon les règles Excel validées ; doublons selon le moteur existant. Ne pas modifier les seuils, règles ni qualifications.
- Récurrence : couple code + libellé destinataire, KO initiaux, fenêtre des 12 dernières semaines éligibles actives. Un code partagé peut représenter plusieurs libellés ; ni le code seul, ni le nom seul ne sont une preuve d'identité réelle. Ne pas fusionner sans validation métier. Les constats de persistance utilisent les semaines ISO consécutives, avec interruption en cas de trou. La matrice conserve tous les expéditeurs éligibles ; pages de 10 ; calendrier pages de 12.
- Excel reste l'outil d'édition ; le site est en lecture seule. La date de fraîcheur et le périmètre doivent rester visibles.

## Test automatisé de référence
```sh
npm ci --ignore-scripts --no-audit --no-fund
npm run build
npm test
python3 -m venv .venv-recette
.venv-recette/bin/pip install playwright==1.57.0
.venv-recette/bin/python -m playwright install chromium
.venv-recette/bin/python test_e2e_wasm.py
```
Ne pas envoyer de classeur réel à CI. Sur poste autorisé, utiliser une copie réelle et un JSON de référence **indépendant** contenant eligible, remaining et de préférence sha256. Une liste scopes optionnelle peut contenir field (group/client/sender), value, eligible et remaining de scopes audités indépendamment. Conserver ces références uniquement en local. Commande macOS/Linux :
```sh
.venv-recette/bin/python test_e2e_wasm.py --local-workbook "/chemin/local/Factu.xlsb" --local-reference "/chemin/local/reference.json" --report "/chemin/local/recette-nouvelle.json"
```
Sur Windows utiliser .venv-recette\Scripts\python.exe et un openssl disponible. Le test démarre un serveur HTTPS local éphémère, utilise un mot de passe aléatoire, refuse tout transfert externe et compare les deux volumes de référence ; il n'accède pas au compte Render. Le rapport n'est écrit qu'après réussite, dans un nouveau fichier. Échec, politique navigateur ou absence de dépendances : conserver le blocage, ne pas contourner les protections. Les tests de performance natifs et les tests automatisés ne remplacent pas l'observation utilisateur.

## Recette sur poste (version exacte en production ou candidat local)
Avec une copie du classeur autorisé, noter version, navigateur, OS, machine, date, taille du fichier, état cache. Chronométrer du choix du fichier jusqu'aux KPI et graphiques visibles (3 passages, distinguer à froid et à chaud), navigation et filtres, restauration F5, réimport valide. Sur une copie uniquement, vérifier rejet d'un fichier invalide et conservation de l'import précédent ; vider la session puis reconnecter. Ne pas transmettre de capture ni donnée réelle non autorisée. Noter les temps individuels et la médiane, éventuel blocage, mémoire si disponible. Une absence de mesure reste non évaluée.

## Test humain de compréhension (objectif < 5 s)
Sans préparation de la réponse, sur chacun des six écrans, présenter le périmètre actif à un utilisateur métier et lancer le chronomètre. Consigner réponse correcte/incorrecte et temps de première réponse. Ne pas confondre temps d'affichage et compréhension humaine.

| Écran | Question | Preuve attendue |
|---|---|---|
| Cockpit | Quel est l'OTIF final et combien de KO restent ? | Valeurs exactes, période identifiable |
| Pilote | Quel expéditeur contribue le plus au volume de KO ? | Classement volume et taux distingués |
| Diagnostic | Quel motif est dominant et combien restent à qualifier ? | Deux volumes distincts |
| Impact réseau | Quelle zone concentre les KO dans le mode choisi ? | Zone et mode initial/restant exacts |
| Historique | Sur quelles semaines un destinataire se répète-t-il ? | Identité composite, fenêtre et volumes |
| Traitement KO | Où consulter la qualification d'une position ? | Accès au détail, lecture seule comprise |

Contrôler chaque écran sur la résolution de travail : contraste, absence de texte tronqué parasite, hiérarchie, filtres, légendes, unités et dénominateurs. Inspecter le mode présentation. Un objectif non atteint est un écart UX à traiter, pas une raison de changer les règles.

## Verdict
Grille 25 données/calculs ; 20 fonctionnel ; 20 non-régression ; 15 ergonomie ; 10 performance ; 5 visuel ; 5 documentation/maintenabilité. Objectif 95/100 sur preuves, aucune note inventée ni redistribution. Une anomalie critique bloque la certification. Les tests de la V1.1.1 ne prouvent pas que le poste ou les autorisations de l'organisation sont conformes. Rapport interne, pas certification tierce.

## Garde-fou UX permanent (V1.1.2)
Avant toute livraison, relire les six restitutions sur ordinateur et mobile : une visualisation = une question, affichage limité et recherche intégrale, pas de doublon graphique, précision des unités et périmètres, libellés courts, actions évidentes, état vide, contraste, filtres actifs visibles. Tester les chevauchements, les cas de forte cardinalité, les distinctions KO initiaux/restants et qualification/OTIF, le maintien des tableaux détaillés. Un changement de présentation ne change jamais les calculs ni les règles. Les contrôles automatisés ne remplacent pas le test humain en 5 secondes. Appliquer le référentiel Dashboard et les skills pertinentes à chaque modification.
