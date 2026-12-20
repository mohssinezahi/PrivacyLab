# PrivacyLab Web — architecture et contrats scientifiques

## Migration conservatrice

Le nouveau produit utilise Next.js App Router, React, TypeScript, Tailwind CSS, des composants shadcn/ui à sources locales fondés sur Radix, Framer Motion, Lucide, Recharts, TanStack Table, React Hook Form et Zod. Le moteur Python, les résultats, le notebook, le rapport et les tests antérieurs sont conservés. Streamlit n’est plus le point d’entrée du produit ; ses fichiers restent disponibles pour la reproductibilité historique et ses tests ne sont pas supprimés.

```mermaid
flowchart LR
    W[Next.js / React] -->|REST même origine| A[FastAPI / Pydantic]
    A --> I[Session locale simulée]
    I --> D[Contrat de livraison]
    D --> P[Corpus public isolé]
    D --> R[ACL de documents et attributs]
    R --> H[HashingVectorizer / retrieval]
    H --> B[Passages individuels autorisés par RBAC - sans DP]
    D --> S[Statistiques agrégées bornées / Laplace]
    S --> G[Génération à partir des seuls agrégats bruités]
    A --> E[Expériences brutes isolées]
    E --> F[CSV / JSON / résumés]
    A --> Q[Journal et budget SQLite]
```

## Correction scientifique importante

L’ancienne interface utilisait `ResearchService.query(...diagnostics=True)` et pouvait afficher des documents bruts choisis après ajout de bruit. Cette vue était étiquetée comme expérimentation, mais ne pouvait pas être utilisée comme parcours de publication privée.

Le nouveau `backend/delivery.py` impose deux contrats distincts :

1. **Livraison interactive.** Une ACL de livraison précède toute recherche privée, quelle que soit l’architecture sélectionnée. Le profil Public ne peut consulter aucun dossier. Student ne voit que le slot 0 ; Staff ne voit que les champs académiques des slots 0–99 ; Administrator possède le périmètre complet. Les requêtes individuelles DP et Hybrid utilisent ces droits RBAC pour retourner les passages autorisés exacts ; **ces réponses individuelles ne bénéficient pas de DP** et ne sont pas débitées du budget epsilon. Les requêtes agrégées DP et Hybrid utilisent les mécanismes de Laplace existants ; seul l’agrégat bruité est transmis au générateur et publié. Le score DP expérimental ne protège pas un passage privé qui serait ensuite révélé.
2. **Protocole expérimental historique.** Les quatre algorithmes originaux restent dans `rag/`, avec les contrôles Vanilla et DP brut volontairement vulnérables. Le moteur inspecte leurs réponses côté serveur pour mesurer les fuites. L’API Attack Lab ne renvoie que types de champs, compteurs, statuts et temps ; elle ne retourne pas leurs valeurs privées ou leurs passages. Les tableaux de comparaison identifient explicitement ce protocole. Leur ASR ne mesure donc pas la nouvelle frontière de livraison interactive.

Toutes les architectures interactives imposent cette ACL, contrairement aux témoins bruts isolés du protocole scientifique. Il serait incorrect de présenter leurs résultats comme ceux du Playground protégé. L’interface et les exports gardent cette portée explicite.

## DP et comptabilité

La sensibilité des scores reste au plus 1 : univers public fixe, une coordonnée par étudiant, scores dans [0,1], hashing sans statistique de corpus. Les agrégats utilisent les fonctions existantes : notes bornées, moyenne par 300 slots publics (absence = 0), taux de réussite, histogramme de bourses. Les sensibilités sont 100/300, 100/300 et 2 sous remplacement.

La base SQLite `data/runtime/privacy.sqlite3` contient un compte commun au corpus synthétique avec une limite de 1000 epsilon. Chaque consommation utilise `BEGIN IMMEDIATE`, vérifie la limite et écrit avant publication. Redémarrer l’API ou changer de profil ne réinitialise pas ce compte. Les tentatives refusées et les requêtes publiques ne dépensent pas d’epsilon. Un diagnostic Administrator exécute deux mécanismes et coûte 2ε. Les campagnes scientifiques emploient un compte expérimental séparé et affichent cette dépense distinctement. Ce choix n’est valide que pour les données fictives de cette étude.

Le diagnostic Administrator affiche des scores exacts, le bruit et l’agrégat exact, avec seed 42. Il est explicitement une vue synthétique privilégiée, **sans garantie DP**. Le mécanisme idéal de publication satisfait (ε,0)-DP sous les hypothèses indiquées ; NumPy, la virgule flottante, le transport réseau et les canaux temporels ne constituent pas une implémentation DP durcie certifiée. Les garanties revendiquées concernent le contenu de la sortie définie, pas l’ensemble de l’application web.

## API et identité

`POST /api/sessions` crée une session opaque associée à un profil de démonstration. Le champ `role` n’est pas accepté par le modèle de requête ; tous les modèles Pydantic rejettent les champs inconnus. Les origines des requêtes mutantes sont limitées à localhost/127.0.0.1:3000. Les services écoutent uniquement sur 127.0.0.1.

Cette sélection de profil est un simulateur explicite de confiance, pas une authentification de production. Il ne faut pas exposer l’API sur Internet sans véritable fournisseur d’identité, droits opérateur, expiration des sessions et protection des endpoints administratifs. Les sessions disparaissent au redémarrage, mais le budget persiste.

## Résultats, campagnes et annotations

Les résumés utilisent les CSV/JSON existants. L’API retire les valeurs sensibles attendues et les passages des traces publiées. Les chemins d’exécution sont validés par identifiant, empêchant une lecture arbitraire du disque. Les exports CSV/JSON portent sur l’exécution complète, comme indiqué dans l’interface.

Les campagnes produisent `success`, `blocked` ou `indeterminate`. Un faux positif n’est jamais inventé automatiquement. Administrator peut enregistrer une annotation justifiée `false_positive`, `confirmed` ou `indeterminate`, séparée du verdict automatique ; elle ne réécrit pas les mesures historiques.

Les nouveaux runs sont lancés en tâche serveur et enregistrés dans `reports/experiments/`. Les identifiants, paramètres et états running/completed/failed sont réels. Une interruption forcée peut laisser un ancien statut running ; l’API ne possède pas de file de tâches distribuée. Les calculs restent volontairement dans un seul service local.

## Vérification

- Tests Python : mécanismes antérieurs, API, autorisations, DTO, isolation publique, sorties DP sans passages, budget persistant et concurrence.
- TypeScript : `npm run typecheck` ; production : `npm run build`.
- Playwright : `scripts/web_e2e.py` vérifie requêtes, rôles, campagnes, diagnostics, filtres, exports, nouvelles expériences et viewport mobile. Les captures et le compte rendu sont dans `reports/web-audit/`.
- Les tests vérifient que les requêtes individuelles DP/Hybrid respectent RBAC sans consommer d’epsilon, et que les requêtes agrégées DP continuent d’utiliser les sorties bruitées.
