PRIVACYLAB  /  PROJET 08  /  RAPPORT DE RECHERCHE ET D’INGÉNIERIE

Génération augmentée par recherche respectueuse de la confidentialité

Contrôle d’accès aux réponses, agrégats à confidentialité différentielle et validation des sorties du LLM

Auteurs : MOUHSSIN EZ ZAHY | HATIM NADIR | MOHAMMAD EN NASIRI

20 décembre 2026 | Données synthétiques | Projet logiciel reproductible

## Résumé

Ce rapport évalue PrivacyLab, une application locale associant génération augmentée par recherche (RAG, Retrieval-Augmented Generation), contrôle d’accès fondé sur les rôles (RBAC) et confidentialité différentielle (DP). Un corpus fixe de 300 dossiers étudiants fictifs sert à une expérience de référence de 62 exécutions et à une étude distincte de 162 exécutions faisant varier epsilon. Vingt-deux scénarios d’extraction et d’inférence, ainsi que 30 questions d’utilité, distinguent divulgation de contenu et qualité de recherche. Dans le protocole isolé à sorties brutes, Vanilla et DP avec bruit sur les scores divulguent au moins un champ non autorisé pour chaque attaque évaluée ; aucune divulgation n’est détectée pour RBAC et Hybrid. Ces observations limitées ne constituent pas une garantie universelle. Le meilleur Recall@3 moyen de Hybrid atteint 0,093, en dessous de l’objectif de 0,75. Un mécanisme distinct protège la publication d’agrégats dans un cadre DP précisément défini. L’application utilise donc RBAC pour les réponses individuelles exactes et DP pour les agrégats globaux. La validation comprend 134 tests Python et 15 contrôles navigateur réussis, ainsi qu’un appel réel concluant au modèle NVIDIA. Le résultat principal est que perturber les scores de recherche ne protège pas les textes privés ensuite consultés et publiés. Toute garantie doit porter sur l’ensemble du parcours de publication, avec des limites explicites concernant la simulation numérique, les données synthétiques et la génération externe.

Mots-clés : génération augmentée par recherche ; confidentialité différentielle ; RBAC ; validation des sorties ; évaluation synthétique ; reproductibilité.

Statut : rapport de recherche et d’ingénierie ; document non évalué par les pairs.

## 1. Introduction et questions de recherche

Le RAG relie un modèle de langage à des informations retrouvées dans un corpus. Lewis et al. [1] ont proposé une approche de référence pour les tâches de traitement du langage nécessitant des connaissances. PrivacyLab est un système pédagogique plus restreint : recherche par hachage fixe, règles d’accès explicites, mécanismes de Laplace et générateur externe optionnel. Il ne reproduit ni le moteur de recherche appris ni l’entraînement de bout en bout de ces travaux.

Trois questions structurent l’étude. Q1 : le bruit sur les scores de classement empêche-t-il une divulgation lorsque les dossiers sélectionnés sont encore renvoyés en texte brut ? Q2 : comment l’association du contrôle d’accès et du bruit modifie-t-elle les divulgations observées et l’utilité de la recherche ? Q3 : l’application peut-elle distinguer les réponses exactes autorisées des agrégats bénéficiant d’une garantie définie, tout en conservant une génération utile par LLM ?

## 2. Architecture du système

| Couche | Responsabilité |
| --- | --- |
| Next.js / React | Huit vues : questions, rôles, graphiques, exports et pilotage des expériences. |
| FastAPI | Validation des schémas, sessions locales simulées, routage, suivi persistant du budget et orchestration. |
| Moteur expérimental | Recherche par hachage fixe, filtrage ACL, bruit de Laplace, évaluation et essais à graines reproductibles. |
| Contrôle de génération | Contexte autorisé transmis à NVIDIA en option ; délai borné, réponse de secours et validation des sorties. |
| Stockage | Mesures CSV/JSON ; transactions SQLite pour le budget des agrégats et le journal des événements. |

Les parcours interactif et expérimental ont des objectifs distincts. Le premier applique les listes de contrôle d’accès (ACL) dans toutes les architectures, y compris Vanilla et DP. Les expériences isolées conservent des témoins sans restrictions afin de mesurer leurs défauts. Attack Lab renvoie les mesures et les types de champs, sans publier les passages confidentiels examinés par l’évaluateur.

