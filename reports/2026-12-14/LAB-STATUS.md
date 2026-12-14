# PwC Full-Stack AI Pilot – Trainer observations after the lab cross-check, 14 Dec 2026

**Lab:** Nuvepro – Ollama with STS4 on Ubuntu 22 (#4494674): 4 cores, 15.3 GB RAM, 46 GB free disk
**Checked by:** Parth Shukla (trainer), using `lab_check.py` and `verify_claims.py` from this repo

**Summary:** the lab is fit for delivery. 27 of the 30 tools on the provider's list are verified, and the network, Docker, databases and the sample React and Spring Boot builds all work. There are 5 small observations below. I'll handle each one in the session with a step that doesn't need sudo, so nothing blocks Day 1.

## Observations and in-session handling

| # | Observation | When it matters | How we handle it in class (no sudo) |
|---|---|---|---|
| 1 | GitHub Copilot and Copilot Chat extensions are not pre-installed in VS Code | Day 1 | Learners install them in the first 10 minutes: `code --install-extension github.copilot` and `code --install-extension github.copilot-chat`, then sign in with their SCIM GitHub ID |
| 2 | `python3 -m venv` fails because the venv package is missing | Day 3 (Python API) | `python3 -m pip install --user virtualenv`, then `python3 -m virtualenv .venv` |
| 3 | `javac` on the PATH is Java 8, while `java` is 21 | Day 3 (Java) | Maven and STS4 already build with JDK 21. For the terminal: `export PATH=$(dirname $(readlink -f $(which java))):$PATH` |
| 4 | No Ollama model is downloaded | Day 4 (AI features) | Pull one at the start of Day 4: `ollama pull llama3.2:3b` |
| 5 | Azure OpenAI (`Microsoft.CognitiveServices`) was not registered on the Azure EA subscription | Day 4 (Azure OpenAI) | In Cloud Shell: `az provider register -n Microsoft.CognitiveServices --wait`. Tested 14 Dec: works without admin rights, and OpenAI quota appears afterwards |

**Nice to have on the image for future batches:** Azure OpenAI pre-registered on learner subscriptions; `python3.10-venv`, `javac` pointed at JDK 21, Copilot extensions and one Ollama model pre-installed; GitHub CLI (`gh`); the VS Code Java Extension Pack; the spaCy model `en_core_web_sm`; PyTorch CPU for Transformers.

## Other labs on the dashboard

| Lab | Use in the pilot | Note |
|---|---|---|
| Azure EA Account Lab (#4494685) | Azure OpenAI (Day 4), deployment (Day 5); Cloud Shell provides `az` | **Verified 14 Dec:** subscription Enabled despite the *Cleanup – Complete* label; resource group create OK; Azure OpenAI registered, quota available |
| Github Account – Azure SCIM (#4494684) | Learner GitHub IDs, repos and the Copilot licence | Created OK |
| Github Account – Azure SCIM (#4494683) | – | No GUID or status: to confirm whether it's a duplicate |
| IITB-GCP-LAB (#4494687) | Not used | – |

## Verified working

- **Network:** github.com, api.github.com, Copilot API, api.anthropic.com, VS Code Marketplace, npm, PyPI, Maven Central, Entra ID login, Azure Resource Manager, OSV, Docker Hub, ghcr.io
- **Front end:** Node 22.21, npm 10.9; React sample app installs, tests pass, production build OK, npm audit clean
- **Java:** OpenJDK 21.0.8, Maven 3.9.11, STS4 4.32.0; Spring Boot sample `mvn verify` passed
- **Data:** PostgreSQL 16 container runs; MySQL 8.0.43 root login works; MySQL Workbench installed
- **Python 3.10.6:** pandas, numpy, Matplotlib, Seaborn, spaCy, NLTK, Hugging Face Hub, Transformers, Streamlit, LangChain, ChromaDB, Jupyter Notebook 7.4.7
- **Containers:** Docker 28.2 runs without sudo; image build + run OK
- **Other:** VS Code 1.105, Chrome 141, Git 2.34, Ollama 0.6.8 server running

Full tool-list report: [claims-report.md](claims-report.md)
