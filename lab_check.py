#!/usr/bin/env python3
"""
PwC Full-Stack AI Pilot - Virtual Lab Readiness Check
------------------------------------------------------
One command checks every tool, runtime, network endpoint and sample app the
Day 1-6 sessions need, then writes a report to share with the lab provider.

Usage:
    python3 lab_check.py            # full check (tools + network + sample apps)
    python3 lab_check.py --quick    # tools + network only (about 1 minute)
    python3 lab_check.py --day 3    # only what Day 3 needs

Outputs (in ./lab-report/):
    lab-report.md    -> share this with the lab provider
    lab-report.json  -> same data, machine readable

Uses only the Python standard library, so it runs on a fresh VM.
"""

import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

# ============================================================================
# SETTINGS - change these values to match the programme / lab
# ============================================================================

PROGRAMME = "PwC Full-Stack AI Pilot (upGrad) - Batch 1"   # <- change: report title
LAB_NAME = "Nuvepro - Ollama with STS4 on Ubuntu 22"        # <- change: lab name shown in report

MIN_VERSIONS = {          # <- change: minimum versions the sessions need
    "python": (3, 10),   # Ubuntu 22 ships 3.10; FastAPI stack runs on it
    "node": (20, 0),      # Node 22 recommended
    "java": (21,),
    "maven": (3, 9),
    "git": (2, 30),
}

MIN_RESOURCES = {         # <- change: minimum VM resources
    "cpu_cores": 2,
    "ram_gb": 8,
    "free_disk_gb": 10,
}

TIMEOUT_NET = 8           # <- change: seconds per network check
TIMEOUT_BUILD = 600       # <- change: seconds per sample-app build

# Day plan used to group checks in the report.          # <- change: day titles
DAYS = {
    1: "Day 1 - AI-assisted dev setup (Git, GitHub, Copilot, Claude Code)",
    2: "Day 2 - Front end (React, Node, npm)",
    3: "Day 3 - Back end (Python API, Java Spring Boot, PostgreSQL)",
    4: "Day 4 - AI features (Ollama / Azure OpenAI, retrieval, tool calling)",
    5: "Day 5 - Security and deployment (audits, Docker, Azure, CI/CD)",
    6: "Day 6 - Capstone (VM resources and everything above)",
}

# Endpoints the lab firewall must allow. Any HTTP reply (even 401/404) = reachable.
ENDPOINTS = [   # (day, name, url, required?)                 # <- change: add/remove hosts
    (1, "GitHub", "https://github.com", True),
    (1, "GitHub API", "https://api.github.com", True),
    (1, "GitHub Copilot API", "https://api.githubcopilot.com", True),
    (1, "Anthropic API (Claude Code)", "https://api.anthropic.com", False),
    (1, "VS Code Marketplace", "https://marketplace.visualstudio.com", False),
    (2, "npm registry", "https://registry.npmjs.org", True),
    (3, "PyPI", "https://pypi.org/simple/", True),
    (3, "PyPI files", "https://files.pythonhosted.org", True),
    (3, "Maven Central", "https://repo.maven.apache.org/maven2/", True),
    (4, "Microsoft login (Entra ID)", "https://login.microsoftonline.com", True),
    (5, "Azure Resource Manager", "https://management.azure.com", True),
    (5, "OSV vulnerability DB", "https://api.osv.dev", False),
    (5, "Docker Hub registry", "https://registry-1.docker.io/v2/", True),
    (5, "GitHub Container Registry", "https://ghcr.io", False),
]