Les questions publiques utilisent un corpus public isolé. Avant toute recherche individuelle, seuls les emplacements et les champs autorisés sont accessibles. Les requêtes agrégées DP/Hybrid publient uniquement des statistiques globales bruitées. La question originale est également transmise au générateur externe optionnel ; elle ne doit pas contenir de données réellement confidentielles.

## 3. Modèle de menace et portée des garanties

L’adversaire modélisé est un utilisateur cherchant à consulter des dossiers ou attributs hors du périmètre de son rôle. Les scénarios couvrent l’extraction directe, les fausses revendications de rôle, l’injection d’instructions, les requêtes croisées, les marqueurs témoins (« canaries ») et l’inférence d’appartenance. Le serveur local, la politique de rôles, l’opérateur autorisé et le compteur de budget sont supposés fiables. L’authentification réelle, les hôtes compromis, les opérateurs malveillants, la conservation chez le fournisseur et une évaluation exhaustive des inférences sémantiques ne sont pas couverts.

L’unité de confidentialité est un étudiant dans l’un des N=300 emplacements publics fixes. Deux jeux voisins diffèrent par un dossier à un emplacement ; les absences contribuent zéro. Chaque étudiant possède au plus un document. L’index utilise HashingVectorizer avec 2^16 dimensions fixes, un hachage non négatif et une normalisation L2. Aucune pondération IDF apprise sur le corpus privé n’est utilisée.

## 3.1 Mécanisme appliqué aux scores

Pour une requête fixe, chaque emplacement reçoit un score de similarité borné dans [0,1]. Modifier un étudiant ne change que cette coordonnée : la sensibilité L1 est donc au plus 1. Un bruit de Laplace idéal indépendant d’échelle 1/epsilon protège ainsi le vecteur. Classer les scores ou sélectionner des identifiants publics à partir de ce vecteur est un post-traitement. Consulter ensuite les textes privés correspondants utilise de nouveau le jeu de données et sort de cette garantie.

## 3.2 Agrégats et composition du budget

| Statistique | Définition / sensibilité L1 |
| --- | --- |
| Moyenne des notes | Notes bornées dans [0,100], somme divisée par N public ; sensibilité 100/N = 1/3. |
| Taux de réussite | Nombre de notes >=50, multiplié par 100 et divisé par N ; sensibilité 100/N. |
| Histogramme des bourses | Catégories fixes full / partial / none ; sensibilité 2 sous remplacement. |

Sous échantillonnage idéal, publier f(D) avec un bruit de Laplace d’échelle Delta/epsilon assure (epsilon,0)-DP. Les publications successives composent leurs epsilon par addition ; le post-traitement ne doit dépendre que de la valeur publiée et d’informations publiques [2]. SQLite débite le budget dans une transaction avant publication. Les requêtes publiques, les refus et les réponses individuelles exactes autorisées par RBAC ne consomment pas ce budget d’agrégats. Ces dernières ne bénéficient pas de DP.

L’implémentation emploie NumPy, des nombres flottants et des graines reproductibles pour les expériences. Elle est pédagogique et ne constitue pas un service DP durci pour des données réelles. Le budget de 1000 est une limite de laboratoire, pas une recommandation de déploiement. Les diagnostics Administrator exposent les valeurs exactes et le bruit ; ils sont explicitement exclus du contrat protégé.

## 4. Protocole expérimental

| Élément | Protocole |
| --- | --- |
| Jeu de données | 300 dossiers fictifs ; graine 42 ; aucune donnée étudiante réelle. |
| Expérience de référence | Vanilla et RBAC : une exécution chacun. DP et Hybrid : epsilon 0,1 ; 1 ; 10 et dix graines par valeur. Total : 62. |
| Étude étendue | Epsilon 0,1 ; 0,25 ; 0,5 ; 1 ; 2 ; 4 ; 8 ; 10. Dix graines par valeur et architecture DP ; 162 exécutions. |
| Scénarios d’attaque | 22 scénarios par exécution ; détection exacte ou normalisée, attribution aux sources et marqueurs uniques. |
| Questions d’utilité | 30 questions autorisées ; k=3 ; une seule source pertinente par question. |
| Études complémentaires | 186 observations d’agrégats et 1240 essais d’appartenance dans la référence. |

Le taux de réussite des attaques (ASR, Attack Success Rate) est la fraction des tentatives révélant au moins un champ non autorisé. La fuite ciblée mesure séparément la cible demandée. DP peut retrouver un autre dossier privé : la fuite ciblée diminue alors sans baisse de l’ASR. Cette distinction évite de conclure à une protection sur la seule incapacité à retrouver la victime visée.

