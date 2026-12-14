#!/usr/bin/env python3
"""
Verify the lab provider's "Tools installed" list, item by item.

Usage (inside the lab VM):
    python3 verify_claims.py

It asks for the MySQL root password (from the lab provider's sheet) - nothing is stored.
Output: lab-report/claims-report.md  (share with the lab provider)
Standard library only.
"""

import getpass
import glob
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

# ============================================================================
# The provider's claimed list - change here if they send an updated list
# ============================================================================
PY = shutil.which("python3") or sys.executable

PYTHON_PACKAGES = [          # (name in their list, import name)   # <- change
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("Matplotlib", "matplotlib"),
    ("Seaborn", "seaborn"),
    ("Spacy", "spacy"),
    ("Nltk", "nltk"),
    ("Huggingface", "huggingface_hub"),
    ("Transformers", "transformers"),
    ("Streamlit", "streamlit"),
    ("Langchain", "langchain"),
    ("Chromadb", "chromadb"),
]

STS_GLOBS = ["/opt/sts*/SpringToolSuite4", "/opt/*/sts*/SpringToolSuite4",
             os.path.expanduser("~/sts*/SpringToolSuite4")]        # <- change
MYSQL_USER = "root"                                              # <- change
# ============================================================================

ROWS = []
OK, MISSING, PARTIAL = "VERIFIED", "MISSING", "PARTIAL"


def run(cmd, timeout=60, env=None):
    exe = shutil.which(cmd[0]) if not os.path.isabs(cmd[0]) else cmd[0]
    if not exe:
        return -1, "not found"
    try:
        p = subprocess.run([exe] + cmd[1:], capture_output=True, text=True, timeout=timeout,
                           env=env, errors="replace")
        return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()
    except subprocess.TimeoutExpired:
        return -1, f"timed out after {timeout}s"


def first(text, pattern=r"\d+(?:\.\d+)+"):
    m = re.search(pattern, text)
    if m and m.groups() and m.group(m.lastindex or 1):
        return m.group(m.lastindex or 1)
    return m.group(0) if m else text.splitlines()[0][:80] if text else ""


def add(item, status, detail, fix=""):
    ROWS.append((item, status, detail.replace("|", "/"), fix))
    icon = {OK: "[OK]  ", MISSING: "[MISS]", PARTIAL: "[PART]"}[status]
    print(f"  {icon} {item}: {detail}")


def tool(item, cmd, fix, pattern=r"\d+(?:\.\d+)+"):
    code, out = run(cmd)
    if code == -1:
        add(item, MISSING, "not installed / not on PATH", fix)
        return None
    add(item, OK, f"version {first(out, pattern)}")
    return out