# CLI tools: (day, name, command, version-regex, min-version key or None, required?)
TOOLS = [                                                     # <- change: tools list
    (1, "Git", ["git", "--version"], r"(\d+)\.(\d+)", "git", True),
    (1, "GitHub CLI (gh)", ["gh", "--version"], r"(\d+)\.(\d+)", None, False),
    (1, "VS Code CLI (code)", ["code", "--version"], r"(\d+)\.(\d+)", None, False),
    (1, "Claude Code CLI", ["claude", "--version"], r"(\d+)\.(\d+)", None, False),
    (2, "Node.js", ["node", "--version"], r"v?(\d+)\.(\d+)", "node", True),
    (2, "npm", ["npm", "--version"], r"(\d+)\.(\d+)", None, True),
    (3, "Python", [sys.executable, "--version"], r"(\d+)\.(\d+)", "python", True),
    (3, "pip", [sys.executable, "-m", "pip", "--version"], r"(\d+)\.(\d+)", None, True),
    (3, "Java (JDK)", ["java", "-version"], r'version "(\d+)', "java", True),
    (3, "Java compiler (javac)", ["javac", "-version"], r"javac (?:1\.)?(\d+)", "java", True),
    (3, "Maven", ["mvn", "-v"], r"Apache Maven (\d+)\.(\d+)", "maven", True),
    (3, "PostgreSQL client (psql)", ["psql", "--version"], r"(\d+)", None, False),
    (5, "Docker", ["docker", "--version"], r"(\d+)\.(\d+)", None, True),
    (5, "Azure CLI (az)", ["az", "version"], r'"azure-cli": "(\d+)\.(\d+)', None, False),
    (4, "Ollama CLI", ["ollama", "--version"], r"(\d+)\.(\d+)", None, False),
]

# Spring Tool Suite 4 install locations to look for (Day 3 Java)   # <- change: add lab path
STS_GLOBS = ["/opt/sts*/SpringToolSuite4", "/opt/*/sts*/SpringToolSuite4", "~/sts*/SpringToolSuite4",
             "~/Desktop/sts*/SpringToolSuite4", "/usr/local/sts*/SpringToolSuite4",
             "/snap/bin/sts*", "C:/sts*/SpringToolSuite4.exe"]

OLLAMA_URL = "http://localhost:11434"                      # <- change if Ollama runs elsewhere

# VS Code extensions expected on Day 1 (checked only if `code` CLI exists)
VSCODE_EXTENSIONS = [                                         # <- change: extensions
    ("github.copilot", True),
    ("github.copilot-chat", True),
    ("ms-python.python", False),
    ("vscjava.vscode-java-pack", False),
]

# Optional: Azure OpenAI live test. Set these env vars before running to test a real call.
#   AZURE_OPENAI_ENDPOINT   e.g. https://<name>.openai.azure.com
#   AZURE_OPENAI_API_KEY
#   AZURE_OPENAI_DEPLOYMENT e.g. gpt-4o-mini
AZURE_OPENAI_API_VERSION = "2024-10-21"                       # <- change if lab uses another

# Optional: lab PostgreSQL. Set DATABASE_URL (postgresql://user:pass@host:5432/db)
# If not set, the check starts a throwaway postgres:16-alpine container (needs Docker).
POSTGRES_IMAGE = "postgres:16-alpine"                         # <- change: image tag

# ============================================================================

HERE = Path(__file__).resolve().parent
RESULTS = []
PASS, WARN, FAIL, SKIP = "PASS", "WARN", "FAIL", "SKIP"
ICON = {PASS: "[OK]  ", WARN: "[WARN]", FAIL: "[FAIL]", SKIP: "[SKIP]"}
NET_ERRORS = re.compile(
    r"ENOTFOUND|ECONNREFUSED|ECONNRESET|ETIMEDOUT|EAI_AGAIN|Could not resolve|"
    r"Connection refused|timed out|Name or service not known|403 Forbidden|"
    r"Could not transfer artifact|unable to access|No matching distribution|"
    r"Temporary failure in name resolution|SSL|certificate", re.I)


def record(day, area, name, status, detail="", fix=""):
    RESULTS.append(dict(day=day, area=area, check=name, status=status,
                        detail=detail.strip()[:400], fix=fix))
    print(f"  {ICON[status]} {name}: {detail.strip().splitlines()[0][:110] if detail.strip() else ''}")


