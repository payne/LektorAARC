# Migration tools

Scripts used to copy https://aarc.runasp.net/ into this Lektor project. Not needed to build the site.

- `crawl.py OUT_DIR` — polite same-host crawler (GET only, 0.5 s between requests).
- `import_site.py MIRROR_DIR PROJECT_DIR` — turns the mirrored HTML into `content/`, `databags/` (needs `beautifulsoup4` and `markdownify`). Overwrites imported pages.
- `compare.py MIRROR_DIR BUILD_DIR` — compares the text of original and built pages.
- `archive_hamhums.py [PROJECT_DIR]` — moves Ham Hum PDFs that are already uploaded to the `ham-hums-archive` release (same size) out of `content/` and into each year's `archived` list. Run it after `import_site.py`, which copies PDFs into `content/`.
