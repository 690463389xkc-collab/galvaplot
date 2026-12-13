"""Export the current figure as an Origin project (.opju).

The .opju format is not documented, so the project is made by Origin itself: GalvaPlot
writes a job file (data + how each curve looks) and a helper process drives Origin through
OriginLab's `originpro` package (Windows, Origin 2021 or later). Each sub-plot becomes one
workbook (two columns per curve, with long names and units) and one graph with the same
colours, line styles, markers, axis titles, axis ranges and legend.

    make_job(result, opts)        -> dict       (any system; needs the matplotlib figure)
    write_opju(job, path)                       (Windows + Origin; imports originpro)
    python -m galvaplot.origin_export job.json out.opju
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

JOB_FLAG = "--galvaplot-origin-export"      # frozen app: GalvaPlot.exe JOB_FLAG job.json out.opju

DASH = {"-": 0, "--": 1, ":": 2, "-.": 3}


# ------------------------------------------------------------------ text
def origin_text(s: str) -> str:
    """Matplotlib mathtext and the _{..}/^{..} shortcuts -> Origin rich text (\\+( ) / \\-( ))."""
    if not s:
        return ""
    s = str(s).replace(r"\$", "\x00")

    def math(m):
        t = m.group(1)
        for _ in range(4):                 # innermost braces first: \mathrm{Li^{+}}
            t = re.sub(r"\^\{([^{}]*)\}", r"\\+(\1)", t)
            t = re.sub(r"_\{([^{}]*)\}", r"\\-(\1)", t)
            t = re.sub(r"\\mathrm\{([^{}]*)\}", r"\1", t)
        t = re.sub(r"\^(\w)", r"\\+(\1)", t)
        t = re.sub(r"_(\w)", r"\\-(\1)", t)
        t = t.replace(r"\ ", " ").replace(r"\%", "%").replace(r"\times", "×").replace(r"\cdot", "·")
        return t.replace("{", "").replace("}", "")

    s = re.sub(r"\$([^$]*)\$", math, s)
    s = re.sub(r"\^\{([^{}]*)\}", r"\\+(\1)", s)       # shortcuts typed in curve names
    s = re.sub(r"_\{([^{}]*)\}", r"\\-(\1)", s)
    return s.replace("\x00", "$")


def split_units(label: str):
    """'Capacity (mAh g\\+(-1))' -> ('Capacity', 'mAh g\\+(-1)')."""
    m = re.match(r"^(.*?)\s*\((.*)\)\s*$", label or "")
    return (m.group(1), m.group(2)) if m else (label or "", "")


def _finite(v):
    v = float(v)
    return v if math.isfinite(v) else None


# ------------------------------------------------------------------ job (any system)
def make_job(result, opts) -> dict:
    """Everything Origin needs to redraw `result` (a figures.FigureResult)."""
    from matplotlib.colors import to_hex
    fig = result.fig
    legend, loc = None, "none"
    if result.axes and result.axes[0].get_legend() is not None:
        legend, loc = result.axes[0].get_legend(), "inside"
    elif fig.legends:
        legend, loc = fig.legends[0], "below"
    entries = []
    if legend is not None:
        for h, t in zip(legend.legend_handles, legend.get_texts()):
            if not hasattr(h, "get_color"):
                continue
            ls = h.get_linestyle()
            entries.append({"text": origin_text(t.get_text()), "color": to_hex(h.get_color()),
                            "ls": {"-": "-", "--": "--", ":": ":", "-.": "-."}.get(ls, "none"),
                            "marker": "o" if h.get_marker() not in (None, "", "None", "none", " ") else ""})
    center = None
    if loc == "inside":
        fig.canvas.draw()
        ax = result.axes[0]
        bb = legend.get_window_extent(fig.canvas.get_renderer()).transformed(ax.transAxes.inverted())
        center = [(bb.x0 + bb.x1) / 2, (bb.y0 + bb.y1) / 2]

    panels = []
    for i, p in enumerate(result.panels):
        ax = result.axes[i] if i < len(result.axes) else None
        styles = p.get("styles") or [None] * len(p["curves"])
        curves = []
        for (name, x, y), st in zip(p["curves"], styles):
            if st is None or len(x) == 0:
                continue
            curves.append({"name": origin_text(name), "x": [_finite(v) for v in x], "y": [_finite(v) for v in y],
                           **st})
        panels.append({
            "title": origin_text(p.get("title") or f"Panel {i + 1}"),
            "shown_title": origin_text(ax.get_title()) if ax is not None else "",
            "xlabel": origin_text(p.get("xlabel", "")), "ylabel": origin_text(p.get("ylabel", "")),
            "xlim": list(map(float, ax.get_xlim())) if ax is not None else None,
            "ylim": list(map(float, ax.get_ylim())) if ax is not None else None,
            "curves": curves})
    return {"version": 1, "panels": panels, "legend": entries, "legend_loc": loc, "legend_center": center,
            "footnote": origin_text((opts.get("footnote") or "").strip()), "font_size": float(opts.get("font_size", 14))}


def legend_plots(curves, entries):
    """[(plot index starting at 1, text)]: each legend entry points at the first curve drawn like it
    (same colour and line style, then same colour only); entries with no such curve are left out."""
    out = []
    for e in entries:
        hit = next((k for k, c in enumerate(curves) if c["color"] == e["color"] and c["ls"] == e["ls"]
                    and bool(c["marker"]) == bool(e["marker"])), None)
        if hit is None:
            hit = next((k for k, c in enumerate(curves) if c["color"] == e["color"]), None)
        if hit is not None:
            out.append((hit + 1, e["text"]))
    return out


# ------------------------------------------------------------------ Origin side (Windows)
def _lt_str(s: str) -> str:
    return s.replace('"', "'")


def write_opju(job: dict, path: str, log=print) -> None:
    import originpro as op               # Windows only; needs Origin 2021+

    def hook(exctype, value, tb):        # never leave a hidden Origin running
        if op and op.oext:
            op.exit()
        sys.__excepthook__(exctype, value, tb)
    if op and op.oext:
        sys.excepthook = hook
    op.set_show(False)
    try:
        op.new()                          # empty project
        for i, p in enumerate(job["panels"]):
            if not p["curves"]:
                continue
            short = f"P{i + 1}"
            xname, xunit = split_units(p["xlabel"])
            yname, yunit = split_units(p["ylabel"])
            wks = op.new_sheet("w", lname=p["title"])
            col = 0
            for c in p["curves"]:
                wks.from_list(col, c["x"], lname=xname, units=xunit, comments=c["name"], axis="X")
                wks.from_list(col + 1, c["y"], lname=yname, units=yunit, comments=c["name"], axis="Y")
                col += 2
            gp = op.new_graph(template="line", lname=p["title"])
            gl = gp[0]
            for k, c in enumerate(p["curves"]):
                kind = "l" if not c["marker"] else ("s" if c["ls"] == "none" else "y")
                plot = gl.add_plot(wks, coly=2 * k + 1, colx=2 * k, type=kind)
                plot.color = c["color"]
                if c["ls"] != "none":
                    plot.set_cmd(f"-d {DASH.get(c['ls'], 0)}")
                    plot.set_float("line.width", max(0.5, c["lw"]))
                if c["marker"]:
                    plot.symbol_kind = 2                       # circle
                    plot.symbol_size = max(3.0, c["ms"] * 1.1)
                    plot.set_cmd(f"-kf {0 if c['filled'] else 1}")   # interior: 0 solid, 1 open (white)
            gl.axis("x").title = p["xlabel"]
            gl.axis("y").title = p["ylabel"]
            if p.get("xlim"):
                gl.set_xlim(*p["xlim"])
            if p.get("ylim"):
                gl.set_ylim(*p["ylim"])
            items = legend_plots(p["curves"], job.get("legend") or [])
            gl.lt_exec("legend -r")
            lg = gl.label("Legend")
            if lg is not None:
                if items:
                    lg.text = "\n".join(f"\\l({n}) {t}" for n, t in items)
                    if job.get("legend_loc") == "inside" and job.get("legend_center") and p.get("xlim") and p.get("ylim"):
                        (x0, x1), (y0, y1), (fx, fy) = p["xlim"], p["ylim"], job["legend_center"]
                        lg.set_float("x", x0 + fx * (x1 - x0))
                        lg.set_float("y", y0 + fy * (y1 - y0))
                else:
                    gl.lt_exec("legend.show = 0")
            if p.get("shown_title"):
                gl.lt_exec(f'label -s -sa -n ptitle "{_lt_str(p["shown_title"])}"')
                if p.get("xlim") and p.get("ylim"):
                    (x0, x1), (y0, y1) = p["xlim"], p["ylim"]
                    t = gl.label("ptitle")
                    if t is not None:
                        t.set_float("x", (x0 + x1) / 2)
                        t.set_float("y", y1 + 0.06 * (y1 - y0))
            log(f"panel {i + 1}: {len(p['curves'])} curves")
        if job.get("footnote"):
            nb = op.new_notes("Test conditions")
            nb.append(job["footnote"])
        if not op.save(os.path.abspath(path)):
            raise RuntimeError("Origin could not save " + path)
    finally:
        op.exit()


# ------------------------------------------------------------------ running it
def _origin_versions(winreg):
    """Version numbers of the Origin entries in the registry ('Origin 9.8' -> 9.8)."""
    out = []
    for hive, sub in ((winreg.HKEY_CURRENT_USER, r"SOFTWARE\OriginLab"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\OriginLab"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\OriginLab")):
        try:
            with winreg.OpenKey(hive, sub) as k:
                i = 0
                while True:
                    m = re.match(r"Origin\s+(\d+(?:\.\d+)?)", winreg.EnumKey(k, i))
                    if m:
                        out.append(float(m.group(1)))
                    i += 1
        except OSError:
            continue
    return out


def origin_installed() -> bool:
    """Windows with Origin's automation server registered and, if the registry says which
    version, Origin 2021 (9.8) or later -- what originpro needs. Does not start Origin."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, "Origin.ApplicationSI").Close()
    except (ImportError, OSError):
        return False
    versions = _origin_versions(winreg)
    return not versions or max(versions) >= 9.8


