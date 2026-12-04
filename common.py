from pathlib import Path
import pandas as pd


def table(frame):
    """Render a small dataframe as a Markdown table without extra libraries."""
    def clean(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(map(clean, frame.columns)) + ' |',
                      '| ' + ' | '.join(['---'] * len(frame.columns)) + ' |'] +
                     ['| ' + ' | '.join(map(clean, row)) + ' |' for row in frame.itertuples(index=False, name=None)])


def report(part, blocks):
    """Save computed results as text for README assembly."""
    Path('outputs').mkdir(exist_ok=True)
    Path(f'outputs/report_{part}.md').write_text('\n\n'.join(str(b) for b in blocks) + '\n', encoding='utf-8')
