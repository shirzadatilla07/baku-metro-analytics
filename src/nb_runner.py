"""
Mini notebook icraçısı: (markdown / code) hüceyrələrini ardıcıl icra edir, stdout, son ifadənin nəticəsini və
matplotlib şəkillərini tutur və nbformat-4 .ipynb faylı yazır (Jupyter quraşdırılmayıbsa belə).
Jupyter varsa:  jupyter nbconvert --to notebook --execute notebooks/baku_metro_analysis.ipynb
"""
import ast
import base64
import contextlib
import io
import json
import sys
import traceback
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def _lines(text):
    return text.splitlines(keepends=True)


def run_cells(cells, workdir: Path, out_path: Path):
    ns = {"__name__": "__main__"}
    import os
    os.chdir(workdir)
    nb_cells, count = [], 0
    for kind, src in cells:
        src = src.strip("\n")
        if kind == "md":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": _lines(src)})
            continue
        count += 1
        outputs = []
        buf = io.StringIO()
        result = None
        try:
            tree = ast.parse(src)
            last = None
            if tree.body and isinstance(tree.body[-1], ast.Expr):
                last = ast.Expression(tree.body.pop().value)
            with contextlib.redirect_stdout(buf):
                exec(compile(tree, f"<cell {count}>", "exec"), ns)
                if last is not None:
                    result = eval(compile(last, f"<cell {count}>", "eval"), ns)
        except Exception:
            tb = traceback.format_exc()
            print(f"HATA hüceyrə {count}:\n{tb}", file=sys.stderr)
            outputs.append({"output_type": "error", "ename": "Error", "evalue": "see traceback", "traceback": _lines(tb)})
            nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "source": _lines(src), "outputs": outputs})
            json.dump(_nb(nb_cells), open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            raise
        text = buf.getvalue()
        if text:
            outputs.append({"output_type": "stream", "name": "stdout", "text": _lines(text)})
        for num in plt.get_fignums():
            b = io.BytesIO()
            plt.figure(num).savefig(b, format="png", dpi=110, facecolor="white", bbox_inches="tight")
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
            plt.close(num)
        if result is not None:
            data = {"text/plain": _lines(repr(result))}
            if hasattr(result, "_repr_html_"):
                data["text/html"] = _lines(result._repr_html_())
            outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {}, "data": data})
        nb_cells.append({"cell_type": "code", "metadata": {}, "execution_count": count, "source": _lines(src), "outputs": outputs})
    json.dump(_nb(nb_cells), open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return ns


def _nb(cells):
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": sys.version.split()[0]},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }
