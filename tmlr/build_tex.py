"""Convert paper/manuscript.md into an anonymised TMLR LaTeX file (tmlr/main.tex).
Anonymisation: author block hidden by the tmlr style (no accepted/preprint option), no name, affiliation,
correspondence, declaration or repository URL in the text. Funding and competing interests go in OpenReview."""
import re
from pathlib import Path

here = Path(__file__).resolve().parent
md = (here.parent / "paper" / "manuscript.md").read_text(encoding="utf-8").splitlines()

UNI = {"\u2264": r"$\leq$", "\u2265": r"$\geq$", "\u00d7": r"$\times$", "\u2212": r"$-$", "\u2192": r"$\rightarrow$",
       "\u2248": r"$\approx$", "\u00b1": r"$\pm$", "\u03c1": r"$\rho$", "\u03c4": r"$\tau$", "\u221e": r"$\infty$",
       "\u2013": "--", "\u2014": "---", "\u2018": "`", "\u2019": "'", "\u201c": "``", "\u201d": "''",
       "\u00b7": r"$\cdot$", "\u2026": r"\ldots{}", "\u00f7": r"$\div$", "\u00a0": "~", "\u2011": "-",
       "\u03bc": r"$\mu$", "\u2192": r"$\rightarrow$", "\u00e9": r"\'e", "\u00e8": r"\`e"}

def esc(s):
    s = s.replace("\\", r"\textbackslash{}")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                 ("{", r"\{"), ("}", r"\}"), ("^", r"\^{}")):
        s = s.replace(a, b)
    s = s.replace("~", r"$\sim$").replace("<", r"$<$").replace(">", r"$>$")
    s = re.sub(r'"([^"]*)"', r"``\1''", s)
    for a, b in UNI.items(): s = s.replace(a, b)
    return s

URL = re.compile(r"(https?://[^\s)]+[^\s).,;:])")
def plain(s):
    out, last = [], 0
    for m in URL.finditer(s):
        out.append(esc(s[last:m.start()])); out.append(r"\url{" + m.group(1) + "}"); last = m.end()
    out.append(esc(s[last:])); return "".join(out)

TOK = re.compile(r"(\*\*.+?\*\*|\*[^*\s][^*]*?\*|`.+?`)")
def inline(s):
    out = []
    for part in TOK.split(s):
        if not part: continue
        if part.startswith("**") and part.endswith("**"): out.append(r"\textbf{" + inline(part[2:-2]) + "}")
        elif part.startswith("`") and part.endswith("`"): out.append(r"\texttt{" + esc(part[1:-1]) + "}")
        elif part.startswith("*") and part.endswith("*") and len(part) > 2: out.append(r"\textit{" + inline(part[1:-1]) + "}")
        else: out.append(plain(part))
    return "".join(out)

def table(rows, caption):
    hdr = [c.strip() for c in rows[0].strip().strip("|").split("|")]
    body = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows[2:]]
    n = len(hdr)
    longcol = [max(len(re.sub(r"[*`]", "", r[j])) for r in body + [hdr]) > 38 for j in range(n)]
    spec = "".join("X" if longcol[j] else "l" for j in range(n))
    use_x = any(longcol)
    size = r"\scriptsize" if n >= 8 else r"\footnotesize"
    lines = [r"\begin{table}[t]", r"\centering", size, r"\caption{" + inline(caption) + "}"]
    wrap_open = wrap_close = ""
    if not use_x and n >= 6: wrap_open, wrap_close = r"\resizebox{\linewidth}{!}{%", "}"
    lines.append(wrap_open)
    lines.append((r"\begin{tabularx}{\linewidth}{" + spec + "}") if use_x else (r"\begin{tabular}{" + spec + "}"))
    lines.append(r"\toprule"); lines.append(" & ".join(r"\textbf{" + inline(h) + "}" if not h.startswith("**") else inline(h) for h in hdr) + r" \\")
    lines.append(r"\midrule")
    for r in body: lines.append(" & ".join(inline(c) for c in r) + r" \\")
    lines.append(r"\bottomrule"); lines.append(r"\end{tabularx}" if use_x else r"\end{tabular}")
    lines.append(wrap_close); lines.append(r"\end{table}")
    return "\n".join(l for l in lines if l != "")

def figure(alt, path):
    cap = re.sub(r"^\*\*Figure \d+\.\*\*\s*", "", alt)
    return "\n".join([r"\begin{figure}[t]", r"\centering",
                      r"\includegraphics[width=\linewidth]{" + path + "}",
                      r"\caption{" + inline(cap) + "}", r"\end{figure}"])

