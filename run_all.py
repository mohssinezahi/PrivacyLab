import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ['MPLCONFIGDIR']=str(ROOT/'.matplotlib')
os.environ['IPYTHONDIR']=str(ROOT/'.ipython')
os.environ['JUPYTER_RUNTIME_DIR']=str(ROOT/'.jupyter/runtime')

def main():
    from rag.experiments import run
    from rag.visualization import plots
    from rag.reporting import notebook, report
    from rag.research import run_research
    print('Running tests',flush=True)
    subprocess.run([sys.executable,'-m','pytest','-q','--junitxml=reports/results/tests.xml'],check=True)
    print('Running 62 experimental configurations/seeds',flush=True); run(ROOT); run_research(ROOT); plots(ROOT)
    print('Executing notebook',flush=True); notebook(ROOT)
    print('Generating report',flush=True); report(ROOT)
    from pypdf import PdfReader
    print('PDF pages:',len(PdfReader(ROOT/'reports/report.pdf').pages),flush=True)
    subprocess.run([sys.executable,'main.py','--config','Hybrid','--query','STU0000 grades'],check=True)
    from validate import validate
    validate(ROOT)
    print('All stages completed',flush=True)

if __name__=='__main__': main()