def run(cmd, cwd=None, timeout=60, env=None):
    """Run a command; return (exit_code, combined_output). exit -1 = not found/timeout."""
    exe = shutil.which(cmd[0]) if not os.path.isabs(cmd[0]) else cmd[0]
    if not exe:
        return -1, f"'{cmd[0]}' not found on PATH"
    try:
        p = subprocess.run([exe] + cmd[1:], cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, env=env, errors="replace")
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return -1, f"timed out after {timeout}s"
    except OSError as e:
        return -1, str(e)


def pick(text, pattern, default_n=2):
    """First line matching pattern (useful error/summary line), else the last lines."""
    for line in text.splitlines():
        if re.search(pattern, line) and "JAVA_TOOL_OPTIONS" not in line:
            return line.strip()
    return tail(text, default_n)


def tail(text, n=6):
    lines = [l for l in text.strip().splitlines() if l.strip() and "Picked up JAVA_TOOL_OPTIONS" not in l]
    return "\n".join(lines[-n:])


# ---------------------------------------------------------------------------
# 1. VM resources
# ---------------------------------------------------------------------------
def ram_gb():
    try:
        if sys.platform.startswith("linux"):
            for line in open("/proc/meminfo"):
                if line.startswith("MemTotal"):
                    return int(line.split()[1]) / 1024 / 1024
        elif sys.platform == "darwin":
            return int(subprocess.check_output(["sysctl", "-n", "hw.memsize"])) / 1024 ** 3
        elif os.name == "nt":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong),
                            ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                            ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                            ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong),
                            ("ae", ctypes.c_ulonglong)]
            m = MS()
            m.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return m.total / 1024 ** 3
    except Exception:
        pass
    return None


def check_resources():
    print("\n== VM resources")
    cores = os.cpu_count() or 0
    need = MIN_RESOURCES["cpu_cores"]
    record(6, "Resources", "CPU cores", PASS if cores >= need else WARN,
           f"{cores} cores (need {need}+)", "Ask for a larger VM size")
    ram = ram_gb()
    need = MIN_RESOURCES["ram_gb"]
    if ram is None:
        record(6, "Resources", "RAM", WARN, "could not read RAM")
    else:
        record(6, "Resources", "RAM", PASS if ram >= need - 0.5 else WARN,
               f"{ram:.1f} GB (need {need}+ GB for IDE + Docker + Java build)",
               "Ask for 8 GB+ RAM per learner VM")
    free = shutil.disk_usage(str(HERE)).free / 1024 ** 3
    need = MIN_RESOURCES["free_disk_gb"]
    record(6, "Resources", "Free disk", PASS if free >= need else FAIL,
           f"{free:.1f} GB free (need {need}+ GB for node_modules, Maven cache, images)",
           "Increase disk size")


