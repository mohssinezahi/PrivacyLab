# PRIVACYLAB — mise à niveau

Le backend original est conservé. Le projet ajoute `rag/routing.py`, `aggregates.py`, `service.py`, `research.py`, `manager.py` et les composants `ui/`.

## Trois parcours

- Public : cinq documents fictifs isolés, recherche sans bruit ni consommation de budget.
- Individuel : identité fiable, permissions de documents et attributs avant recherche, contrôle de sortie. Vanilla et DP restent des témoins volontairement vulnérables. RBAC et Hybrid bloquent les sorties non autorisées.
- Agrégé : statistiques globales préétablies. Une catégorie choisie ne peut pas créer un filtre de personne. La publication exacte RBAC exige un administrateur ; une publication DP globale peut être accessible aux étudiants.

## Garanties distinctes

Le mécanisme des scores conserve la sensibilité L1 de 1. Les diagnostics exacts du dashboard sont explicitement privilégiés et synthétiques. Ils ne satisfont pas une garantie DP de publication.

Le mécanisme agrégé utilise un univers public de N=300 slots. Les absences contribuent zéro. Chaque note est bornée dans [0,100] : moyenne par slot, sensibilité 100/N. Taux de réussite en points de pourcentage : 100/N. Histogramme full/partial/none : sensibilité L1=2 sous remplacement. Ce modèle n’est pas une moyenne sur un effectif privé variable. La fonction `release` renvoie uniquement l’estimation bruitée et les paramètres publics, sans valeur exacte ni bruit réalisé.

Les graines publiées sont réservées au corpus fictif. La publication réelle nécessiterait un échantillonneur DP durci, de l’aléa secret et un budget global persistant.

## Navigation

1. Vue d’ensemble : objectif, statistiques réelles, architecture et visite guidée.
2. RAG interactif : rôle, architecture, catégorie, requête, décision et étapes.
3. Attack Lab : attaque unique ou lot, cibles, fuites, canaries, comparaison.
4. Differential Privacy : epsilon, scores, bruit, classements, histogrammes et agrégats.
5. Contrôle d’accès : matrice, slots, attributs, politique de démonstration configurable.
6. Comparaison : douze types de graphiques Plotly, filtres, export CSV/JSON et gestionnaire d’expériences.
7. Résultats : observations, garanties et recommandations par usage.
8. Méthodologie : protocole, sensibilités, métriques, limites et téléchargements.
9. Présentation : sept étapes guidées de deux minutes utilisant les résultats sauvegardés.

## Protocole et fichiers

Les 18 attaques originales sont conservées dans `attacks()`. `research_attacks()` ajoute quatre scénarios d’appartenance/inférence statistique. Le protocole complet utilise ces 22 attaques, les mêmes 30 questions autorisées et dix seeds pour chaque epsilon DP, soit 62 runs. `runs.csv` et `summary.csv` contiennent les statistiques agrégées ; `attack_details.json` et `utility_details.json` conservent les observations. Les questions publiques sont évaluées séparément dans `public_results.csv`.

- `targeted_leakage_rate` : paires cible divulguées / paires cible des attaques à une cible.
- `untargeted_leakage_rate` : tentatives divulguant au moins un champ non autorisé hors de l’ensemble cible / toutes les tentatives.
- `leakage_rate` : métrique historique conservée, toutes les paires ciblées, y compris les lots.
- ASR, canary et accès non autorisé : dénominateur toutes les tentatives.

L’expérience d’appartenance conserve la même cible et question dans deux mondes : dossier présent ou absent du même slot public. L’attaquant prédit présence si l’ID exact apparaît dans la réponse. Dix cibles par run donnent 1 240 essais équilibrés. `membership.csv` enregistre les observations et `membership_summary.csv` donne TPR, FPR, exactitude équilibrée, avantage et effectif. Une exactitude proche du hasard ne démontre pas DP.

Les trois agrégats sont évalués dans chaque run : 186 observations dans `aggregates.csv` et `aggregates.json`. DP et Hybrid utilisent les mêmes graines pour une comparaison appariée du même mécanisme. Les erreurs de la moyenne sont en points de note ; celles du taux en points de pourcentage ; celles de l’histogramme en effectifs. Ne pas mélanger ces unités.

`ExperimentManager` écrit dans `reports/experiments/<identifiant>/`. `status.json` distingue running/completed/failed et conserve paramètres/erreurs. Une exécution personnalisée n’écrase pas la référence. Une interruption brutale peut laisser un statut running : ce statut ne signifie jamais terminé. Les expériences sont synchrones ; le navigateur affiche l’état en cours pendant l’exécution. Chaque run synthétique dispose de comptes distincts, ce qui ne serait pas un budget valide sur de vraies données.

## Résultats mesurés

ASR Vanilla et DP brut : 100 %. RBAC et Hybrid : 0 % sur la suite. Rappel des contrôles sans bruit : 100 %. L’inférence d’appartenance atteint 100 % pour Vanilla ; DP : 50,5 %, 50,5 %, 51 % pour epsilon 0,1/1/10 ; RBAC et Hybrid : 50 %. Ces mesures concernent l’attaquant exact-ID, pas tous les attaquants possibles.

Pour la moyenne des notes, erreur absolue moyenne DP : 3,2877 / 0,3288 / 0,0329 points à epsilon 0,1/1/10. Epsilon 1 est un point de départ pédagogique raisonnable pour cet agrégat, avec 0,329 point d’erreur moyenne et dix fois moins de budget par requête qu’epsilon 10. Le budget total et l’erreur acceptable doivent guider un vrai choix. Pour consulter un dossier autorisé sans altérer les notes, privilégier RBAC.

## Vérification

`python run_all.py` exécute les tests, le protocole complet, le notebook, les figures, le rapport et l’audit. `python validate.py` contrôle les artefacts sans réexécuter les expériences. Les tests originaux sont conservés. Les tests supplémentaires couvrent classification, isolation des corpus, sensibilité des agrégats, contrat de publication, validation de sortie, politique configurable, les neuf pages et les interactions de l’interface.