def helper_command(job_path: str, out_path: str) -> list:
    """Command that runs write_opju in a separate process (frozen app or source)."""
    if getattr(sys, "frozen", False):
        return [sys.executable, JOB_FLAG, job_path, out_path]
    return [sys.executable, "-m", "galvaplot.origin_export", job_path, out_path]


def write_job(result, opts, job_path: str) -> None:
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump(make_job(result, opts), f, ensure_ascii=False)


def log_path(job_path: str) -> str:
    return job_path + ".log"


def run_job_file(job_path: str, out_path: str) -> int:
    """Helper process: make the project; the outcome goes to job_path + '.log' (a windowed
    frozen app has no console): 'OK' on the first line, or the error."""
    lines = []
    for name in ("stdout", "stderr"):               # windowed frozen app: no console streams
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w"))
    try:
        with open(job_path, encoding="utf-8") as f:
            job = json.load(f)
        write_opju(job, out_path, log=lines.append)
        lines.insert(0, "OK")
        code = 0
    except Exception as e:
        lines.insert(0, f"ERROR {type(e).__name__}: {e}")
        code = 1
    with open(log_path(job_path), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return code


def read_log(job_path: str) -> str:
    try:
        with open(log_path(job_path), encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("usage: python -m galvaplot.origin_export job.json out.opju", file=sys.stderr)
        sys.exit(2)
    code = run_job_file(sys.argv[1], sys.argv[2])
    print(read_log(sys.argv[1]))
    sys.exit(code)
