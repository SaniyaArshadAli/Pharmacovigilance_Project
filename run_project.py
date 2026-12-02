"""Run the whole project with one command: notebook, then report, then slides.

    python run_project.py

The notebook cells run in this ordinary Python process, so no Jupyter kernel is needed. Their outputs are saved back
into the notebook. Opening the notebook and choosing "Run All" gives the same results.
"""
import ast
import base64
import contextlib
import io
import linecache
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
import nbformat  # noqa: E402
from nbformat.v4 import new_output  # noqa: E402

NOTEBOOK = 'Warfarin_Signal_MiniProject.ipynb'


def run_notebook(path):
    notebook = nbformat.read(path, 4)
    namespace, count = {'__name__': '__main__'}, 0
    for index, cell in enumerate(notebook.cells):
        if cell.cell_type != 'code':
            continue
        count += 1
        outputs, printed = [], io.StringIO()

        def show(*args, **kwargs):
            for number in plt.get_fignums():
                png = io.BytesIO()
                plt.figure(number).savefig(png, format='png', bbox_inches='tight')
                data = {'image/png': base64.b64encode(png.getvalue()).decode()}
                outputs.append(new_output('display_data', data=data))
            plt.close('all')

        plt.show = show
        name = f'cell{index}'
        # lets inspect.getsource() read functions defined in a cell (the rule lock needs this)
        linecache.cache[name] = (len(cell.source), None, io.StringIO(cell.source + '\n').readlines(), name)
        tree = ast.parse(cell.source)
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        value = None
        with contextlib.redirect_stdout(printed):
            exec(compile(tree, name, 'exec'), namespace)
            if last is not None:
                value = eval(compile(ast.Expression(last.value), name, 'eval'), namespace)
        if printed.getvalue():
            outputs.insert(0, new_output('stream', name='stdout', text=printed.getvalue()))
        if value is not None:
            data = {'text/plain': repr(value)}
            if hasattr(value, '_repr_html_') and value._repr_html_():
                data['text/html'] = value._repr_html_()
            outputs.append(new_output('execute_result', data=data, execution_count=count))
        cell.outputs, cell.execution_count = outputs, count
        print(f'  notebook cell {count} done', flush=True)
    nbformat.write(notebook, path)


if __name__ == '__main__':
    os.chdir(Path(__file__).resolve().parent)
    run_notebook(NOTEBOOK)
    for script in ('make_report.py', 'make_slides.py'):
        subprocess.run([sys.executable, script], check=True)