# ---------------------------------------------------------------------------
# 2. Tools and runtimes
# ---------------------------------------------------------------------------
def check_tools(days):
    print("\n== Tools and runtimes")
    for day, name, cmd, rx, minkey, required in TOOLS:
        if day not in days:
            continue
        code, out = run(cmd, timeout=40)
        if code == -1 and "not found" in out:
            record(day, "Tools", name, FAIL if required else WARN, "not installed",
                   f"Install {name} on the lab image" + ("" if required else " (optional)"))
            continue
        m = re.search(rx, out)
        if not m:
            record(day, "Tools", name, WARN, f"installed, version unreadable: {tail(out, 1)}")
            continue
        ver = tuple(int(g) for g in m.groups())
        vtxt = ".".join(map(str, ver))
        if minkey and ver < MIN_VERSIONS[minkey]:
            want = ".".join(map(str, MIN_VERSIONS[minkey]))
            fix = (f"`javac` on PATH is an older JDK than `java` - run: sudo update-alternatives --config javac (pick JDK 21)"
                   if "javac" in name else f"Upgrade {name} to {want}+")
            record(day, "Tools", name, FAIL, f"version {vtxt} is below {want}", fix)
        else:
            record(day, "Tools", name, PASS, f"version {vtxt}")

    if 3 in days:
        check_sts()
    if 1 in days:
        code, out = run(["git", "config", "--global", "user.email"])
        record(1, "Tools", "Git identity (user.email)", PASS if code == 0 and out.strip() else WARN,
               out.strip() or "not set - learners must run git config before first commit",
               "Learners run: git config --global user.name / user.email")
        if shutil.which("code"):
            code, out = run(["code", "--list-extensions"], timeout=60)
            have = {l.strip().lower() for l in out.splitlines()}
            # learners can self-install if the lab doesn't: code --install-extension <id>
            for ext, req in VSCODE_EXTENSIONS:
                ok = ext in have
                record(1, "Tools", f"VS Code extension {ext}",
                       PASS if ok else (FAIL if req else WARN),
                       "installed" if ok else "missing",
                       f"Pre-install {ext} on the lab image")
        else:
            record(1, "Tools", "VS Code extensions", SKIP,
                   "`code` CLI not on PATH - check Copilot + Copilot Chat in the IDE manually")
        gh_token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if shutil.which("gh"):
            code, out = run(["gh", "auth", "status"], timeout=30)
            record(1, "Tools", "GitHub sign-in (gh auth)", PASS if code == 0 else WARN,
                   tail(out, 2) or ("token present" if gh_token else "not signed in"),
                   "Learners sign in with their GitHub ID on Day 1 (gh auth login)")


# ---------------------------------------------------------------------------
# 3. Network / firewall
# ---------------------------------------------------------------------------
def reach(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "lab-check/1.0"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_NET) as r:
            return True, f"HTTP {r.status} in {time.time() - t0:.1f}s"
    except urllib.error.HTTPError as e:
        # 407/403 from a corporate proxy means blocked; other HTTP codes mean the host answered
        if e.code == 407:
            return False, "HTTP 407 proxy authentication required"
        if e.code == 403 and "proxy" in str(e.headers.get("Server", "")).lower():
            return False, "HTTP 403 from proxy (blocked)"
        return True, f"HTTP {e.code} in {time.time() - t0:.1f}s (host reachable)"
    except (urllib.error.URLError, socket.timeout, OSError) as e:
        return False, str(getattr(e, "reason", e))


def check_network(days):
    print("\n== Network / firewall allow-list")
    for day, name, url, required in ENDPOINTS:
        if day not in days:
            continue
        ok, info = reach(url)
        host = url.split("/")[2]
        record(day, "Network", name, PASS if ok else (FAIL if required else WARN),
               f"{host}: {info}", f"Allow outbound HTTPS to {host}")


# ---------------------------------------------------------------------------
# 4. Sample apps (one per stack)
# ---------------------------------------------------------------------------
def work_copy(sample, workdir):
    dst = workdir / sample
    shutil.copytree(HERE / "samples" / sample, dst)
    return dst


