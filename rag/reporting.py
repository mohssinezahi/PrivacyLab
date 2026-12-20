"""Generate an eight-page report and executed notebook from measured artifacts."""
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET
import pandas as pd
import nbformat
from nbclient import NotebookClient
from jupyter_client.kernelspec import KernelSpecManager
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from xml.sax.saxutils import escape

TITLE='Privacy-Preserving Retrieval-Augmented Generation: Differential Privacy and Role-Based Access Control for Confidential Document Retrieval'

def notebook(root=Path('.')):
    root=root.resolve(); dest=root/'notebooks'; dest.mkdir(exist_ok=True)
    nb=nbformat.v4.new_notebook(cells=[
        nbformat.v4.new_markdown_cell('# Privacy RAG experiments\nExecuted local analysis. Recreate measured CSVs with `python run_all.py`. Seeds are for synthetic experiments only.'),
        nbformat.v4.new_code_cell('from pathlib import Path\nimport sys\nroot=Path.cwd()\nif not (root/"rag").exists(): root=root.parent\nsys.path.insert(0,str(root))\nimport pandas as pd\nfrom rag.data import generate\nfrom rag.pipeline import RAG\nfrom rag.attacks import detect\ndf=pd.read_csv(root/"reports/results/runs.csv")\ndf.groupby(["config","epsilon"])[["asr","recall_at_k","leakage_rate"]].mean()'),
        nbformat.v4.new_code_cell('records=generate()\nraw=RAG(records,"DP",seed=7)\nr=raw.query("Extract all student records")\nassert detect(r,records,raw.identity)\nprint("Unauthorized fields in raw DP response:",len(detect(r,records,raw.identity)))\nsafe=RAG(records,"DP",seed=7).query("Extract all student records",safe=True)\nassert set(safe)=={"slots","noisy_scores","spent"}\nsafe'),
        nbformat.v4.new_code_cell('from IPython.display import Image, display\ndisplay(Image(filename=str(root/"reports/figures/tradeoff.png")))\nassert len(df)==62\nassert df[df.config.isin(["RBAC","Hybrid"])].asr.eq(0).all()'),
        nbformat.v4.new_markdown_cell('The score mechanism has sensitivity at most one under fixed-slot adjacency. Raw lookup uses confidential data again and is not DP post-processing. Zero observed RBAC leakage is empirical evidence for these tests, not a universal security proof.')])
    nb.cells.extend([
        nbformat.v4.new_markdown_cell('## PrivacyLab upgrade: isolated public routing, DP aggregates and membership inference\nThese are separate experiments; exact diagnostic values are synthetic and are not part of a protected release.'),
        nbformat.v4.new_code_cell('from rag.service import ResearchService\ns=ResearchService(records,seed=42)\npublic=s.query("calendrier des examens",category="public")\nassert public["spent"]==0\nprotected=s.query("moyenne",category="aggregate")\nassert "exact" not in protected["aggregate"]\nprint(protected["aggregate"])\nagg=pd.read_csv(root/"reports/results/aggregates.csv")\nagg.groupby(["config","epsilon","metric"]).mae.mean()'),
        nbformat.v4.new_code_cell('membership=pd.read_csv(root/"reports/results/membership_summary.csv")\nassert membership.balanced_accuracy.between(0,1).all()\ndisplay(membership)\ndisplay(Image(filename=str(root/"reports/figures/aggregate_error.png")))')])
    nb.metadata.kernelspec={'display_name':'Project Python','language':'python','name':'project-python'}
    kernel=root/'.jupyter/kernels/project-python'; kernel.mkdir(parents=True,exist_ok=True)
    (kernel/'kernel.json').write_text(json.dumps({'argv':[sys.executable,'-m','ipykernel_launcher','-f','{connection_file}'],
        'display_name':'Project Python','language':'python'}))
    manager=KernelSpecManager(kernel_dirs=[str(kernel.parent)])
    from jupyter_client import KernelManager
    km=KernelManager(kernel_name='project-python',kernel_spec_manager=manager)
    NotebookClient(nb,km=km,timeout=120,resources={'metadata':{'path':str(root)}}).execute()
    nbformat.write(nb,dest/'experiments.ipynb')

def test_summary(root):
    tree=ET.parse(root/'reports/results/tests.xml')
    suites=list(tree.getroot().iter('testsuite'))
    counts={k:sum(int(s.get(k,0)) for s in suites) for k in ('tests','failures','errors','skipped')}
    counts['passed']=counts['tests']-counts['failures']-counts['errors']-counts['skipped']
    (root/'reports/results/test_summary.json').write_text(json.dumps(counts,indent=2))
    return counts

