# PwC Full-Stack AI Pilot – Lab Readiness Check

One command checks that the virtual lab (Nuvepro, Ubuntu 22 with VS Code, Python, STS4 and Ollama) has everything the Day 1–6 sessions and the capstone need. It then writes a report you can share with the lab provider.

## Run it in the lab VM

```bash
git clone https://github.com/<your-org-or-user>/pwc-lab-check.git
cd pwc-lab-check
./run.sh              # full check, about 5–10 min (builds the sample apps)
./run.sh --quick      # tools + network only, about 1 min
./run.sh --day 3      # only what Day 3 needs
```

On a Windows VM, run `powershell -ExecutionPolicy Bypass -File .\run.ps1` instead.

Optional, before running:

```bash
export AZURE_OPENAI_ENDPOINT=https://<name>.openai.azure.com   # Day 4 live AI call
export AZURE_OPENAI_API_KEY=<key>
export AZURE_OPENAI_DEPLOYMENT=<deployment-name>
export DATABASE_URL=postgresql://user:pass@host:5432/db        # lab PostgreSQL, if any
```

## Verify the lab provider's tool list

```bash
python3 verify_claims.py
```

This checks each item the provider claims is installed: VS Code, the Python libraries, Ollama, Jupyter, Docker, MySQL plus Workbench, OpenJDK 21, Maven, STS4, Node, Chrome and Git. It asks for the MySQL root password and doesn't store it. The results go to `lab-report/claims-report.md`.

## Output

`lab-report/lab-report.md` gives the verdict (READY, READY WITH GAPS or NOT READY), an **Action needed from the lab provider** table and day-wise results. Send this file to the lab provider. `lab-report.json` holds the same data in machine-readable form.

## What it checks

| Day | Tools and runtimes | Sample app / live test | Network allow-list |
|---|---|---|---|
| 1 – AI-assisted setup | Git, gh, VS Code + Copilot extensions, Claude Code CLI | Git identity, GitHub sign-in | github.com, api.github.com, api.githubcopilot.com, api.anthropic.com |
| 2 – Front end | Node 20+ (22 recommended), npm | React form: Vitest test + Vite build | registry.npmjs.org |
| 3 – Back end | Python 3.11+, pip, JDK 21, Maven 3.9, STS4, psql | FastAPI + pytest; Spring Boot `mvn verify`; PostgreSQL | pypi.org, repo.maven.apache.org |
| 4 – AI features | Ollama | Ollama model reply; Azure OpenAI live call (if keys set) | login.microsoftonline.com, Azure OpenAI |
| 5 – Security + deploy | Docker, Azure CLI | pip-audit, npm audit, Docker build + run | management.azure.com, Docker Hub, api.osv.dev |
| 6 – Capstone | CPU, RAM, disk | Everything above | — |

**Status meanings:** FAIL means a session will break, so the lab provider must fix it. WARN means it's optional or couldn't be tested (for example, no Azure keys were set). PASS means it's ready.

## Change settings

Everything you might change is at the top of `lab_check.py`, marked `# <- change`: minimum versions, VM size, endpoints, tool list, the STS4 path and the Ollama URL.

## Sample apps (`samples/`)

- `node-web`: React claim form with an accessible policy-limit error, using Vitest and Vite
- `python-api`: FastAPI expense API with a 422 on the policy limit, using pytest
- `java-api`: Spring Boot expense API with a 400 on the policy limit, using MockMvc
- `docker`: a one-line image that proves Docker Hub pull, build and run work

Each sample is copied to a temporary folder before it runs, so the repo stays clean.