def sample_python(workdir, days):
    print("\n== Sample app: Python API (FastAPI + pytest + pip-audit)")
    d = work_copy("python-api", workdir)
    venv = d / ".venv"
    code, out = run([sys.executable, "-m", "venv", str(venv)], timeout=120)
    if code != 0:
        record(3, "Sample apps", "Python venv", FAIL, "python3 -m venv fails: venv package missing",
               "Install on the lab image: sudo apt install -y python3-venv (python3.10-venv on Ubuntu 22)")
        return
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    code, out = run([str(py), "-m", "pip", "install", "-q", "-r", "requirements.txt"],
                    cwd=d, timeout=TIMEOUT_BUILD)
    if code != 0:
        record(3, "Sample apps", "Python packages install (pip)", FAIL, tail(out),
               "Allow pypi.org + files.pythonhosted.org, or set a PyPI mirror (pip config)")
        return
    record(3, "Sample apps", "Python packages install (pip)", PASS, "fastapi, httpx, pytest installed")
    code, out = run([str(py), "-m", "pytest", "-q"], cwd=d, timeout=300)
    record(3, "Sample apps", "Python API tests (FastAPI + pytest)", PASS if code == 0 else FAIL,
           pick(out, r"\d+ (passed|failed)|error", 3), "Share this output with the trainer")
    if 5 in days:
        code, out = run([str(py), "-m", "pip", "install", "-q", "pip-audit"], cwd=d, timeout=300)
        if code != 0:
            record(5, "Sample apps", "pip-audit (dependency scan)", FAIL, tail(out),
                   "Allow PyPI so pip-audit can install")
            return
        code, out = run([str(py), "-m", "pip_audit", "-r", "requirements.txt"], cwd=d, timeout=300)
        ok = code in (0, 1) and not NET_ERRORS.search(out)
        record(5, "Sample apps", "pip-audit (dependency scan)", PASS if ok else FAIL,
               "scan ran OK (findings in the sample's pinned packages are not a lab issue)" if ok
               else pick(out, r"error|Error", 3), "Allow api.osv.dev and pypi.org")


def sample_node(workdir, days):
    print("\n== Sample app: React front end (Vite build + Vitest + npm audit)")
    d = work_copy("node-web", workdir)
    code, out = run(["npm", "install", "--no-fund", "--no-audit"], cwd=d, timeout=TIMEOUT_BUILD)
    if code != 0:
        record(2, "Sample apps", "npm install (React, Vite, Vitest)", FAIL, tail(out),
               "Allow registry.npmjs.org, or set the npm mirror (npm config set registry)")
        return
    record(2, "Sample apps", "npm install (React, Vite, Vitest)", PASS, "packages installed")
    code, out = run(["npm", "test"], cwd=d, timeout=300)
    record(2, "Sample apps", "React component tests (Vitest)", PASS if code == 0 else FAIL,
           pick(out, r"Tests .*(passed|failed)|Error", 3), "Share this output with the trainer")
    code, out = run(["npm", "run", "build"], cwd=d, timeout=300)
    record(2, "Sample apps", "React production build (Vite)", PASS if code == 0 else FAIL,
           pick(out, r"built in|error", 2), "Share this output with the trainer")
    if 5 in days:
        code, out = run(["npm", "audit", "--omit=dev"], cwd=d, timeout=120)
        ok = not NET_ERRORS.search(out) and "audit endpoint returned an error" not in out
        record(5, "Sample apps", "npm audit (dependency scan)", PASS if ok else FAIL,
               tail(out, 1), "Allow registry.npmjs.org (audit API)")


def sample_java(workdir, days):
    print("\n== Sample app: Java Spring Boot API (mvn verify)")
    if not shutil.which("mvn") or not shutil.which("java"):
        record(3, "Sample apps", "Java Spring Boot build (mvn verify)", FAIL,
               "Java or Maven missing", "Install JDK 21 + Maven 3.9")
        return
    d = work_copy("java-api", workdir)
    code, out = run(["mvn", "-B", "-q", "verify"], cwd=d, timeout=TIMEOUT_BUILD)
    if code == 0:
        record(3, "Sample apps", "Java Spring Boot build + tests (mvn verify)", PASS,
               "Spring Boot app compiled, tests passed")
    else:
        fix = ("Allow repo.maven.apache.org, or point Maven at the lab mirror (~/.m2/settings.xml)"
               if NET_ERRORS.search(out) else "Share this output with the trainer")
        record(3, "Sample apps", "Java Spring Boot build + tests (mvn verify)", FAIL,
               pick(out, r"\[ERROR\]", 4), fix)


def docker_ok():
    code, out = run(["docker", "info"], timeout=30)
    return code == 0, out