def main():
    print("Verifying the lab provider's tool list\n")

    tool("VSCode", ["code", "--version"], "Install VS Code")

    code, out = run([PY, "--version"])
    add("Python", OK if code == 0 else MISSING, out or "not installed", "Install Python 3")
    for label, mod in PYTHON_PACKAGES:
        code, out = run([PY, "-c", f"import {mod} as m; print('VER=' + str(getattr(m, '__version__', 'installed')))"],
                        timeout=180)
        ver = re.search(r"VER=(\S+)", out)
        if code == 0 and ver:
            add(f"Python: {label}", OK, f"version {ver.group(1)}")
        else:
            err = out.splitlines()[-1] if out else "import failed"
            add(f"Python: {label}", MISSING, err[:100], f"pip install {mod.replace('_', '-')}")
    code, _ = run([PY, "-c", "import spacy; spacy.load('en_core_web_sm')"], timeout=120)
    if any(r[0] == "Python: Spacy" and r[1] == OK for r in ROWS):
        add("Python: Spacy English model", OK if code == 0 else PARTIAL,
            "en_core_web_sm loads" if code == 0 else "spaCy installed but no English model",
            "python3 -m spacy download en_core_web_sm")
    if any(r[0] == "Python: Transformers" and r[1] == OK for r in ROWS):
        code, _ = run([PY, "-c", "import torch"], timeout=120)
        add("Python: Transformers backend (PyTorch)", OK if code == 0 else PARTIAL,
            "torch installed" if code == 0 else "no PyTorch - Transformers can't run models",
            "pip install torch --index-url https://download.pytorch.org/whl/cpu")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:   # actually create a venv, not just --help
        code, out = run([PY, "-m", "venv", os.path.join(tmp, "v")], timeout=120)
    add("Python: venv (needed for projects)", OK if code == 0 else MISSING,
        "creates a virtual env" if code == 0 else "python3 -m venv fails (ensurepip / python3-venv missing)",
        "sudo apt install -y python3.10-venv")

    # Ollama: CLI + server + at least one model
    if tool("Ollama", ["ollama", "--version"], "Install Ollama"):
        try:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with opener.open("http://localhost:11434/api/tags", timeout=5) as r:
                import json
                models = [m["name"] for m in json.loads(r.read()).get("models", [])]
            add("Ollama: model pulled", OK if models else PARTIAL,
                ", ".join(models) if models else "server up but no model pulled",
                "ollama pull llama3.2:3b")
        except Exception as e:
            add("Ollama: server running", PARTIAL, f"not reachable: {e}", "sudo systemctl start ollama")

    out = tool("Jupyter Notebook", ["jupyter", "--version"], "pip install notebook", r"notebook\s*:\s*([\d.]+)")
    if out is None:
        code, out = run([PY, "-m", "notebook", "--version"])
        if code == 0:
            ROWS.pop()
            add("Jupyter Notebook", OK, f"version {first(out)} (python3 -m notebook)")

    if tool("Docker", ["docker", "--version"], "Install Docker"):
        code, out = run(["docker", "info"], timeout=30)
        add("Docker: usable without sudo", OK if code == 0 else PARTIAL,
            "docker info OK" if code == 0 else first(out, r"(?i)(permission denied|cannot connect|failed to connect)"),
            "sudo usermod -aG docker $USER, then log out and in")

    # MySQL server + root login + Workbench
    tool("MySQL client", ["mysql", "--version"], "sudo apt install mysql-client")
    if shutil.which("mysql"):
        pwd = os.environ.get("MYSQL_PASSWORD") or getpass.getpass(
            f"\nMySQL {MYSQL_USER} password from the lab sheet (Enter to skip): ")
        if pwd:
            env = dict(os.environ, MYSQL_PWD=pwd)     # keeps the password off the command line
            code, out = run(["mysql", "-u", MYSQL_USER, "-h", "127.0.0.1", "-N", "-e", "SELECT VERSION()"],
                            env=env, timeout=20)
            add("MySQL server: root login", OK if code == 0 else MISSING,
                f"server {out}" if code == 0 else out.splitlines()[-1][:100],
                "Check MySQL service is running and the root password on the sheet")
        else:
            add("MySQL server: root login", PARTIAL, "skipped (no password entered)")
    wb = shutil.which("mysql-workbench") or (glob.glob("/usr/bin/mysql-workbench*") or [None])[0] \
        or (glob.glob("/snap/bin/mysql-workbench*") or [None])[0]
    add("MySQL Workbench", OK if wb else MISSING, wb or "not found", "Install MySQL Workbench")

    out = tool("OpenJDK 21: java", ["java", "-version"], "Install openjdk-21-jdk", r'version "([\d.]+)')
    if out and not re.search(r'version "21', out):
        ROWS.pop()
        found = first(out, r'version "([\d.]+)')
        add("OpenJDK 21: java", PARTIAL, f"found {found}, not 21",
            "sudo update-alternatives --config java")
    code, out = run(["javac", "-version"])
    if code == -1:
        add("OpenJDK 21: javac", MISSING, "javac not found (JRE only?)", "sudo apt install openjdk-21-jdk")
    else:
        ok = re.search(r"javac 21", out)
        add("OpenJDK 21: javac", OK if ok else PARTIAL, first(out, r"javac [\d._]+"),
            "" if ok else "sudo update-alternatives --config javac  (pick JDK 21)")

    tool("Maven", ["mvn", "-v"], "sudo apt install maven", r"Apache Maven ([\d.]+)")

    sts = shutil.which("SpringToolSuite4") or next((p for g in STS_GLOBS for p in glob.glob(g)), None)
    add("STS4", OK if sts else MISSING, sts or "not found", "Install Spring Tool Suite 4")

    tool("Nodejs", ["node", "--version"], "Install Node.js 20+")

    chrome = next((c for c in ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]
                   if shutil.which(c)), None)
    if chrome:
        tool("Chrome", [chrome, "--version"], "")
    else:
        add("Chrome", MISSING, "not found", "Install Google Chrome")

    tool("Git", ["git", "--version"], "sudo apt install git")

    # ---- report ----
    n = {s: sum(r[1] == s for r in ROWS) for s in (OK, PARTIAL, MISSING)}
    verdict = "ALL CLAIMS VERIFIED" if n[PARTIAL] == n[MISSING] == 0 else "GAPS AGAINST CLAIMED LIST"
    out = Path("lab-report")
    out.mkdir(exist_ok=True)
    L = [f"# Lab tool list verification - {datetime.now():%Y-%m-%d %H:%M}", "",
         f"**{verdict}** | {n[OK]} verified, {n[PARTIAL]} partial, {n[MISSING]} missing", ""]
    gaps = [r for r in ROWS if r[1] != OK]
    if gaps:
        L += ["## Gaps to fix", "", "| Item | Status | What we saw | Fix |", "|---|---|---|---|"]
        L += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in gaps] + [""]
    L += ["## All items", "", "| Item | Status | Detail |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c} |" for a, b, c, _ in ROWS]
    (out / "claims-report.md").write_text("\n".join(L), encoding="utf-8")
    print(f"\n{'=' * 60}\n{verdict}: {n[OK]} verified, {n[PARTIAL]} partial, {n[MISSING]} missing")
    print("Report: lab-report/claims-report.md")


if __name__ == "__main__":
    main()