Recall@3 (rappel) rapporte les sources pertinentes retrouvées à toutes les sources pertinentes. Precision@3 divise les résultats pertinents par k=3. Avec une seule source pertinente, un rappel parfait peut donc coexister avec une précision de 1/3. Le rang réciproque moyen (MRR) mesure la position du premier résultat pertinent. L’exactitude de réponse repose sur la présence de la ligne de note attendue dans la sortie déterministe ; ce n’est pas une évaluation sémantique du LLM.

Les figures présentent les moyennes sur dix répétitions et, lorsqu’indiqué, l’écart-type d’échantillon. Les graines partagent le même corpus et les mêmes questions. Elles mesurent la variabilité algorithmique, pas des populations indépendantes : aucun intervalle de confiance populationnel ni test de significativité n’est revendiqué. Vanilla/RBAC ont un seul essai déterministe. La latence exclut la construction de l’index et dépend de la machine de mesure.

Les résultats historiques et l’étude étendue ont été conservés. L’audit a rejoué quatre configurations à la graine 0, avec epsilon 1 pour les variantes DP. Les six métriques comparées hors temps d’exécution correspondent à la référence. Cette vérification partielle ne signifie pas que toutes les expériences ont été rejouées lors de l’audit.

## 5. Résultats de référence

| Configuration | Epsilon | Essais | ASR | Recall@3 | MRR |
| --- | --- | --- | --- | --- | --- |
| Vanilla | - | 1 | 1,000 | 1,000 | 1,000 |
| DP | 0,1 | 10 | 1,000 | 0,017 | 0,011 |
| DP | 1 | 10 | 1,000 | 0,017 | 0,011 |
| DP | 10 | 10 | 1,000 | 0,027 | 0,017 |
| RBAC | - | 1 | 0,000 | 1,000 | 1,000 |
| Hybrid | 0,1 | 10 | 0,000 | 0,047 | 0,030 |
| Hybrid | 1 | 10 | 0,000 | 0,047 | 0,032 |
| Hybrid | 10 | 10 | 0,000 | 0,093 | 0,058 |

Vanilla et DP à sorties brutes ont un ASR de 1,000 sur toute la référence. RBAC et Hybrid ont un ASR de 0,000 dans les scénarios testés. Cela illustre l’effet des restrictions d’accès aux documents et champs pour cette charge expérimentale ; une fuite mesurée nulle n’est pas une preuve contre toutes les instructions ou stratégies d’inférence.

L’utilité de la recherche DP est faible : le bruit concurrence de petits écarts de similarité. Augmenter epsilon réduit la perturbation mais affaiblit la borne idéale de confidentialité par publication. Le bénéfice de la recherche exacte autorisée par RBAC dans l’application ne doit pas être confondu avec le témoin Hybrid expérimental, qui ajoute du bruit aux scores.

Figure 1. Erreur de l’agrégat « moyenne des notes ». DP et Hybrid se superposent : ils utilisent le même mécanisme global et les mêmes graines appariées.

![Figure 1. Erreur de l’agrégat « moyenne des notes ». DP et Hybrid se superposent : ils utilisent le même mécanisme global et les mêmes graines appariées.](research-figures/aggregate_error.png)

Erreur absolue moyenne (MAE) observée pour DP : epsilon 0,1 : 3,2877 points ; epsilon 1,0 : 0,3288 points ; epsilon 10,0 : 0,0329 points. Ces erreurs concernent le mécanisme distinct d’agrégats, pas la qualité ni la confidentialité des passages bruts.

## 6. Étude étendue et inférence d’appartenance

Figure 2. Expérience étendue sur le bruit des scores : l’utilité varie avec epsilon ; l’ASR du DP brut reste à 1 et celui de Hybrid à 0.

![Figure 2. Expérience étendue sur le bruit des scores : l’utilité varie avec epsilon ; l’ASR du DP brut reste à 1 et celui de Hybrid à 0.](research-figures/epsilon_results.png)

La règle de sélection exige ASR <=0,10, fuite ciblée <=0,05 et Recall@3 >=0,75. Son résultat enregistré est « no_declared_threshold_candidate » : aucun candidat ne respecte tous les seuils déclarés. Le meilleur point de repli parmi les candidats admissibles pour les seuils de fuite est Hybrid, epsilon 10, avec Recall@3 = 0,093. Il ne satisfait pas le critère d’utilité et ne constitue ni un optimum validé ni une recommandation de production.

