# PwC Full-Stack AI Pilot – Lab status, 14 Dec 2026

**Lab:** Nuvepro – Ollama with STS4 on Ubuntu 22 (4 cores, 15.3 GB RAM, 46 GB free disk)
**Checked by:** Parth Shukla (trainer), using `lab_check.py` and `verify_claims.py` from this repo
**Verdict:** the claimed tool list is installed (27 of 30 items verified, none missing), but 4 gaps will break sessions. These need fixing before Tue 15 Dec, 9:30 am.

## Must fix before Day 1

| # | Gap | Day affected | What we saw | Fix on the learner image |
|---|---|---|---|---|
| 1 | Python virtual environments fail | Day 3 (Python API), capstone | `python3 -m venv` fails: ensurepip / venv package missing | `sudo apt install -y python3.10-venv` |
| 2 | GitHub Copilot extensions not installed | Day 1 onwards | `github.copilot` and `github.copilot-chat` missing in VS Code | `code --install-extension github.copilot` and `code --install-extension github.copilot-chat` |
| 3 | `javac` points to Java 8 | Day 3 (Java), STS4 builds | `java` = 21.0.8 but `javac` = 1.8.0_352 | `sudo update-alternatives --config javac` and pick JDK 21 |
| 4 | No Ollama model downloaded | Day 4 (AI features) | Ollama 0.6.8 server running, 0 models | `ollama pull llama3.2:3b` (or the model the lab team prefers) |

## Good to have

| # | Item | Why | Fix |
|---|---|---|---|
| 5 | GitHub CLI (`gh`) | Learners need a way to sign in for `git push`. Password sign-in is rejected | `sudo apt install gh` |
| 6 | Azure CLI (`az`) | Day 5 deploys from the terminal | `curl -sL https://aka.ms/InstallAzureCLIDeb \| sudo bash` |
| 7 | VS Code Java Extension Pack | Java in VS Code (STS4 works already) | `code --install-extension vscjava.vscode-java-pack` |
| 8 | spaCy English model | spaCy is installed but has no model | `python3 -m spacy download en_core_web_sm` |
| 9 | PyTorch (CPU) for Transformers | Transformers can't run models without it | `pip install torch --index-url https://download.pytorch.org/whl/cpu` |

## Needed from upGrad / lab team

- Azure OpenAI endpoint, key and deployment name for Day 4. The Azure hosts are reachable, but the live call hasn't been tested yet.
- Confirmation of how learners authenticate `git push` with their SCIM GitHub IDs: `gh`, VS Code sign-in, or tokens.

## Verified working

- **Network:** github.com, api.github.com, Copilot API, api.anthropic.com, VS Code Marketplace, npm, PyPI, Maven Central, Entra ID login, Azure Resource Manager, OSV, Docker Hub, ghcr.io
- **Front end:** Node 22.21, npm 10.9; React sample app installs, tests pass, production build OK, npm audit clean
- **Java:** OpenJDK 21.0.8, Maven 3.9.11, STS4 4.32.0; Spring Boot sample app `mvn verify` passed
- **Data:** PostgreSQL 16 container runs; MySQL 8.0.43 root login works; MySQL Workbench installed
- **Python 3.10.6:** pandas, numpy, Matplotlib, Seaborn, spaCy, NLTK, Hugging Face Hub, Transformers, Streamlit, LangChain, ChromaDB, Jupyter Notebook 7.4.7
- **Containers:** Docker 28.2 runs without sudo; image build + run OK
- **Other:** VS Code 1.105, Chrome 141, Git 2.34

Full tool-list report: [claims-report.md](claims-report.md). To re-check after fixes, run this in the VM: `git pull && bash run.sh && python3 verify_claims.py`