ANON_DATA = ("All code, the frozen protocol (\\texttt{config/protocol.toml}, \\texttt{PROTOCOL.md}), the freeze record "
  "(\\texttt{freeze/freeze.json}, \\texttt{freeze/thresholds.json}), the 32 sealed scenario files with \\texttt{MANIFEST.sha256}, "
  "\\texttt{scores.json}, \\texttt{REPORT.md}, the figures and the post-hoc scripts are provided in the anonymised supplementary ZIP. "
  "The repository will be linked after the review. Code is Apache-2.0. TimesFM 3.0 weights are not redistributed and remain under "
  "Google's \\texttt{timesfm-non-commercial-license-v1.0}; TimesFM 2.5 is Apache-2.0. The OMNI2 CSV snapshot (13 MB) is not included; "
  "its SHA-256 (\\texttt{477a4730dd6a301f1728b2a5cfb54a993313911364c517f7458a2e966819a96c}) is. It can be rebuilt with "
  "\\texttt{python -m storm snapshot} from the public NASA SPDF files, although later revisions of recent values may change the hash.")

out = []; i = 0; appendix_started = False; pending_cap = None; skip_section = False; in_refs = False
title = md[0][2:].strip()
abstract, keywords = [], None
while i < len(md):
    ln = md[i]
    if ln.startswith("## "):
        h = ln[3:].strip(); skip_section = False
        if in_refs and out and out[-1] != r"\end{list}": pass
        if in_refs: out.append(r"\end{list}"); in_refs = False
        if h == "Abstract":
            j = i + 1
            while not md[j].strip(): j += 1
            abstract.append(inline(md[j])); i = j + 1; continue
        if h == "Declaration": skip_section = True; i += 1; continue
        if h == "Data and code availability":
            out.append(r"\section*{Data and code availability}"); out.append(ANON_DATA)
            skip_section = True; i += 1; continue
        if h == "References":
            out.append(r"\section*{References}"); out.append(r"\begin{list}{}{\setlength{\leftmargin}{1.5em}\setlength{\itemindent}{-1.5em}\setlength{\itemsep}{2pt}\footnotesize}")
            in_refs = True; i += 1; continue
        m = re.match(r"Appendix [A-Z]\.\s*(.*)", h)
        if m:
            if not appendix_started: out.append(r"\appendix"); appendix_started = True
            out.append(r"\section{" + inline(m.group(1)) + "}"); i += 1; continue
        out.append(r"\section{" + inline(re.sub(r"^\d+\.\s*", "", h)) + "}"); i += 1; continue
    if skip_section: i += 1; continue
    if ln.startswith("### "):
        out.append(r"\subsection{" + inline(re.sub(r"^\d+\.\d+\s*", "", ln[4:].strip())) + "}"); i += 1; continue
    if not ln.strip() or ln.startswith("# "): i += 1; continue
    if ln.startswith("![") :
        m = re.match(r"!\[(.*)\]\((.*)\)", ln); out.append(figure(m.group(1), m.group(2).replace("figures/", "figures/"))); i += 1; continue
    if ln.startswith("|"):
        rows = []
        while i < len(md) and md[i].startswith("|"): rows.append(md[i]); i += 1
        out.append(table(rows, pending_cap or "All runs, all models, as scored.")); pending_cap = None; continue
    if ln.startswith("**Keywords:**"): keywords = inline(ln); i += 1; continue
    if re.match(r"^\*\*Table \d+\.\*\*", ln): pending_cap = re.sub(r"^\*\*Table \d+\.\*\*\s*", "", ln); i += 1; continue
    if re.match(r"^(\d+\.|-) ", ln):
        num = bool(re.match(r"^\d+\.", ln)); env = "enumerate" if num else "itemize"
        items = []
        while i < len(md) and re.match(r"^(\d+\.|-) ", md[i]):
            items.append(r"\item " + inline(re.sub(r"^(\d+\.|-) ", "", md[i]))); i += 1
        out.append("\\begin{%s}\\itemsep=1pt" % env); out += items; out.append("\\end{%s}" % env); continue
    if in_refs: out.append(r"\item " + inline(ln)); i += 1; continue
    if ln.startswith("*Manuscript prepared") or ln.startswith("**Jayabrata") or ln.startswith("CapaCloud") or ln.startswith("Correspondence"): i += 1; continue
    out.append(inline(ln) + "\n"); i += 1
if in_refs: out.append(r"\end{list}")

# Figure 1 is placed right after the abstract/keywords in the source; keep document order as parsed.
body = "\n".join(out)
head = r"""\documentclass[10pt]{article}
\usepackage{tmlr}
\usepackage{hyperref}
\usepackage{url}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{tabularx}
\title{%s}
\author{\name Anonymous \email anonymous@anonymous.org \\ \addr Anonymous}
\def\month{MM}
\def\year{YYYY}
\def\openreview{\url{https://openreview.net/forum?id=XXXX}}
\begin{document}
\maketitle
\begin{abstract}
%s
\end{abstract}
%s
""" % (inline(title), "\n\n".join(abstract), (keywords or ""))
(here / "main.tex").write_text(head + body + "\n\\end{document}\n", encoding="utf-8")
print("wrote main.tex", len(head + body), "chars")