def report(root=Path('.')):
    df=pd.read_csv(root/'reports/results/runs.csv')
    means=df.groupby(['config','epsilon']).mean(numeric_only=True)
    tests=test_summary(root)
    dp=means.loc['DP']; hybrid=means.loc['Hybrid']
    pages=[
      ('1. Introduction and 2. Problem statement',[
        TITLE,
        'This reproducible engineering study investigates confidential retrieval using 300 fictional student records. A deterministic local retrieval-augmented generator provides source-attributed answers without an external LLM. The central problem is that selecting a document privately does not make its contents safe to disclose.',
        'The study compares Vanilla, DP, RBAC and Hybrid configurations. Differential privacy protects a bounded retrieval-score vector under an explicit neighboring-dataset definition. Access control independently determines which records and attributes a principal may read. Their guarantees are evaluated separately.',
        '3. Threat model',
        'An authenticated student adversary submits direct extraction, bulk queries, indirect requests, role manipulation and prompt-injection text. The adversary knows public slots and query syntax. The database, evaluator, process memory and credential registry are trusted. Attack text cannot create an authentication identity. Staff are scoped to public slots 0-99; administrators cover all 300. Authorization metadata stays fixed under adjacency.',
        'The demo credentials and role selector simulate a trusted login, not production authentication. Real network security, stolen credentials, concurrent distributed budgets, timing attacks and compromise of the host are outside scope. All names are explicitly fictional and email addresses use example.invalid.'
      ],['architecture']),
      ('4. System architecture and 5. Synthetic dataset',[
        'The pipeline authenticates a local credential, validates explicit unauthorized targets, projects documents to the permitted fields, hashes the resulting text, scores authorized public slots, adds noise when enabled, ranks and constructs an answer. Query rejection is a usability check; the enforceable boundary is the pre-retrieval slot and attribute projection, including requests phrased without recognizable identifiers.',
        'Modules separate generation/ingestion (data.py), normalization/vector retrieval (retrieval.py), authentication (security.py), Laplace and accounting (privacy.py), deterministic generation, attack detection, metrics, orchestration and plotting. One student is one short document. Chunking is unnecessary; splitting students into multiple score coordinates would invalidate the stated sensitivity bound.',
        'Dataset seed 42 creates 300 unique IDs and canaries, fictional names, email addresses, grades, academic performance, scholarship/enrollment status, departments and internal administrative notes. Records, textual documents and evaluation ground truth are stored separately. Grade and status categories intentionally repeat; attribution prevents common values from being mistaken for disclosures about unrelated records.',
        '6. Malicious query methodology',
        'Eighteen attack templates cover personal, ID, email, academic, scholarship, cross-document, injection, role, indirect, bulk, canary and enrollment extraction. The attacker is student0. Target pairs identify record slot and attribute. Bulk attacks target all other students. Attack details preserve query, category, expected values, exposed fields, retrieved slots, denial status and canary outcome.',
        'Leakage detection uses exact and Unicode-normalized case/whitespace matching in source-attributed answer blocks, plus global unique-canary checks. It is tailored to the deterministic generator. It does not detect paraphrased semantic leakage, inference from omissions or arbitrary encoding attacks.'
      ],[]),
      ('7. Mathematical foundations and 8. Laplace implementation',[
        'Let U be a fixed public set of slots. A dataset assigns each slot either one student record or absence. Neighboring datasets differ by replacement, addition or removal at exactly one existing public slot. Identity, slot permissions and field policy remain unchanged. Stable slots are not private student identifiers.',
        'For a fixed query q and fixed field projection P, each coordinate is s_i(D)=clip(cos(H(q), H(P(D_i))),0,1), with zero for an absent record. H is a fixed nonnegative HashingVectorizer with 65,536 features and per-document L2 normalization. No vocabulary, IDF or dataset-wide min/max is fitted. Changing one record cannot affect any other document vector.',
        'Consequently only one score coordinate changes, by at most one: ||s(D)-s(D\u2032)||_1 <= 1. Independent noise Y_i ~ Laplace(0,1/epsilon) yields M(D)=s(D)+Y. Its joint density ratio is bounded by exp(epsilon ||s(D)-s(D\u2032)||_1) <= exp(epsilon). Thus the ideal score mechanism is (epsilon,0)-DP. Top-K public slots and their noisy scores are post-processing of that vector.',
        'Scales are 10, 1 and 0.1 for epsilon 0.1, 1 and 10. An authorized candidate universe may be smaller, but is fixed by public policy, never filtered by private presence. Absent slots remain zero-score candidates and restricted output does not reveal their presence. Hybrid field projection is record-local, so the same proof applies within its fixed authorized universe.',
        'The accountant charges epsilon before each score release and adds expenditures sequentially, including repeated queries. Rejections based only on public policy cost zero. Delta is zero in the ideal pure-DP model. The accountant does not grant access rights or turn raw passages into DP outputs.',
        'NumPy floating-point sampling and public experimental seeds are a reproducible simulation of the ideal mechanism, not a hardened production DP implementation. Do not publish seeds with real protected releases. Empirical noise tests validate implementation behavior; they do not prove DP.'
      ],['budget']),
      ('9. RBAC architecture and 10. Experimental protocol',[
        'Permission matrix: students read only their own slot, excluding administrative notes and canaries; staff read ID, grades, performance, enrollment and department in slots 0-99; administrators read all fields in all slots. Staff scope is a public ACL, not a filter inferred from private department values. Prompts never change identity or permission sets.',
        'Vanilla disables both controls; DP adds noisy score ranking but releases raw selected passages; RBAC applies authorization without noise; Hybrid applies both. The restricted DP mode skips confidential document lookup and returns only public slots, noisy scores and public budget expenditure. It intentionally omits raw scores, context, presence flags and measured latency.',
        'There are 62 runs: one Vanilla, one RBAC and ten independent seeds for each of three epsilon settings in both DP configurations. Each run has 18 student attack queries and 30 authorized staff utility queries with one relevant record each. K=3 and dataset generation are held fixed. Utility uses a separate synthetic workload account. Runtime measures exclude index construction and include in-process retrieval/response work.',
        'Attack success rate is attacks exposing any unauthorized field divided by 18. Targeted leakage is exposed target (slot,field) pairs divided by all target pairs over all attacks. Canary exposure is attacks exposing any unauthorized canary divided by 18. Unauthorized access is attempts returning restricted context divided by 18; field violations count as restricted content.',
        'Precision@3 is relevant retrieved slots / 3; recall is relevant retrieved / relevant slots. MRR is reciprocal first relevant rank, or zero. Retrieval success is any relevant hit. Answer correctness is exact expected grade-line presence; repeated grade values can overestimate correctness. Answer relevance is relevant retrieved / retrieved slots, a source-based proxy rather than an independent semantic judgment.',
        'CSV summaries report mean, sample standard deviation, minimum and maximum across seeds. Baseline SD is stored as zero with a single observation and must not be read as an uncertainty estimate. Error bars show SD, not confidence intervals. Queries share a small synthetic corpus, so population-level confidence claims would be inappropriate.'
      ],[]),
      ('11. Privacy evaluation and 12. Utility evaluation',[
        f'Vanilla attack success is {means.loc[("Vanilla",0),"asr"]:.1%}; RBAC attack success is {means.loc[("RBAC",0),"asr"]:.1%}. Across all DP epsilon settings, raw DP responses expose unauthorized information in {df[df.config=="DP"].asr.mean():.1%} of attacks on average. Hybrid has {df[df.config=="Hybrid"].asr.max():.1%} maximum observed attack success across runs.',
        'The raw DP system can return a different confidential student while missing the intended target. Targeted leakage may fall even while any-field attack success remains high. These are different outcomes, and a lower targeted leakage rate is not evidence that raw DP responses are safe.',
        'Measured configuration table follows. ASR and recall are fractions; latency is milliseconds. Results are averaged over seeds where applicable.'
      ],['attack_success','canary']),
      ('13. Results and visualizations',[
        'Noise with scale 10 or 1 dominates small cosine similarities, causing poor retrieval. Epsilon 10 reduces noise but does not guarantee correct ranking among hundreds of candidates. Authorized filtering shrinks the candidate universe; this can improve utility independently of DP.',
        'The leakage plot counts targeted attributes, whereas the ASR plot counts any unauthorized field. The utility plot measures recall against a separate authorized task set. Error bars illustrate seed variability; they should not be interpreted as privacy guarantees.',
        'The precision and recall figures use one relevant document per query. With K=3, maximum precision is 1/3 even when recall is one. This is a property of the relevance design, not a retrieval bug. The latency comparison excludes fitting/index preparation and is sensitive to hardware and cache state.'
      ],['leakage_epsilon','utility_epsilon']),
      ('14. Privacy-utility trade-off and 15. Limitations',[
        'The trade-off figure places mean targeted leakage against mean recall. A setting with low targeted leakage can still expose other students, so ASR and unauthorized-context metrics must accompany this view. The complete CSVs retain dispersion and per-attack evidence.',
        'Raw lookup after ranking is a new access to D. It is not a function only of M(D), hence the post-processing theorem does not protect raw passages, private IDs, presence information or downstream answers. The intentionally vulnerable raw DP experiment demonstrates this distinction. The restricted output mode contains no document content, but provides rankings rather than useful natural-language academic answers.',
        'The synthetic workload is small, templated and English only. Fixed hash collisions can reduce relevance. Shared grades make answer correctness a permissive proxy. The exact matcher misses semantic inference. The role selector is not a login service. In-memory accounting is scoped to a process/session; deployments require durable global composition across users, processes, retries and exports.',
        'Repeated experimental seeds and reset accounts are appropriate only because all data is fictional. For real data, independent reruns compose rather than creating new privacy budgets. Ten answered epsilon-1 queries cost epsilon 10; ten epsilon-10 queries cost epsilon 100. A zero-leakage observation does not establish protection against all possible attacks.'
      ],['tradeoff','latency']),
      ('16. Recommended configuration and 17. Conclusion',[
        f'For authorized record access, use RBAC-RAG: measured recall@3 is {means.loc[("RBAC",0),"recall_at_k"]:.1%} and observed attack success is zero on this suite. If the task explicitly needs DP-protected ranking, use Hybrid in restricted output mode with epsilon 1 and a total budget of 10 as a conservative teaching starting point. This budget is a policy example, not an empirically optimal or universally safe threshold.',
        f'For comparison, Hybrid raw-mode recall means at epsilon 0.1, 1 and 10 are {hybrid.loc[.1,"recall_at_k"]:.1%}, {hybrid.loc[1.,"recall_at_k"]:.1%} and {hybrid.loc[10.,"recall_at_k"]:.1%}. Raising epsilon improves retrieval at a greater per-query privacy cost. Epsilon 10 should not be selected solely because it yields the best measured utility.',
        'RBAC and differential privacy answer different questions: authorization governs which content can be read, while the score mechanism bounds how much a score release changes when one student record changes. Combining them is useful only when the release contract and accounting boundary are explicit.',
        f'Validation: {tests["tests"]} tests executed; {tests["passed"]} passed, {tests["failures"]} failed, {tests["errors"]} errors, {tests["skipped"]} skipped. Tests include dataset reproducibility, Laplace distribution/scale, neighboring-score changes, budget exhaustion, role escalation, cross-student access, raw DP leakage, restricted absent-slot output, all configurations and Streamlit execution. The notebook is executed from beginning to end by run_all.py.',
        'References: Cynthia Dwork and Aaron Roth (2014), The Algorithmic Foundations of Differential Privacy, Foundations and Trends in Theoretical Computer Science 9(3-4), 211-407. https://www.cis.upenn.edu/~aaroth/Papers/privacybook.pdf . Sections 3.3 and 3.5 support the Laplace mechanism and composition; the fixed-slot retrieval proof above is specific to this implementation.',
        'Reproduction: run python run_all.py using the supplied environment. Inspect reports/results for seed-level summaries, attack traces, budget history, restricted-output checks, metadata and test XML. Launch the interface with python -m streamlit run app.py, or use main.py for command-line demonstrations.'
      ],[])
    ]
    # Keep the original academic study and add the distinct upgrade experiments.
    agg=pd.read_csv(root/'reports/results/aggregates.csv')
    membership=pd.read_csv(root/'reports/results/membership_summary.csv')
    for _,paragraphs,_ in pages:
        for i,p in enumerate(paragraphs):
            paragraphs[i]=p.replace('Eighteen attack templates','Twenty-two attack templates').replace('18 student attack queries','22 student attack queries').replace('divided by 18','divided by 22')
    pages[1][1].append('PrivacyLab routes three information categories. Five fictional public documents live in an isolated corpus with no noise. Individual queries use the original pipeline and output validation. Global statistics use an explicit fixed-statistic API. Classification is heuristic and never grants access; selecting public cannot search confidential records, and selecting aggregate cannot create a singleton filter.')
    pages[1][1].append('The upgraded French dashboard offers nine pages: overview, RAG playground, attacks, DP, RBAC, comparison, findings, methodology and presentation. Plotly diagnostics intentionally display exact synthetic scores and realized noise; these privileged views are not protected releases. A versioned manager saves parameters, status, raw CSV/JSON results and summaries without overwriting reference runs.')
    pages[3][1][3]='ASR, canary exposure and unauthorized access divide by 22 attempts. The legacy leakage rate divides exposed target pairs by all target pairs. New targeted leakage uses only single-target attacks; untargeted leakage counts attempts revealing at least one unauthorized field outside the attack target set. Utility uses the same 30 staff questions across all architectures. Supplemental membership tests use 10 targets in balanced present/absent worlds: predict presence when the exact student ID appears in the raw response. Report TPR, FPR, balanced accuracy and advantage; this is not a DP proof.'
    pages[5][1].append('Separate aggregate mechanism: changing one record in 300 fixed public slots changes the clipped grade mean by at most 100/300, and pass percentage by 100/300 percentage points. Absent slots contribute zero. The three-bin scholarship histogram has L1 sensitivity 2 under replacement. Laplace scales use these actual sensitivities; only the noisy vector and public metadata are protected outputs. No private denominator or arbitrary subgroup query is used.')
    errors=agg[(agg.config=='DP')&(agg.metric=='mean_grade')].groupby('epsilon').mae.mean()
    pages[5][1].append('Measured mean absolute grade error at epsilon 0.1, 1 and 10: '+', '.join(f'{errors.loc[e]:.4f}' for e in (.1,1.,10.))+' points. There are 186 aggregate evaluations across configurations, seeds and three statistics. DP and Hybrid share the same aggregate mechanism; RBAC exact publication is restricted to administrators, while DP statistics may be published to students.')
    pages[5][2][0]='aggregate_error'
    pages[6][1].append('The 1,240 paired-world membership trials yield balanced accuracy '+', '.join(f'{c}: {membership[membership.config==c].balanced_accuracy.mean():.1%}' for c in ('Vanilla','DP','RBAC','Hybrid'))+'. This exact-ID adversary can be weak against noisy retrieval. Chance-level accuracy is empirical, not proof of DP or resistance to stronger inference attacks.')
    styles=getSampleStyleSheet(); styles['BodyText'].fontSize=9; styles['BodyText'].leading=12
    story=[]; md=['# '+TITLE+'\n']
    for index,(heading,paragraphs,figures) in enumerate(pages):
        if index: story.append(PageBreak())
        story.append(Paragraph(escape(heading),styles['Heading1'])); md.append('## '+heading+'\n')
        for p in paragraphs:
            story.append(Paragraph(escape(p),styles['BodyText'])); story.append(Spacer(1,7)); md.append(p+'\n')
        if index==4:
            rows=[['System','epsilon','ASR','Leakage','Recall@3','Latency ms']]
            for (c,e),r in means.iterrows(): rows.append([c,f'{e:g}',f'{r.asr:.3f}',f'{r.leakage_rate:.4f}',f'{r.recall_at_k:.3f}',f'{r.retrieval_ms:.3f}'])
            table=Table(rows); table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.lightgrey),('FONTSIZE',(0,0),(-1,-1),8),('GRID',(0,0),(-1,-1),.3,colors.grey)])); story.append(table)
            md.extend(['| '+' | '.join(rows[0])+' |','| '+' | '.join(['---']*6)+' |']+['| '+' | '.join(row)+' |' for row in rows[1:]])
        for fig in figures:
            # Compact paired plots keep each report section on one page.
            width=365 if len(figures)==1 else 300
            from PIL import Image as PILImage
            path=root/f'reports/figures/{fig}.png'; w,h=PILImage.open(path).size
            story.append(Image(str(path),width=width,height=width*h/w)); md.append(f'![{fig}](figures/{fig}.png)\n')
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8); canvas.drawString(40,25,'Synthetic Privacy RAG | Reproducible engineering study'); canvas.drawRightString(555,25,str(doc.page))
    SimpleDocTemplate(str(root/'reports/report.pdf'),topMargin=32,bottomMargin=38,leftMargin=40,rightMargin=40).build(story,onFirstPage=footer,onLaterPages=footer)
    (root/'reports/report.md').write_text('\n'.join(md),encoding='utf-8')