def sample_docker(workdir, days):
    print("\n== Sample app: Docker build + run")
    ok, out = docker_ok()
    if not ok:
        record(5, "Sample apps", "Docker daemon running", FAIL,
               pick(out, r"(?i)cannot connect|failed to connect|permission denied|error during connect", 2),
               "Start Docker / add learner user to the docker group")
        return
    record(5, "Sample apps", "Docker daemon running", PASS, "docker info OK")
    d = work_copy("docker", workdir)
    code, out = run(["docker", "build", "-q", "-t", "lab-check-hello:latest", "."], cwd=d,
                    timeout=TIMEOUT_BUILD)
    if code != 0:
        record(5, "Sample apps", "Docker image build (pulls from Docker Hub)", FAIL, tail(out),
               "Allow registry-1.docker.io + production.cloudflare.docker.com, or set a registry mirror")
        return
    code, out = run(["docker", "run", "--rm", "lab-check-hello:latest"], timeout=120)
    record(5, "Sample apps", "Docker image build + run", PASS if "hello-from-container" in out else FAIL,
           tail(out, 1))
    run(["docker", "rmi", "-f", "lab-check-hello:latest"], timeout=60)


def check_postgres(days):
    print("\n== PostgreSQL")
    url = os.environ.get("DATABASE_URL")
    if url:
        code, out = run(["psql", url, "-tAc", "select version()"], timeout=30)
        record(3, "Database", "PostgreSQL (lab DATABASE_URL)", PASS if code == 0 else FAIL,
               tail(out, 1), "Check DB host, port 5432 firewall and credentials")
        return
    ok, _ = docker_ok()
    if not ok:
        record(3, "Database", "PostgreSQL", WARN,
               "no DATABASE_URL set and Docker not available - cannot test",
               "Share a lab PostgreSQL URL, or enable Docker so learners can run postgres")
        return
    name = "lab-check-pg"
    run(["docker", "rm", "-f", name], timeout=30)
    code, out = run(["docker", "run", "-d", "--name", name, "-e", "POSTGRES_PASSWORD=labcheck",
                     POSTGRES_IMAGE], timeout=TIMEOUT_BUILD)
    if code != 0:
        record(3, "Database", f"PostgreSQL container ({POSTGRES_IMAGE})", FAIL, tail(out),
               "Allow Docker Hub, or provide a lab PostgreSQL instance")
        return
    status, detail = FAIL, "did not become ready in 60s"
    for _ in range(30):
        time.sleep(2)
        code, out = run(["docker", "exec", name, "psql", "-U", "postgres", "-tAc", "select version()"],
                        timeout=20)
        if code == 0 and "PostgreSQL" in out:
            status, detail = PASS, out.strip().split(" on ")[0]
            break
    record(3, "Database", f"PostgreSQL container ({POSTGRES_IMAGE})", status, detail,
           "Check Docker resources / provide a lab PostgreSQL instance")
    run(["docker", "rm", "-f", name], timeout=30)


def check_sts():
    import glob
    hits = []
    if shutil.which("SpringToolSuite4"):
        hits.append(shutil.which("SpringToolSuite4"))
    for g in STS_GLOBS:
        hits += glob.glob(os.path.expanduser(g))
    record(3, "Tools", "Spring Tool Suite 4 (STS4)", PASS if hits else WARN,
           hits[0] if hits else "not found in usual folders - open it from the VM desktop/menu to confirm",
           "Confirm STS4 launches on the lab VM (or add its path to STS_GLOBS)")


