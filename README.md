# GFG Tutorial → Offline PDF Compiler

Convert any GeeksforGeeks tutorial index page into a single, clean PDF for offline studying — with highlights, annotations, and OneNote support.

---
## Credits
- Content sourced from [GeeksforGeeks](https://www.geeksforgeeks.org)
- PDF compiler built with assistance from [Claude](https://claude.ai) by Anthropic

---
## Setup (First Time Only)

**1. Make sure Python is installed**
Download from https://www.python.org if you don't have it.

**2. Install dependencies**
Open terminal / command prompt in this folder and run:
```
pip install -r requirements.txt
```

---

## How to Use

### Step 1 — Collect Links
For Example : Give it the URL of any GFG tutorial index page:
```
python collect_links.py https://www.geeksforgeeks.org/operating-systems/operating-systems/
```
This will:
- Scrape all article links from that page
- Group them by section
- Save everything to `links.json`
- Print a summary of what it found

You can open `links.json` to review or remove any links before building the PDF.

---

### Step 2 — Build the PDF
```
python build_pdf.py
```
This will:
- Read `links.json`
- Visit every URL and scrape the content
- Compile everything into one PDF
- Save it as `<Tutorial Name>.pdf` in the same folder

> ⏳ This takes a few minutes depending on how many pages there are. You'll see live progress in the terminal.

---

## Custom Options

**Use a different links file:**
```
python build_pdf.py my_links.json
```

**Custom output filename:**
```
python build_pdf.py links.json my_notes.pdf
```

---


## Works With Any GFG Tutorial Page

Just swap the URL in Step 1. For example:
```
python collect_links.py https://www.geeksforgeeks.org/computer-network-tutorials/
python collect_links.py https://www.geeksforgeeks.org/dbms/
python collect_links.py https://www.geeksforgeeks.org/data-structures/
```
Then run Step 2 as usual.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip` not found | Use `pip3` instead |
| Yellow squiggles in VS Code | Just warnings, ignore them. Run from terminal instead |
| PDF is empty / no content | GFG may have blocked the request. Try again after a few minutes |
| `links.json not found` | Run Step 1 before Step 2 |
