# Imported source files

This directory is reserved for unchanged exports of the source textbook and study notes originally authored in Google Docs.

## Current reconciliation status

# Imported source files

The ten original Google Docs exports supplied in `own notes.zip` have been inspected locally and inventoried in [source-manifest.md](source-manifest.md). The manifest records exact file names, sizes, SHA-256 hashes, paragraph counts, embedded images, and table counts.

The source archive was present in the working session, but the raw DOCX/ZIP binaries are **not yet committed** under this directory: the available GitHub connection can commit text files but cannot upload binary Git LFS objects. The repository now marks `*.docx` and `*.zip` for Git LFS so the archive can be added without placing large binaries in ordinary Git objects.

## Editorial rules

- Preserve every substantive sentence, example, question, answer, figure, table, caption, and note from the source exports.
- Do not rewrite narrative content. Apply only clear spelling, grammar, punctuation, and other autocorrect-level fixes.
- Retain bullet points and short-note formats when appropriate.
- Reorganise by the Thai NL1 Step 1 Basic Medical Sciences framework (B1--B11), in conjunction with the latest Step 1 Table of Specification under CMA Announcement 6/2567.
- Do not include source lecture numbers in chapter headings or navigation.
- Add meaningful figure captions, cross-references, and index entries without changing source meaning.
- Record uncertain or potentially inaccurate source statements as bold editorial comments rather than silently correcting them.

Source-to-LaTeX reconciliation is still open. See [source-manifest.md](source-manifest.md) for the outstanding image and table checks.