def check_ollama():
    print("\n== Ollama (local model)")
    local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with local.open(f"{OLLAMA_URL}/api/tags", timeout=TIMEOUT_NET) as r:
            models = [m["name"] for m in json.loads(r.read()).get("models", [])]
    except Exception as e:
        record(4, "AI services", "Ollama server running", WARN, f"{OLLAMA_URL}: {e}",
               "Start it with: ollama serve (or sudo systemctl start ollama)")
        return
    record(4, "AI services", "Ollama server running", PASS, f"{OLLAMA_URL} up")
    if not models:
        record(4, "AI services", "Ollama model pulled", FAIL, "no models pulled - Day 4 demos need one",
               "Pre-pull a small model on the image, e.g. ollama pull llama3.2:1b")
        return
    record(4, "AI services", "Ollama model pulled", PASS, ", ".join(models[:5]))
    body = json.dumps({"model": models[0], "prompt": "Reply with the single word OK",
                       "stream": False, "options": {"num_predict": 5}}).encode()
    req = urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with local.open(req, timeout=180) as r:
            reply = json.loads(r.read()).get("response", "").strip()
        secs = time.time() - t0
        record(4, "AI services", f"Ollama generate ({models[0]})", PASS if secs < 60 else WARN,
               f"replied '{reply[:30]}' in {secs:.0f}s", "Model too slow for class - use a smaller model or bigger VM")
    except Exception as e:
        record(4, "AI services", f"Ollama generate ({models[0]})", FAIL, str(e),
               "Model failed to answer - check VM RAM / re-pull model")


