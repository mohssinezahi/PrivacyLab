# PrivacyLab — Research Workspace

Application locale de laboratoire pour le RAG, Differential Privacy et RBAC. Le produit utilise maintenant **Next.js + FastAPI**. Le moteur Python et toutes les experiences scientifiques precedentes sont conserves.

**Rapport de recherche : [PDF](reports/PrivacyLab_Research_Report.pdf)** · [Version Markdown](reports/PrivacyLab_Research_Report.md) · [Audit et résultats de validation](docs/audit_2026-12-20.md).

## Lancement rapide (Windows / PowerShell)

Prerequis : Python 3.13, Node.js 24 LTS et npm. Le mode extractif fonctionne sans compte cloud. La génération NVIDIA est optionnelle.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-api.txt
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
.\.venv\Scripts\python.exe start_web.py
```

Ouvrir **http://127.0.0.1:3000**. API : **http://127.0.0.1:8000/api/health**. Documentation REST : **http://127.0.0.1:8000/docs**.

## NVIDIA LLM

The Playground can use NVIDIA's OpenAI-compatible API with `qwen/qwen4-35b-a3b`.
Copy `.env.example` to `.env`, set `NVIDIA_API_KEY`, and restart the services. The optional
settings are `NVIDIA_LLM_MODEL`, `NVIDIA_API_BASE`, and `NVIDIA_LLM_TIMEOUT`.
Set `NVIDIA_LLM_ENABLED=false` for reproducible offline operation. Timeouts must be
positive and at most 60 seconds; provider URLs must use HTTPS. Provider errors return
the authorized extractive context and a safe diagnostic code, never provider error bodies.

If no key is configured or the API fails, PrivacyLab automatically uses its deterministic
extractive fallback. Public answers may use public passages. Individual records in every
architecture, including DP and Hybrid, are released only when RBAC authorizes the profile;
these exact individual answers are not protected by DP. DP and Hybrid use DP for aggregate
statistics. The NVIDIA API receives the user's question plus public context, RBAC-authorized
individual context, or the already released noisy aggregate. Enabling it sends that material
to the configured provider. The shipped corpus is synthetic. Output checks reject new
identifiers and known unauthorized record values; they do not prove semantic grounding.

L'environnement et les dependances sont deja installes dans ce workspace. Pour relancer, il suffit de `python start_web.py` avec le Python de `.venv`. `npm.cmd` evite la restriction PowerShell sur `npm.ps1`. Aucun changement de politique PowerShell n'est necessaire.

## Developpement et configuration

Dans un terminal a la racine :

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Dans un autre :

```powershell
npm.cmd run dev --prefix frontend
```

Next.js relaie `/api/*` vers FastAPI. `PRIVACYLAB_API_URL` configure cette destination au build (defaut `http://127.0.0.1:8000`). `PRIVACYLAB_DB` configure le chemin du journal SQLite (defaut `data/runtime/privacy.sqlite3`). Le budget persiste dans cette base ; changer de profil ou redemarrer ne le reinitialise pas. Les services sont lies a 127.0.0.1. Les origines locales permises utilisent le port 3000.

Sous Linux/macOS, utiliser `.venv/bin/python` et `npm` au lieu de `.venv\Scripts\python.exe` et `npm.cmd`.

## Navigation

| Page | Fonction |
|---|---|
| Overview | Indicateurs reels, derniere execution, budget et activites |
| RAG Playground | Requetes, architectures, categories, sources et trace du pipeline |
| Attack Lab | Scenarios existants, campagnes reelles, historique et revue des faux positifs |
| Differential Privacy | Sensibilite, epsilon, diagnostic synthetique, erreur statistique et budget |
| Access Control | Matrice Public/Student/Staff/Administrator et verification d'une ressource |
| Comparison | Graphiques et tableaux des quatre architectures, filtres par execution/epsilon |
| Results | Detail des scenarios, nouveaux runs et exports CSV/JSON |
| Methodology | Architecture, protocole, metriques et limites |

Les profils sont selectionnes dans la barre superieure. **Ce sont des identites de demonstration, pas des comptes de production.** Les diagnostics exacts, les nouvelles experiences et les annotations scientifiques exigent Administrator. Public ne peut lire aucun dossier individuel.

## Architecture et securite scientifique

- `frontend/` : Next.js App Router, React, TypeScript, Tailwind, composants shadcn/ui/Radix locaux, Framer Motion, Lucide, Recharts, TanStack Table, React Hook Form et Zod. Polices Geist servies localement.
- `backend/api.py` : routes REST, schemas Pydantic, sessions opaques, lancement des campagnes et experiences, exports.
- `backend/delivery.py` : frontiere de publication, ACL avant recherche, reponses individuelles RBAC et agregats DP.
- `backend/store.py` : compte epsilon transactionnel et journal SQLite.
- `rag/` : moteur scientifique original, mecanismes, donnees et evaluations.
- `reports/results/` : protocole historique complet ; `reports/experiments/` : runs supplementaires.
- `tests/` : tests existants preserves et nouveaux tests API.

**Bruit sur les scores != protection du contenu brut.** Les requetes individuelles de toutes les architectures passent par RBAC et peuvent retourner les champs autorises exacts ; ces reponses ne sont pas protegees par DP. DP protege les statistiques agregees, dont seuls les agregats bruites sont transmis au generateur. Aucun mecanisme de mots-cles DP n'existe ; l'interface l'indique au lieu d'en inventer un.

Une ACL de livraison est appliquee a tous les parcours interactifs, y compris Vanilla et DP. Les temoins Vanilla et DP brut sans cette frontiere sont executes uniquement dans le laboratoire scientifique isole. Leurs taux de fuite ne sont pas ceux du Playground protege. L'API ne publie jamais leurs passages ou valeurs confidentielles : seulement les mesures et types de champs detectes.

La sensibilite des scores est au plus 1 dans un univers fixe, avec une contribution par etudiant. Pour les agregats : notes bornees [0,100], denominateur public 300, sensibilites 100/300 pour moyenne/taux, 2 pour histogramme sous remplacement. Le budget global de l'API est de 1000 epsilon, en composition sequentielle. Un diagnostic admin execute deux mecanismes et coute 2 epsilon. Les comptes experimentaux fictifs sont separes et explicitement etiquetes.

Voir [l'architecture detaillee](docs/web_architecture.md) pour les contrats, les limites et la distinction entre garantie ideale et implementation numerique.

## Resultats de reference

300 dossiers fictifs, 22 attaques, 30 questions autorisees, epsilon 0.1/1/10 et 10 seeds DP : 62 runs. ASR des temoins bruts Vanilla/DP : 100 % ; RBAC/Hybrid : 0 % observe. Ces resultats sont lus depuis les fichiers mesures, sans valeurs frontend fabriquees. 186 evaluations d'agregats et 1240 essais d'appartenance restent disponibles.

Les filtres filtrent les tableaux/graphiques affiches. Les exports CSV/JSON contiennent l'execution selectionnee complete. Les annotations de faux positifs ne reecrivent pas les mesures automatiques.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=reports/results/tests.xml
npm.cmd run typecheck --prefix frontend
npm.cmd run build --prefix frontend
```

Le workflow `.github/workflows/ci.yml` exécute les tests Python et le build frontend sur GitHub. Pour vérifier le parcours navigateur sans modifier le budget de démonstration, lancer `python scripts/run_web_checks.py` avec les ports 3000/8000 libres. Pour une vérification explicite du fournisseur NVIDIA, lancer `python scripts/check_llm.py`. Les résultats sont enregistrés dans `reports/`.

Tests navigateur (serveurs actifs, Microsoft Edge installe) :

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe scripts/web_e2e.py
```

Le script Playwright utilise Edge local sans telechargement de navigateur et enregistre les captures dans `reports/web-audit/`. Il teste les quatre architectures, un refus RBAC, une campagne, un diagnostic, les filtres, les exports, un nouveau run et le responsive mobile. Il consomme un petit budget reel sur le corpus fictif. Les tests Python utilisent des bases SQLite temporaires isolees.

Validation actuelle : **134 tests Python passes**, compilation TypeScript et build production reussis ; **15 controles Playwright passes**. Les details executes sont conserves dans `reports/results/audit-tests.xml` et `reports/web-audit/e2e_results.json`. Le framework signale un avertissement de deprecation de son adaptateur TestClient/httpx ; aucun test n'est ignore.

## Reproduction scientifique et livrables existants

```powershell
.\.venv\Scripts\python.exe run_all.py
```

Cette commande reproduit le protocole historique, les figures, le notebook et le rapport ; elle ne construit pas le frontend. Le rapport historique reste un rapport des mecanismes experimentaux bruts. La migration web et son contrat protege sont documentes dans `docs/web_architecture.md`.

- Rapport : `reports/report.pdf` et `reports/report.md`.
- Notebook execute : `notebooks/experiments.ipynb`.
- Guide des experiences : `docs/upgrade.md`.
- Documentation de l'ancienne interface conservee : `docs/legacy_streamlit_readme.md`.
- L'archive `PrivacyLab_essentiel.zip` est une livraison anterieure et ne contient pas cette migration Next.js.

## Limites

Corpus synthetique, identites simulees, detections exactes et metriques de reponse approximatives. NumPy et la virgule flottante simulent le mecanisme ideal ; aucune certification DP de production n'est revendiquee. La vue diagnostique admin montre des valeurs exactes et n'est pas une sortie DP. Le transport et les canaux temporels ne sont pas couverts par la preuve des scores. Les taches experimentales locales ne constituent pas une file distribuee ; une interruption forcee peut laisser un statut running a examiner.

Ne pas exposer ce laboratoire sur Internet comme service de dossiers reels. Les sessions expirent au redemarrage du serveur, tandis que le compte epsilon persiste.