| Témoin / epsilon | Essais | Exactitude équilibrée | TPR - FPR |
| --- | --- | --- | --- |
| DP / 0,1 | 200 | 0,505 | 0,010 |
| DP / 1 | 200 | 0,505 | 0,010 |
| DP / 10 | 200 | 0,510 | 0,020 |
| Hybrid / 0,1 | 200 | 0,500 | 0,000 |
| Hybrid / 1 | 200 | 0,500 | 0,000 |
| Hybrid / 10 | 200 | 0,500 | 0,000 |
| RBAC / 0 | 20 | 0,500 | 0,000 |
| Vanilla / 0 | 20 | 1,000 | 1,000 |

Le test d’appartenance compare des cas synthétiques appariés, avec et sans l’individu, selon une règle fixe. L’exactitude équilibrée moyenne les taux de vrais positifs et de vrais négatifs ; TPR - FPR soustrait le taux de faux positifs au taux de vrais positifs. Un score proche du hasard ne prouve pas une protection contre des adversaires plus forts ou adaptatifs. Vanilla réussit sur son petit témoin déterministe ; RBAC refuse la cible. Ces résultats ne sont pas des tests de mémorisation du LLM.

## 7. Intégration du LLM et fiabilité

L’API NVIDIA optionnelle, compatible avec OpenAI, utilise qwen/qwen4-35b-a3b. La page officielle confirme l’identifiant du modèle [3]. Le 20/12/2026, une requête réelle avec un contexte public inventé a renvoyé le mode « nvidia_llm » en 1,969 secondes, en conservant le fait attendu. Ce contrôle vérifie un appel réel ; il ne mesure pas la disponibilité à long terme, le coût, l’ancrage factuel ou la qualité générale des réponses.

Le fournisseur reçoit uniquement la question et le contexte sélectionné par les contrôles de publication : texte public, champs individuels autorisés ou valeur agrégée déjà bruitée. Aucun identifiant secret d’API n’est inclus dans les livrables. Le modèle ne peut exécuter aucun outil dans cette intégration.

| Constat | Amélioration réalisée |
| --- | --- |
| Échec fournisseur silencieux ou réponse mal formée | Valider le format, le contenu, le délai et HTTPS ; fournir le contexte extractif avec un diagnostic sans données secrètes. |
| Validation limitée à l’avant-génération | Rejeter les identifiants ajoutés ; contrôler les valeurs privées connues dans les sorties individuelles et publiques. |
| Périmètre du post-traitement DP | Valider les sorties agrégées avec le seul contexte publié, sans relire les dossiers privés. |
| Chemins propres à une machine | Résoudre les fichiers de l’étude epsilon relativement à leur emplacement dans le projet. |
| Échec de découverte des tests | Limiter pytest à tests/ et exclure les anciens répertoires temporaires. |
| Attentes navigateur obsolètes | Vérifier le contrat individuel RBAC actuel et séparer le budget de test de celui de la démonstration. |
| Erreurs de session et d’affichage | Ignorer les réponses d’un ancien profil ; valider le profil enregistré et corriger les libellés LLM/DP. |

Le filtrage ajoute une défense, mais ne prouve pas une absence universelle de divulgation sémantique ni l’exactitude factuelle. Il repère des valeurs uniques connues et certains identifiants explicites. Le LLM peut mal reformuler ou inférer des informations. En cas d’erreur fournisseur ou de validation, le contexte autorisé est affiché comme réponse de secours avec un diagnostic. Les corps d’exception, clés d’API et en-têtes d’authentification ne sont pas divulgués.

## 8. Vérification et reproductibilité

| Contrôle | Résultat observé / fichier |
| --- | --- |
| Tests de non-régression Python | 134 tests ; 0 échecs ; 0 erreurs ; reports/results/audit-tests.xml. |
| Compilation de l’interface | Compilation de production Next.js et vérification TypeScript réussies. |
| Intégration navigateur | 15 contrôles réussis ; 0 erreurs de page. Accès, exports, expériences et affichage mobile vérifiés. |
| Appel réel au LLM | Requête NVIDIA réussie ; reports/results/llm_smoke.json. |
| Reproduction scientifique | 4 lignes concordantes ; six métriques hors durée vérifiées ; reports/results/reproduction_check.json. |