def check_azure_openai(days):
    print("\n== Azure OpenAI")
    ep = os.environ.get("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
    key = os.environ.get("AZURE_OPENAI_API_KEY")
    dep = os.environ.get("AZURE_OPENAI_DEPLOYMENT")
    if not (ep and key and dep):
        if ep:
            ok, info = reach(ep)
            record(4, "AI services", "Azure OpenAI endpoint reachable", PASS if ok else FAIL,
                   f"{ep}: {info}", "Allow the Azure OpenAI resource host")
        record(4, "AI services", "Azure OpenAI live call", WARN,
               "AZURE_OPENAI_ENDPOINT / _API_KEY / _DEPLOYMENT not set - live call not tested",
               "Lab team to share the endpoint, key and deployment name for Day 4")
        return
    url = f"{ep}/openai/deployments/{dep}/chat/completions?api-version={AZURE_OPENAI_API_VERSION}"
    body = json.dumps({"messages": [{"role": "user", "content": "Reply with the single word OK"}],
                       "max_tokens": 5}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json", "api-key": key})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
            reply = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            record(4, "AI services", "Azure OpenAI live call", PASS,
                   f"deployment '{dep}' replied '{reply.strip()}' ({usage.get('total_tokens', '?')} tokens)")
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:200]
        fix = {401: "Key is wrong or expired", 404: "Deployment name or API version is wrong",
               429: "Quota / rate limit too low for 11 learners"}.get(e.code, "Check the Azure OpenAI resource")
        record(4, "AI services", "Azure OpenAI live call", FAIL, f"HTTP {e.code}: {msg}", fix)
    except Exception as e:
        record(4, "AI services", "Azure OpenAI live call", FAIL, str(e), "Allow the Azure OpenAI host")


# ---------------------------------------------------------------------------
# 5. Report
# ---------------------------------------------------------------------------
def write_report(outdir, args, started):
    outdir.mkdir(parents=True, exist_ok=True)
    env = {
        "programme": PROGRAMME,
        "run_at": started.strftime("%Y-%m-%d %H:%M"),
        "host": platform.node(),
        "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
        "codespace": os.environ.get("CODESPACE_NAME", ""),
        "mode": "quick" if args.quick else "full",
        "days": args.day or "all",
    }
    counts = {s: sum(r["status"] == s for r in RESULTS) for s in (PASS, WARN, FAIL, SKIP)}
    verdict = ("READY" if counts[FAIL] == 0 and counts[WARN] == 0 else
               "READY WITH GAPS" if counts[FAIL] == 0 else "NOT READY")
    (outdir / "lab-report.json").write_text(
        json.dumps({"environment": env, "summary": counts, "verdict": verdict, "results": RESULTS},
                   indent=2), encoding="utf-8")

    L = [f"# Lab readiness report - {PROGRAMME}", "",
         f"**Verdict: {verdict}**  |  {counts[PASS]} passed, {counts[WARN]} warnings, "
         f"{counts[FAIL]} failed, {counts[SKIP]} skipped", "",
         f"- Lab: {LAB_NAME}",
         f"- Run at: {env['run_at']}  |  Mode: {env['mode']}  |  Days: {env['days']}",
         f"- Machine: {env['host']}  |  {env['os']}" + (f"  |  Codespace: {env['codespace']}" if env['codespace'] else ""),
         ""]
    issues = [r for r in RESULTS if r["status"] in (FAIL, WARN)]
    if issues:
        L += ["## Action needed from the lab provider", "",
              "| # | Day | Status | Check | What we saw | Fix requested |", "|---|---|---|---|---|---|"]
        for i, r in enumerate(sorted(issues, key=lambda r: (r["status"] != FAIL, r["day"])), 1):
            seen = r["detail"].splitlines()[0][:120].replace("|", "/") if r["detail"] else ""
            L.append(f"| {i} | {r['day']} | {r['status']} | {r['check']} | {seen} | {r['fix']} |")
        L.append("")
    L += ["## Day-wise results", ""]
    for day, title in DAYS.items():
        rows = [r for r in RESULTS if r["day"] == day]
        if not rows:
            continue
        bad = sum(r["status"] == FAIL for r in rows)
        L += [f"### {title} - {'OK' if not bad else f'{bad} failed'}", "",
              "| Status | Area | Check | Detail |", "|---|---|---|---|"]
        for r in rows:
            det = r["detail"].splitlines()[0][:140].replace("|", "/") if r["detail"] else ""
            L.append(f"| {r['status']} | {r['area']} | {r['check']} | {det} |")
        L.append("")
    L += ["---", "Generated by lab_check.py. Re-run after fixes: `python3 lab_check.py`"]
    (outdir / "lab-report.md").write_text("\n".join(L), encoding="utf-8")
    return verdict, counts


def main():
    ap = argparse.ArgumentParser(description="Virtual lab readiness check")
    ap.add_argument("--quick", action="store_true", help="skip sample-app builds")
    ap.add_argument("--day", type=int, choices=range(1, 7), help="check one day only")
    ap.add_argument("--out", default="lab-report", help="report folder (default ./lab-report)")
    args = ap.parse_args()
    days = {args.day} if args.day else set(DAYS)
    if args.day == 6:
        days = set(DAYS)  # capstone needs everything
    started = datetime.now()
    print(f"Lab readiness check - {PROGRAMME}\nDays: {sorted(days)}  Mode: {'quick' if args.quick else 'full'}")

    check_resources()
    check_tools(days)
    check_network(days)
    if not args.quick:
        with tempfile.TemporaryDirectory(prefix="labcheck-") as tmp:
            work = Path(tmp)
            if days & {2, 5}:
                sample_node(work, days)
            if days & {3, 5}:
                sample_python(work, days)
            if 3 in days:
                sample_java(work, days)
                check_postgres(days)
            if 4 in days:
                check_ollama()
                check_azure_openai(days)
            if 5 in days:
                sample_docker(work, days)
    elif 4 in days:
        check_ollama()
        check_azure_openai(days)

    verdict, counts = write_report(Path(args.out), args, started)
    mins = (datetime.now() - started).seconds / 60
    print(f"\n{'=' * 60}\nVERDICT: {verdict}  ({counts[PASS]} pass, {counts[WARN]} warn, "
          f"{counts[FAIL]} fail) in {mins:.1f} min")
    print(f"Report: {Path(args.out) / 'lab-report.md'}  (share this with the lab provider)")
    sys.exit(1 if counts[FAIL] else 0)


if __name__ == "__main__":
    main()
