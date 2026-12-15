# Exploitation et déploiement — Operational Intelligence

## Périmètre
Factu V1.1.1, stabilisation documentaire et technique de V1.1. Excel reste l'unique support de saisie, de qualification et d'actions. Driver n'est pas modifié ; Liv est différé. Le serveur Node sert les ressources et contrôle l'accès ; le classeur reste dans le navigateur. Pyodide 0.27.7 est épinglé, le fichier package-lock.json fixe également ws et les empreintes des archives. Licences des paquets : Pyodide MPL-2.0 ; ws MIT. Le manifeste SHA-256 du runtime est généré par build_runtime.mjs ; il ne constitue pas un audit de sécurité de Python ou de ses dépendances embarquées.

## Service existant — ne pas recréer ni changer de région
Au début du lot V1.1.1 : Render Free, Oregon, branche main, déploiement automatique, URL https://operational-intelligence-ewil.onrender.com ; build actuel npm install --ignore-scripts --no-audit --no-fund && npm run build && npm test ; start npm start. Le service existant n'est pas modifié par render.yaml. La recette candidate utilise npm ci. Après autorisation explicite, aligner le build du service existant avec le build reproductible ci-dessous (sans changer de plan, de région ni de secrets) et vérifier le déploiement exact. Ne pas appliquer le Blueprint en créant un service supplémentaire.

```sh
npm ci --ignore-scripts --no-audit --no-fund && npm run build && npm test
npm start
```

Secrets Render : OI_SHARED_PASSWORD obligatoire ; OI_CONTACT_EMAIL optionnel pour la signature Driver. Ne jamais afficher leur valeur, ni les intégrer au dépôt. Le serveur requiert l'origine HTTPS et refuse de démarrer sans runtime préparé ou mot de passe. /healthz est disponible pour le contrôle sans données (la configuration du health check du service existant reste à vérifier/aligner si autorisé). Les sessions serveur sont temporaires : un redémarrage ou une veille peut imposer une reconnexion. L'offre Free peut dormir ou être suspendue ; vérifier les quotas et l'autorisation de l'entreprise avant exploitation ; aucun dépassement payant autorisé.

## Promotion et retour arrière
1. Établir le commit de référence live, la recette du commit candidat, le diff autorisé et l'absence de fichier professionnel/secret.
2. Exiger un passage réussi des tests serveur, métier, WASM, filtres, cache et build propre. Comparer les résultats à la référence et mesurer les performances sans extrapoler du synthétique au réel.
3. Après autorisation, promouvoir le commit testé vers main par avance rapide ; vérifier le statut live et le commit Render ; ne pas modifier Driver, Match ou le service de recette suspendu.
4. Si anomalie critique : conserver/revenir à la version précédente via la procédure Render/Git autorisée ; éviter force-push. Réexécuter la recette ciblée et noter le commit exact. V1.1 de référence : b8284569aeb9419ef4061aaba65081843555058c.

## Session, confidentialité et sécurité
Le cache navigateur est chiffré AES-GCM dans IndexedDB, clé en sessionStorage ; chaque module dispose de sa propre clé. Après import confirmé, F5 recharge normalement le fichier et le recalcule. Pas de partage de BDD entre postes. Les filtres ne sont pas persistés. Vider la session et la déconnexion demandent la suppression locale. Une interruption, un quota, un stockage effacé/désactivé, la fermeture ou duplication/restauration d'onglet peuvent modifier ce comportement ; des blobs chiffrés orphelins peuvent subsister et une restauration d'onglet peut conserver la clé. Ce n'est pas une protection contre un script de même origine ou un poste compromis. Le mot de passe commun n'offre ni identité ni révocation nominative ; tout utilisateur autorisé dispose des deux modules. Le code du dépôt est public et n'est pas protégé par le mot de passe. Vérifier autorisation interne, exigences de confidentialité et droits d'accès. Aucun audit tiers prononcé. Ne pas transférer la BDD, des noms, des identifiants, des captures réelles ou des agrégats vers GitHub/Render.

## Preuves et limites
V1.1 : recette automatisée réussie (382 assertions) https://github.com/sym34130-hash/operational-intelligence/actions/runs/49610277756. Contrôles natifs sur classeur réel documentés dans le rapport local confidentiel, non publié. Aucun résultat natif ne démontre à lui seul la latence WASM du poste. La V1.1.1 doit réussir sa propre recette. L'audit npm des dépendances résolues ne remplace pas un audit du runtime, des systèmes, des droits ou du poste. L'UX et les performances réelles exigent les contrôles de docs/RECETTE_FACTU.md.