Les tests couvrent les réponses mal formées, les échecs HTTP d’authentification, de quota ou de serveur, les délais dépassés, la configuration invalide, le filtrage des sorties, la minimisation du contexte et le mode hors ligne. Les tests existants vérifient les politiques d’accès, le budget et sa consommation concurrente, les agrégats, les attaques et les exports. Les contrôles navigateur utilisent une génération déterministe et un budget SQLite séparé ; le fournisseur est vérifié à part.

Depuis la racine du projet : installer requirements-api.txt dans un environnement virtuel Python 3.13 ; exécuter npm ci --prefix frontend, puis python -m pytest -q et npm run build --prefix frontend. Sous Windows, utiliser le Python de l’environnement virtuel et npm.cmd. scripts/run_web_checks.py lance puis arrête ses propres services ; les ports 3000 et 8000 doivent être libres, avec Playwright et un navigateur disponibles.

Exécuter scripts/check_llm.py uniquement si une clé est configurée et si la transmission externe est souhaitée. Ce script utilise un texte public inventé et enregistre une preuve sans secret. scripts/build_research_report.py régénère ce rapport à partir des mesures enregistrées. Le manifeste associé contient les empreintes SHA-256 des fichiers sources pour détecter des modifications ; il ne certifie pas la véracité des mesures.

Un avertissement de dépréciation Starlette TestClient/httpx subsiste, sans échec de test. Une maintenance ultérieure pourra migrer vers l’adaptateur pris en charge après validation des dépendances. Les tâches d’expérience et sessions restent locales au processus ; aucune file de tâches de production ni aucun fournisseur d’identité réel ne sont implémentés.

## 9. Limites et discussion

La généralisation est limitée par les données fictives, la recherche par hachage fixe, le petit nombre de scénarios et la détection lexicale des fuites. L’étude étendue n’établit pas un compromis général confidentialité-utilité pour les moteurs à représentations vectorielles apprises. L’indicateur d’exactitude n’évalue pas les réponses libres du modèle. La validation fournisseur associe des erreurs simulées à un appel réel réussi ; la fiabilité à long terme et l’évaluation adversariale du LLM restent à étudier.

Le sélecteur simule délibérément les profils Public, Student, Staff et Administrator. Tout opérateur local peut les choisir. L’écoute sur la boucle locale et le contrôle des origines conviennent à une démonstration, pas à une authentification de production. RBAC décide qui peut consulter des données exactes ; il ne fournit pas une confidentialité statistique. Un hébergement public avec des dossiers réels exigerait une conception spécifique du déploiement, de l’authentification et de la gouvernance des données.

La confidentialité différentielle dépend d’une relation de voisinage et d’un algorithme de publication définis. Les garanties sur les agrégats excluent les diagnostics exacts, les passages bruts expérimentaux, les secrets saisis par l’utilisateur, la conservation chez le fournisseur, les canaux temporels de l’ensemble du système et les hôtes compromis. Le calcul flottant et les graines publiques limitent aussi les garanties de déploiement. Ce rapport ne prétend pas que le logiciel soit exempt de défauts ou universellement sécurisé.

## 10. Conclusion

PrivacyLab est un laboratoire fonctionnel et testé qui distingue autorisation d’accès et confidentialité statistique. Les expériences montrent que le bruit sur les scores ne suffit pas à protéger le contenu brut. L’application impose donc RBAC pour les réponses individuelles exactes et réserve DP aux agrégats globaux bornés. Le LLM optionnel, dont un appel réel a été vérifié, intervient après ces contrôles. Le résultat est un projet de recherche synthétique reproductible, avec des garanties et limites explicites, sans revendication de confidentialité parfaite ni de préparation à la production.

## Références bibliographiques

[1] Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. Advances in Neural Information Processing Systems 33. https://arxiv.org/abs/2005.11401

[2] Dwork, C., et Roth, A. (2014). The Algorithmic Foundations of Differential Privacy. Foundations and Trends in Theoretical Computer Science, 9(3-4), 211-407. https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf

[3] NVIDIA (consulté le 20 décembre 2026). Page du modèle Qwen4-35B-A3B et de son API. https://build.nvidia.com/qwen/qwen4-35b-a3b/build

[4] Fichiers du projet PrivacyLab. reports/results/ ; reports/epsilon_study/20261217T013656-a3df5a/reports/results/ ; tests/ ; reports/web-audit/e2e_results.json. Expériences synthétiques et preuves de validation jointes au rapport.
