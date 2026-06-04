# Safe Public Release Checklist

Use this checklist before creating a public GitHub repository.

## Recommended workflow

1. Create a new empty repository outside the private repo, for example `FairnessTesting-public`.
2. Copy only the contents of `public_demo/` into that new repository.
3. Do **not** copy `.git/`, private data folders, paper drafts, generated result tables, or figures.
4. Run the demo locally:

   ```bash
   pip install -r requirements.txt
   python src/run_demo.py
   python src/plot_results.py
   ```

5. Search for accidental sensitive references before pushing:

   ```bash
   git grep -n "API_KEY\|SECRET\|TOKEN\|password\|TODO secret"
   ```

6. Check Git status and staged files:

   ```bash
   git status
   git diff --cached --stat
   ```

7. Push only after confirming the repository contains no private artifacts.

## Do not do this

- Do not make the original private repository public.
- Do not remove files from the private repo and then reuse its existing Git history.
- Do not publish private CSV outputs, review spreadsheets, PPTs, PDFs, or internal design notes.
