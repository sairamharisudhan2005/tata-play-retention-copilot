"""Assemble the README from actual execution reports, without inventing missing results."""
from pathlib import Path
import importlib.metadata as metadata
import platform


def make_readme():
    """Write the required README sections in order."""
    parts = {'A': ['a'], 'B': ['b'], 'C': ['c'], 'D': ['d_tickets', 'd_rag', 'd_briefs']}
    lines = ['# Tata Play Subscriber Retention & Support Copilot', '## Overview', 'A fictional, synthetic-data capstone. The pipeline cleans subscriber records, predicts April 2026 churn using information available by March 31, segments accounts, estimates revenue at risk and uses an offline mock model for ticket handling and grounded retention briefs. No real Tata Play policy, pricing or subscriber data is used.', '## Reproduce', 'Use Python 3.11 or 3.12. Run these commands from the repository root in order (Windows PowerShell; on macOS/Linux activate with `source .venv/bin/activate`). The ONNX embedding model requires a one-time download.', '1. `python -m venv .venv`', '2. `.\\.venv\\Scripts\\Activate.ps1`', '3. `python -m pip install -r requirements.txt`', '4. `python generate_data.py`', '5. `python part_a.py`', '6. `python part_b.py`', '7. `python part_c.py`', '8. `python tickets.py`', '9. `python policy_retrieval.py`', '10. `python copilot.py`', '11. `python build_readme.py`', '12. `python -m pip freeze > requirements.txt`', 'The provided pins are from the assignment. Record the actual environment after reproducing; do not treat reference numbers as measured results.']
    versions=[]
    for package in ['pandas','numpy','scikit-learn','joblib','pydantic','langchain-core','chromadb']:
        try: versions.append(f'{package} {metadata.version(package)}')
        except metadata.PackageNotFoundError: versions.append(f'{package} unavailable')
    lines.append('README assembly environment: Python '+platform.python_version()+'; '+', '.join(versions)+'.')
    for part, reports in parts.items():
        lines.append('## Part '+part)
        for report in reports:
            path=Path(f'outputs/report_{report}.md')
            if path.exists(): lines.append(path.read_text(encoding='utf-8').strip())
            else: lines.append(f'**Not verified:** {report} has no execution report yet. Run the corresponding script and rebuild the README before submitting.')
    lines.extend(['## Limitations and Next Steps','- Synthetic data and mock policies cannot establish real-world effectiveness.','- A single observation window cannot test drift or future generalisation.','- The offline mock is deterministic and does not reflect all real model failures.','- The priority list uses a test set with known outcomes; a prospective trial is needed.','- The embedding rejection threshold has a narrow expected margin and needs independent calibration.','- Offer eligibility also depends on consent, previous offers and approval, which are not in the dataset.','- AI assistance was used to prepare this implementation; review it and follow programme disclosure rules.'])
    Path('README.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')


if __name__ == '__main__':
    make_readme()
