# Lab tool list verification - 2026-12-14 11:03

**GAPS AGAINST CLAIMED LIST** | 27 verified, 3 partial, 0 missing

## Gaps to fix

| Item | Status | What we saw | Fix |
|---|---|---|---|
| Python: Spacy English model | PARTIAL | spaCy installed but no English model | python3 -m spacy download en_core_web_sm |
| Ollama: model pulled | PARTIAL | server up but no model pulled | ollama pull llama3.2:3b |
| OpenJDK 21: javac | PARTIAL | javac 1.8.0_352 | sudo update-alternatives --config javac  (pick JDK 21) |

## All items

| Item | Status | Detail |
|---|---|---|
| VSCode | VERIFIED | version 1.105.1 |
| Python | VERIFIED | Python 3.10.6 |
| Python: pandas | VERIFIED | version 2.3.3 |
| Python: numpy | VERIFIED | version 2.2.6 |
| Python: Matplotlib | VERIFIED | version 3.10.7 |
| Python: Seaborn | VERIFIED | version 0.13.2 |
| Python: Spacy | VERIFIED | version 3.8.7 |
| Python: Nltk | VERIFIED | version 3.9.2 |
| Python: Huggingface | VERIFIED | version 0.35.3 |
| Python: Transformers | VERIFIED | version None of PyTorch, TensorFlow >= 2.0, or Flax have been found. Models won't be available and only tokenizers, configuration and file/data utilities can be used. |
| Python: Streamlit | VERIFIED | version 1.50.0 |
| Python: Langchain | VERIFIED | version 1.0.1 |
| Python: Chromadb | VERIFIED | version 1.2.1 |
| Python: Spacy English model | PARTIAL | spaCy installed but no English model |
| Python: venv (needed for projects) | VERIFIED | available |
| Ollama | VERIFIED | version 0.6.8 |
| Ollama: model pulled | PARTIAL | server up but no model pulled |
| Jupyter Notebook | VERIFIED | version 7.4.7 (python3 -m notebook) |
| Docker | VERIFIED | version 28.2.2 |
| Docker: usable without sudo | VERIFIED | docker info OK |
| MySQL client | VERIFIED | version 8.0.43 |
| MySQL server: root login | VERIFIED | server 8.0.43-0ubuntu0.22.04.2 |
| MySQL Workbench | VERIFIED | /snap/bin/mysql-workbench-community |
| OpenJDK 21: java | VERIFIED | version 21.0.8 |
| OpenJDK 21: javac | PARTIAL | javac 1.8.0_352 |
| Maven | VERIFIED | version 3.9.11 |
| STS4 | VERIFIED | /opt/sts-4.32.0.RELEASE/SpringToolSuite4 |
| Nodejs | VERIFIED | version 22.21.0 |
| Chrome | VERIFIED | version 141.0.7390.122 |
| Git | VERIFIED | version 2.34.1 |
