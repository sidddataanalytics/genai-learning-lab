# genai-learning-lab

My hands-on project for learning **Retrieval-Augmented Generation (RAG)**, for the BITS Pilani GenAI programme.

> So far: a download step that fetches public documents and turns PDFs into text.
> New to this layout? Read [LEARNING.md](LEARNING.md) first.

## Folder layout

```
genai-learning-lab/
├── data/
│   ├── raw/          # original documents, untouched (not committed to Git)
│   └── processed/    # cleaned or split text made from raw/ (not committed)
├── notebooks/        # Jupyter notebooks for trying ideas
├── src/rag_lab/      # the reusable Python code (the "real" program)
├── tests/            # automatic checks that the code in src/ works
├── data_sources.json # list of public documents to download
├── requirements.txt  # list of Python libraries to install
├── pyproject.toml    # project settings (name, where the code lives, test setup)
└── .env.example      # template for secret keys; copy it to .env
```

## Setup (WSL 2 Ubuntu)

Run these from the project folder.

1. Create a virtual environment, a private set of libraries just for this project:

   ```bash
   python3 -m venv .venv
   ```

2. Switch it on (do this in every new terminal):

   ```bash
   source .venv/bin/activate
   ```

3. Install the libraries:

   ```bash
   pip install -r requirements.txt
   ```

4. Make `src/rag_lab` importable from anywhere in the project:

   ```bash
   pip install -e .
   ```

5. Check that everything works:

   ```bash
   pytest
   ```

   You should see `8 passed`.

6. Optional: start the notebook editor:

   ```bash
   jupyter lab
   ```

## Secrets

If you need an API key, copy `.env.example` to `.env` and put the key there. `.env` is listed in `.gitignore`, so Git never uploads it.

## Data

Use only public documents (for example, Wikipedia articles or public reports). Files in `data/raw/` and `data/processed/` stay on your machine and are not committed.

The documents to fetch are listed in `data_sources.json`. To download them and turn each PDF into text, run:

```bash
python -m rag_lab.download
```

PDFs go to `data/raw/` and text files (one per document, with a `--- page N ---` line before each page) go to `data/processed/`. A file that's already in `data/raw/` isn't downloaded again.

**To add a source**, add another entry to the list in `data_sources.json` with the same three fields:

```json
{
  "name": "short-name-used-for-the-txt-file",
  "url": "https://example.org/public-document.pdf",
  "licence_note": "Who published it and what its terms allow"
}
```

Only add documents that are publicly available, and record their terms in `licence_note`.
