# Source-document manifest

The ten original Google Docs exports supplied in \`own notes.zip\` were inspected locally on 7 December 2026. This manifest records exact file names, sizes, SHA-256 hashes, paragraph counts, embedded images, and table counts for a reproducible source-to-LaTeX reconciliation.

**Archive**: \`own notes.zip\`  
**Archive size**: 252,706,320 bytes  
**Archive SHA-256**: \`2df9fed8577e2509fed5b70c7dceb1d559ebcec5430fc5bd1fc1af2f9e44ea67\`  
**DOCX total**: 255,234,520 bytes  
**Non-empty paragraphs**: 4,670  
**Embedded images**: 455  
**Tables**: 2 (one empty one-row table in the CMM110 final notes; one substantive six-row table in MD215 Summary P1)

| Original file | Bytes | Paragraphs | Tables | Embedded images | SHA-256 |
|---|---:|---:|---:|---:|---|
| \`CMM110 Final (Lectures 13-21).docx\` | 36,012,955 | 317 | 1 (empty) | 105 | \`706fcd6f0a9636d3928a2fc5c88aba41ed2fe9e60e095ed91fe6c48721f4be0d\` |
| \`CMM110 Midterm Review Question.docx\` | 1,756,399 | 387 | 0 | 2 | \`7a6a7160beae932de5f594d6e5cfe8ff3c3d30a7dadea9136dcf7964eeb91848\` |
| \`CMM127 Midterm.docx\` | 9,081,839 | 422 | 0 | 26 | \`3d8a56e39b8a4f2104193faac97d9265f0480a5c5bf2bb1a91dc1119a3439ba2\` |
| \`CMM233 Summary.docx\` | 14,123,872 | 258 | 0 | 40 | \`cea37198423e1b665d945546a837adbf5e1dde282f89b852ab30156ac87e1a3f\` |
| \`MD212 Summary P1.docx\` | 19,980,917 | 675 | 0 | 16 | \`34fae238f31129988c34dd46eb62fb48dd75e141ae73fd6c0186a86d3479b8e3\` |
| \`MD212 Summary P2.docx\` | 43,153,975 | 983 | 0 | 59 | \`a39744248cb210df307bc5c0df8d6a8848fb2f3e51fef1addce00fc48df8210b\` |
| \`MD215 Summary p2.docx\` | 47,543,649 | 591 | 0 | 80 | \`31478a16277dd3104be6e60da14f4622523ad517a8df6ab3869d4dc8d8caa272\` |
| \`MD215 Summary_P1.docx\` | 29,056,156 | 437 | 1 (six rows) | 43 | \`ebc2fafa2f392c1560f9b9a3660728561920986c37c6ed741ccb1095e9da97c8\` |
| \`MD215 summary p3.docx\` | 29,213,929 | 190 | 0 | 38 | \`6ac4d072fe14a9deb3741209910fe2020dbb138acd824334b4ee6831f44f1462\` |
| \`MD215 summary p4.docx\` | 25,310,829 | 410 | 0 | 46 | \`32fd46574975d17796c7f984135508ffc4f7275f8198d19ecb2905b79a818cbf\` |

## Reconciliation notes

- The four MD215 source files contain 207 embedded image items. D6 now retains high-value structural, process, and diagnostic figures, while selected text-only graphics have been converted to tables/bullets and low-value or duplicate images have been removed. Image-level reconciliation remains open; raw source image counts should not be treated as a one-to-one target. The six-row nephron-segment/diuretic table from MD215 Summary P1 remains restored in the LaTeX chapter.
- The D3 cell-biology chapter has two source images and two corresponding repository image assets.
- The CMM233 source has 40 embedded images, while D1 now references five image assets: three thoracic-anatomy figures and two high-value cardiac-histology photos showing the heart-wall layers and subendocardial Purkinje fibers. The remaining laboratory and gross-anatomy images still need image-level placement, captions, and verification.
- The CMM127 source has 26 embedded images and the D2 repository currently contains 12 image files. The remaining source images need individual matching; some may have been reconstructed as LaTeX figures, so counts alone do not establish omissions.
- The CMM110 final source has 105 embedded images and the D4 repository has 96 image files. The difference must be reconciled against any figures recreated as LaTeX tables or diagrams.
- The two MD212 sources contain 75 embedded images and the D5 repository has 63 image files. The source-to-figure mapping still requires review; do not assume that file counts alone prove either omission or equivalence.
- Figure captions, source wording, and image placement should be checked against the original exports. Chapter 0 remains in draft and is not part of this source-port task.

## Binary storage status

The raw archive and DOCX files were present and inspected in the working session, but the current GitHub connection supports text-file commits and does not provide binary Git LFS object upload. The repository's \`.gitattributes\` now configures \`.docx\` and \`.zip\` files for Git LFS. The raw binary archive itself is **not yet committed** in this repository; it must be added under \`imported/\` when an LFS-capable upload path is available. This status is explicit so the source archive is not mistakenly described as already versioned.


## Picture and wording check of D2, D4, D5, D6 and D7 — 24 December 2026

Every picture in the CMM231 (75), CMM235 (207) and CMM335 (17) Word files was matched against the repository images, and every picture not shown as a figure was looked at and its text searched for in the chapter. The nine CMM110 Final pictures kept as files but not shown were checked the same way. The CMM110 Final pictures that had no match are eight tables (enzyme classes, glucose transporters, coenzymes, lipoproteins, fatty acid degradation and synthesis, essential amino acids, amino acid disorders, and urea cycle disorders); their text was found in D4.

- **D4 wording.** 62 lines had been reworded or silently corrected before the first commit of this repository. They are back to the author's words. Where the author's statement looks wrong, an accuracy check follows it.
- **D4 pictures.** The blood-glucose and epigenetics summary slides are typed out. The purine/pyrimidine slide was already a table, so the picture is removed. The nitrogen-excretion diagram is added.
- **D5.** Two lost lines and the histology laboratory list are restored. The primary bone tumour table, compartment-syndrome sequence, corticosteroid effects, rheumatoid arthritis treatment (summary and 2019 EULAR algorithm), arthritis groups, epiphyseal plate zones and PTH/calcium graph are typed out. The claudication picture was already a table.
- **D6.** One lost line is restored. New typed tables: fluid shifts, ADH disorders, electrolytes, acid and base sources, laboratory values in acid--base imbalance, urine specimen types, urine colours, urine changes on standing, spermatogenesis duration, undescended and ectopic testis, and bladder injury scale. New typed lists: urine strip, liver disease and urine sediment, testosterone in adult life, postmenopausal symptoms, and renal injury grades. Seven source diagrams that had been left out are shown again.
- **D2.** The study-design component slide was text only and already typed, so the picture is removed.
- **D7.** All 17 pictures are present as figures, tables or text. The Hardy--Weinberg square is typed.
- **Not shown.** The hyaline cartilage and epiphyseal plate micrographs, the Lehninger pentose phosphate overview and the Britannica and TeachMeAnatomy ovary drawings carry a copyright mark. Their content is in the text.

## Editorial and source reconciliation update — 9 December 2026

- D1 now uses two existing CMM233 source photos with clear exam value: the histologic layers of the heart wall and the endocardium/subendocardial Purkinje-fibre region. Together with the three existing thoracic-anatomy images, D1 references five image assets. No external histology images were introduced.
- D3 retains the existing aquaporin-localization immunofluorescence and CFTR wild-type/mutant electron-microscopy figures because they demonstrate transporter localization and a clinically relevant molecular defect.
- D5 retains explanatory diagrams for muscle organisation, osteoid mineralisation, and bone remodelling. The two lower-value cartilage/growth-plate micrographs were removed in the earlier PR update. The bone-remodelling asset retains its original filename for source traceability, but its semantic figure label is now \`d5-bone-remodelling-interface\`; an editorial verification note records that the image shows a general bone-remodelling interface rather than specifically the basolateral exocytosis process described in the neighbouring source note.
- D6 retains the nephron-architecture, ovarian follicle-stage, sperm-maturation, and seminiferous-tubule cross-sectional schematic diagrams because they are useful structural and process references. The isolated seminiferous-tubule micrograph was removed in the earlier PR update; the retained schematic is not a micrograph and its caption now describes the visible cellular architecture. A second copy of the six-row nephron-segment/transporter/hormone/diuretic table was removed; the source-transcribed table from MD215 Summary_P1 remains in its original location and is now cross-referenced from the later pharmacology section.
- The D6 image asset named \`d6-figure-histology-urinary-dendritic-cells-mononuclear-phagocyte.png\` is a renin--angiotensin--aldosterone/tubuloglomerular-feedback infographic, not a dendritic-cell histology image. Its in-text caption and semantic label already describe the visible content accurately; the legacy asset filename is retained.

The attachment rechecked in this continuation is the complete original archive described in the inventory above: 252,706,320 bytes with SHA-256 \`2df9fed8577e2509fed5b70c7dceb1d559ebcec5430fc5bd1af2f9e44ea67\`. The ZIP central directory is present and \`ZipFile.testzip()\` reports no corrupt member. All ten DOCX entries extract and open successfully; all ten individual SHA-256 values match the inventory below. The earlier partial-archive observations (203,522,048-byte and 206,372,864-byte snapshots) are superseded by this verified complete attachment and must not be used as the current archive status. The binaries are verified locally in this session but are still not committed to Git LFS in the repository.

## Additional figure/table reconciliation — 9 December 2026

- D4: the Mendelian terminology slide was text-only. Its definitions of homozygous, heterozygous, phenotype, genotype, and the `PP`, `Pp`, and `pp` examples are now source-transcribed as nested bullets under Inheritance; the redundant figure float was removed.
- D6: the drug/teratogenic-effects slide was a text table, not a cleft-lip figure. Its seven drug-class rows are now in a labelled table (Table C) beside the two existing pregnancy-drug tables. A verification note flags the handwritten ACE-inhibitor/ARB-to-methyldopa recommendation and legacy wording for checking before publication or clinical use.
- D6: the proteinuria slide supplied prerenal and glomerular categories missing from the existing tubular/postrenal table. All four categories are now integrated into one labelled, page-breaking longtable, retaining the existing table reference.
- D6: the renal vasoactive-factors slide is now a labelled table of vasoconstrictors/vasodilators and their source-listed effects on GFR and renal blood flow, replacing the incorrectly captioned age/hydration figure. The text-only semen-composition slide is also transcribed as a four-column, page-breaking table of gland source, semen-volume fraction, constituents, and functions; the source spelling “prosemenogelin” is flagged for verification.
- D6: figure labels/captions were corrected where the visible assets disagreed with legacy captions: hypospadias versus epispadias opening position; bladder-cancer invasion stages; intrinsic/extrinsic causes of obstructive uropathy; normal/acute/chronic glomerulonephritis morphology; urinary-crystal microscopy (calcium oxalate, uric acid, and bilirubin examples); and the folliculogenesis/menstrual-cycle schematic. The separate ovarian histology plate showing primordial, primary, secondary, and Graafian follicles, corpus luteum, and corpus albicans is retained for its teaching value. The seminiferous-tubule cross-sectional schematic now has a descriptive caption.
- D6: a second urinary RBC morphology image set repeated the same four user-sourced microscopy examples already shown in a fuller table-layout figure. The duplicate figure float was removed; the more informative microscopy table/figure was retained.
- Histology and microscopy assets were retained only where they teach identifiable structures or clinically useful diagnostic morphology. No external histology photos were added.

Static audit after these edits: D1–D6 contain 282 figure floats and 113 labelled tables, including two page-breaking longtables (proteinuria and semen composition) and the separate renal vasoactive-factor table. All 395 List-of-Figures/List-of-Tables captions are complete, under 100 characters, and do not end mid-phrase. Every referenced image path exists; figure/table labels are unique; no figure/table references are dangling or left unreferenced; and the main front matter order remains Table of Contents, List of Figures, List of Tables, then main matter.
- D2–D6: repaired 31 truncated short captions in the List of Figures/Tables. Only the short optional caption text was edited; the full captions and underlying educational content were preserved.


## Whole-book render and autocorrect checkpoint — 9 December 2026

- GitHub Actions run [#132](https://github.com/Natanon1234/Book-NL/actions/runs/48188122557) succeeded on the pre-autocorrect PR head `b7a824b`. It generated the complete 543-page `Book-NL.pdf` plus a review bundle. The render report validated 36 PDFs and rendered 1,885/1,885 pages with no render failures; 181 contact sheets were generated.
- A first visual pass reviewed all 543 main-book pages via contact sheets and inspected high-resolution pages for the front-matter lists, the six-row nephron-segment/transporters/hormones/diuretics table, proteinuria longtable, semen-composition longtable, pregnancy-effects tables, urinary microscopy/crystal figures, glomerulonephritis comparison, folliculogenesis diagram, ovarian histology plate, and the seminiferous-tubule schematic. No major clipping, overlap, or unreadable layout defect was identified in that pass. The newly corrected sources still require a fresh full build and targeted post-fix render review.
- The visual text scan found reference-prefix duplication where source text wrote `Figure~\\reffig` or `Table~\\reftab`, although the project macros already output “Figure” and “Table”. Removed the redundant literal prefixes in D1, D4, and D6; a redundant repeated “See Table” sentence before the D6 proteinuria longtable was removed. This was a formatting/reference correction, not a content rewrite.
- Removed one duplicated article (“the the”) in the HBV paragraph of the virology appendix. No other scientific wording, numerical values, or interpretations were changed in these autocorrect fixes.
- The complete source ZIP now passes integrity checks and all ten DOCX checksums match the historical inventory. Archive integrity is certified for this upload; source-to-textbook content reconciliation is still in progress, including a substantive D1 laboratory-content gap.


## Render-count reconciliation — 9 December 2026

The successful final-head build is [GitHub Actions run #137](https://github.com/Natanon1234/Book-NL/actions/runs/48264609862), on commit `7872e5bbfac17abf93be73fdbd4d6b3458e4f6f0`.

The two page counts describe different scopes and must not be conflated:

- **543 pages** is the page count of the single combined deliverable `dist/Book-NL.pdf`. The downloaded final-head PDF was independently opened with a PDF parser and returned 543 pages.
- **1,885 pages** is the sum of pages across **all 36 PDF files** included in the render-validation report. This aggregates overlapping outputs and is not the length of the textbook.
- The 1,885 rendered pages reconcile as:
  - combined `Book-NL.pdf`: 543 pages (1 PDF);
  - stand-alone appendix-chapter PDFs: 410 pages (17 PDFs);
  - appendix-volume PDFs: 875 pages (6 PDFs, including the 440-page `appendix-volume.pdf` and component volumes);
  - stand-alone main-chapter PDFs: 57 pages (12 PDFs).
  - Total: 543 + 410 + 875 + 57 = **1,885 pages across build outputs**.
- The component chapter PDFs are also included in the volume PDFs, and the appendix volumes are included again in the combined book. These are intentional parallel build products for validation/package use. Therefore the page counts overlap; they must not be added to estimate unique textbook pages.
- The final-head render report states 36/36 PDFs passed validation, 1,885/1,885 pages were rasterised and image-verified, and 181 contact sheets were generated. This says every output PDF page was rendered successfully; it does not mean the textbook contains 1,885 unique pages.

## Current source ZIP integrity and reconciliation status — 9 December 2026

The latest mounted \`own notes.zip\` was verified directly. It is **252,706,320 bytes**, SHA-256 \`2df9fed8577e2509fed5b70c7dceb1d559ebcec5430fc5bd1af2f9e44ea67\`. The ZIP central directory is intact, \`ZipFile.testzip()\` returns no corrupt member, all ten DOCX entries extract, and each DOCX opens successfully with python-docx. All ten DOCX SHA-256 hashes match the historical inventory in this manifest.

| Source document | Non-empty paragraphs | Tables | Embedded images |
|---|---:|---:|---:|
| \`CMM110 Final (Lectures 13-21).docx\` | 317 | 1 empty | 105 |
| \`CMM110 Midterm Review Question.docx\` | 387 | 0 | 2 |
| \`CMM127 Midterm.docx\` | 422 | 0 | 26 |
| \`CMM233 Summary.docx\` | 258 | 0 | 40 |
| \`MD212 Summary P1.docx\` | 675 | 0 | 16 |
| \`MD212 Summary P2.docx\` | 983 | 0 | 59 |
| \`MD215 Summary p2.docx\` | 591 | 0 | 80 |
| \`MD215 Summary_P1.docx\` | 437 | 1 six-row source table | 43 |
| \`MD215 summary p3.docx\` | 190 | 0 | 38 |
| \`MD215 summary p4.docx\` | 410 | 0 | 46 |
| **Total** | **4,670** | **2** | **455** |

Earlier observations of partial 203,522,048-byte and 206,372,864-byte archive snapshots are superseded by this currently verified complete upload. The raw ZIP/DOCX binaries remain absent from Git LFS; archive integrity does not by itself establish that all their content has been represented in the textbook.

## Source-to-textbook content audit — 9 December 2026

- A paragraph-level exact/near-exact text comparison against the combined PDF is a screening aid only: transcribed bullet lists, paraphrase, tables, OCR/image text, and formatting changes can cause false negatives. It has nevertheless highlighted an important outlier requiring manual action: CMM233.
- The D1 source file `CMM233 Summary.docx` contains SUM2 laboratory material for cardiovascular histology (P3), respiratory histology (P7), and gross anatomy (P1/P2). The original D1 `Laboratory Review` block was previously enclosed in `\iffalse ... \fi`; it has now been restored as live, editable nested lists in commit `d61663b` and remains active at the latest PR head.
- The restored block includes the source checklists for heart-wall layers, arteries, arterioles, capillaries, veins, respiratory epithelial/cell types, epiglottis surfaces, trachea, bronchus/bronchiole, alveoli, pneumocytes, and thoracic/heart gross-anatomy structures. They are presented as nested editable lists using Chapter 0 conventions. Source terms and scope are preserved; uncertain source labels remain visible for verification.
- The CMM233 source has 40 media items. D1 retains three existing thoracic/rib anatomy figures and two earlier cardiac histology figures, plus one new six-panel labelled figure built from six selected user-provided source photographs: myocardium, medium muscular artery, olfactory epithelium, tracheal wall, type II pneumocyte, and respiratory bronchiole. These six were selected because each demonstrates a distinct recognisable structure or cell type. Low-value, repetitive, handwritten/ambiguous, or blurred alternatives were not bulk-added. The six new photos are stored as individual compact JPEG assets in D1's images folder so each can be independently verified and rendered.
- D1 content reconciliation now has the lab text active and a labelled/captioned six-photo figure with an in-text reference. The updated D1 source has passed the formatting gate; its full-book compile/render and post-fix visual inspection are pending in run #145. The 40 media items still need a complete item-by-item disposition (included, equivalent/transcribed, intentionally omitted as redundant/low-value, or verification-needed) before D1 image reconciliation can be certified.


## D1 laboratory restoration and image-validation update — 9 December 2026

- The D1 `Laboratory Review` source block is now active (not enclosed in `\\iffalse ... \\fi`). Cardiovascular histology, respiratory histology, and gross-anatomy checklists have been restored as editable nested lists, retaining source terminology and checklist scope.
- The added six-photo panel was **removed before release**. The first interim collage and subsequent individual JPEG transfers did not pass independent file-integrity checks consistently; the latest full build failed when LaTeX attempted to load the medium-muscular-artery photo. Rather than claim a visually verified figure or retain suspect binaries, the new panel and its interim image assets were removed. The two earlier D1 cardiac histology figures (heart-wall layers and subendocardial Purkinje-fibre region) remain; they are educationally useful and were included in the previous successful render. No external histology photographs were added.
- CMM233 embedded-image source adjacency is now mapped more precisely. Candidate photographs under their respective laboratory headings include myocardium (`image22.jpg`), medium/muscular artery (`image3.jpg`), olfactory epithelium (`image30.jpg`), airway wall with hyaline cartilage/respiratory epithelium (`image16.jpg`), type II pneumocyte (`image10.jpg`), and respiratory bronchiole (`image26.jpg`). These six are **candidate source mappings, not currently included D1 assets**. Their final visual identification and any future compact binary import must be checked before adding them. Similar/repetitive vessel and airway micrographs, monitor photographs, blurry/poorly framed images, and handwritten/ambiguous examples should be omitted unless a specific teaching value is demonstrated.
- The previous [run #148](https://github.com/Natanon1234/Book-NL/actions/runs/48287025443) failed at the D1 photo include (the medium-muscular-artery JPEG could not be loaded); the earlier successful render does not validate the restored D1 laboratory text. A new complete-book build is required after removal of the unverified panel. Inspect the D1 restored list pages and confirm the LoF/LoT entries and figure references in that fresh render.
- Current local source recovery contains all ten original DOCX files individually. Each has been checked against its historical manifest SHA-256 and all ten match. The currently mounted ZIP wrapper itself is a 215,515,136-byte nonstandard/corrupt snapshot (`BadZipFile` when opened as a conventional ZIP); do not describe that wrapper as ZIP-integrity-verified. The original ten DOCX source files are available in the recovered working folder and match the historical inventory. The complete source content set is therefore available for comparison, although the raw ZIP/DOCX binaries have not been added to Git LFS.

D1 is not yet fully reconciled at the media-item level. Its newly active lab text is restored, but the remaining CMM233 media items still need individual disposition (included, represented by an equivalent figure/table, redundant/low-value omitted, or verification-needed).


## Latest artifact and source-input checkpoint — 9 December 2026 (run #150)

This section supersedes earlier statements in this manifest that described the currently mounted `own notes.zip` as a valid, complete ZIP, and supersedes the earlier run #145/#146/#148 pending/failed render checkpoints.

### Current source inputs

- The currently mounted `own notes.zip` is **192,757,760 bytes**, SHA-256 `e8620971a0878882f1f0220f66922244f45bc873840b26f4be6e5109c33538ac`. Opening it with Python's standard `zipfile` module raises `BadZipFile: File is not a zip file`; its ZIP central directory/CRC cannot be validated. Do not describe this mounted ZIP wrapper as intact, complete, or CRC-verified.
- All ten recovered DOCX files are present separately under the recovered-source working folder. Each opens with python-docx; each SHA-256 exactly matches its historical manifest entry; and their paragraph, embedded-media, and table counts match the inventory above. Verified totals: **4,670 non-empty paragraphs, 455 embedded images, and two DOCX tables**. This permits continued source-by-source reconciliation from the individual DOCX files, but does not certify the mounted ZIP wrapper or prove source-to-textbook completeness.
- The original archive metadata at the top of this file is a historical manifest record, not a verification of the currently mounted 192,757,760-byte wrapper. Raw source binaries remain uncommitted to Git LFS.

### Run #150 result and artifacts

- Workflow [run #150](https://github.com/Natanon1234/Book-NL/actions/runs/48290510090) completed **successfully** on source/head commit `a9b05bcf178a568a6e99ea94e0082f116dd3e4e3`. Both jobs passed: LaTeX source formatting; compile, render, and package the book.
- The render report says **36/36 PDFs validated**, **1,894/1,894 pages rendered and image-verified**, and **181 contact sheets** produced. Every page was rasterized, decoded, and checked for non-empty output and valid image dimensions. This automated check is not a substitute for human visual inspection.
- The combined `Book-NL.pdf` is **545 pages**. The total 1,894 pages across all 36 PDF outputs reconcile as: combined book 545; stand-alone appendix-chapter PDFs 413 across 17 files; appendix-volume PDFs 879 across 6 files; stand-alone main-chapter PDFs 57 across 12 files. These outputs overlap and must not be added to describe unique textbook pages.
- Artifacts: `book-nl-render-review` (ID `16278594562`, 17,800,527 bytes, expires 12 Dec 2026) and `book-nl-full-build` (ID `16279114504`, 525,435,811 bytes, expires 16 Dec 2026). Both were downloaded and inspected from the run.

### D1 render and index verification

- The stand-alone D1 PDF is **8 pages**. The combined book's physical PDF pages **177–184** contain D1 (printed page numbers 151–158). The restored `Laboratory Review` section is present on D1 pages 6–8 / combined-book physical pages 182–184, with cardiovascular histology, respiratory histology, and both gross-anatomy lab checklists.
- The D1 contact sheet was visually inspected across all eight pages. The five existing D1 figures (three thoracic/rib anatomy and two cardiac histology figures) and captions render; the restored lists are legible and show no obvious clipping or overlap. No six-photo panel or new JPEG assets are included. D1 remains at **5 figures and 1 labelled table**.
- Front matter was checked in the combined PDF: Table of Contents starts on physical PDF page 7, List of Figures on page 15, and List of Tables on page 23. D1 figures D1.1–D1.5 appear in the List of Figures; Table D1.1 appears in the List of Tables.
- The latest 545-page whole-book output has not yet received a fresh human visual review page-by-page. Earlier whole-book contact-sheet review was on a prior 543-page build. Do not describe the current 545-page build as fully human-visually validated until that review is completed.

### Current static audit and remaining work

- At source head `a9b05bc`, D1–D6 contain **282 figure environments, 113 labelled tables, 395 unique figure/table labels, 395 short captions, and 397 references**. There are zero duplicate labels, dangling references, unreferenced labelled floats, empty/overlong short captions, or missing referenced image paths.
- The six proposed CMM233 histology photographs remain candidate source mappings only; they are **not** included in the current D1 assets. The restored D1 lab text is in the current build; CMM233's 40 embedded images still need individual disposition as included, equivalent/transcribed, intentionally omitted, or verification-needed.
- Continue source reconciliation from the ten recovered DOCX files, then complete a current whole-book human contact-sheet review and resolve or explicitly accept the documented B2/B3/B8/B11 coverage gaps. Do not merge this PR without explicit instruction.


## D1 source-fidelity correction — 9 December 2026

A second direct comparison of `CMM233 Summary.docx` with the D1 TeX found places where earlier editorial elaboration had replaced the supplied wording. The following source details were restored in commit `84ea86b3286713d1e4d3b96935ded9f5b59cc5c1`:

- Internal intercostal description restored to the source's subcostal-groove origin, upper-border insertion, and rib-lowering statement (rather than the added interosseous/interchondral distinction).
- Subcostal muscle insertion restored to the source's “2–3 ribs below” wording; transversus thoracis restored to the source's sternal-xiphoid origin, 2nd–7th costal-cartilage insertion, weak expiration role, and 2nd–7th intercostal-nerve innervation.
- The intercostal-nerve sequence was restored as supplied, including its repeated “intercostal nerve” wording; no speculative correction was made.
- The subepicardial descriptor “smooth connective tissue” was restored instead of the earlier substitution “loose connective tissue”.
- The ion-channel transport sentence was moved back toward the source's wording and parenthetical variables.
- The source's heading “4 phases of heart contraction” was restored even though its following list enumerates phases 4, 0, 1, 2, and 3. The source label and sequence are flagged for author verification.
- The source's parenthetical examples “(Aorta)” and “(Vena cava sec.)” were restored to the large-artery and large-vein checklist entries.

Three bold author-verification notes in D1 flag the source's duplicated/repeated nerve wording, the muscle-origin/insertion statements, the term “smooth connective tissue”, and the mismatch between “4 phases” and the enumerated phases 0–4. These notes preserve the author's source wording and avoid silently fact-correcting it. The edits do not add or remove figures/tables. D1 remains at 5 figures and 1 labelled table. Static label/reference counts remain unchanged; a fresh full build is required to validate the edited D1 wording and the added verification notes.


## CMM233 media inventory and orphan-image cleanup — 9 December 2026

A second repository-tree inspection found that six tiny derivative D1 JPEGs had remained in the images directory even though all corresponding `\\includegraphics` references and the six-photo panel had been removed. The files were only 2.1–4.9 KB each and displayed as small, low-resolution thumbnails; they were not present in the rendered D1 PDF. They contradicted the earlier note that interim JPEGs had been removed. All six orphan files were deleted in commit `a79a6a04a7bc0ee24623cb2287b8b5bcd547ab9b`. The current D1 image directory contains only the five assets referenced by the five retained D1 figures. No D1 image path is missing and there are no additional orphan D1 histology JPEGs.

The 40 embedded CMM233 images were re-enumerated by original DOCX media filename and paragraph adjacency:

| Source media | Source use / heading | Current disposition |
|---|---|---|
| `image19.png` | Typical rib landmarks | Included as D1 typical-rib figure. |
| `image13.png` | Atypical rib structures (first/second ribs) | Included in D1 atypical-rib comparison figure. |
| `image36.png` | Atypical/floating ribs | Included as D1 floating-rib figure. |
| `image24.png` | Cardiovascular histology; heart-wall layers | Included as D1 heart-wall histology figure. |
| `image40.png` | Cardiovascular histology; endocardium/Purkinje region | Included as D1 endocardium/Purkinje figure. |
| `image31.png` | Typical extracellular/intracellular fluid composition graphic/table | Transcribed as labelled Table D1.1; numeric entries and units are retained, and uncertain entries remain marked for author verification. |

The remaining **34 images are source microscope photographs** (19 cardiovascular lab images and 15 respiratory lab images). None is currently included as an image asset in D1. Six are retained as priority candidates for future image import only after high-resolution file transfer and final caption/identity review: `image22.jpg` (myocardium), `image3.jpg` (medium/muscular artery), `image30.jpg` (olfactory epithelium), `image16.jpg` (tracheal wall), `image10.jpg` (type II pneumocyte), and `image26.jpg` (respiratory bronchiole). They appear under the matching adjacent source headings, but are **candidate source mappings, not textbook inclusions**. The other 28 microscope photographs remain unmatched pending final item-by-item disposition; they include repeated examples for the same vessel/epithelial category, additional low-contrast or unclear microscope fields, and images with handwritten/ambiguous pointers. They have not been bulk-added. Do not claim the full 40-image CMM233 inventory is reconciled until all 34 lab photographs receive an explicit include/equivalent/omit/verification decision.

The first six media items are therefore accounted for (five retained figures plus one transcribed table); the remaining 34 are explicitly marked as unrepresented/candidate or pending disposition. This distinction is source-reconciliation status, not a claim that all six candidates must be published.

### D1 source text preservation cross-check

The D1 thoracic/heart/mediastinum notes, cardiovascular histology notes, electrical-activity notes, and SUM2 laboratory checklists were compared against `CMM233 Summary.docx` paragraph sequence and adjacent media. D1 continues to list the L3/L5–L19 headings that the source provides without notes rather than inventing content. The active cardiovascular, respiratory, and gross-anatomy lab checklists preserve the source's listed structures. The source-specific details corrected in commit `84ea86b` remain in the TeX: internal/innermost intercostal wording, subcostal and transversus thoracis statements, the repeated “intercostal nerve” sequence, “smooth connective tissue”, ion-channel sentence, “4 phases of heart contraction” label, and the source's “(Aorta)” / “(Vena cava sec.)” annotations. Author-verification notes are present for ambiguous or internally inconsistent source statements.

The six deleted thumbnail JPEGs were unreferenced and are not counted among source DOCX media. The current D1 chapter still has **5 figure environments and 1 labelled table**. Latest post-cleanup build is pending; do not treat run #150 as validation of the later D1 wording and repository cleanup.


## CMM232 (chapters D9 and D10) — 24 December 2026

- CMM232 is a 142-page handwritten scan. It holds two sets of notes on the same course: a written-up review summary and the notes taken in each lecture. The summary is chapter D9 and the lecture notes are chapter D10. Where both cover a topic, both versions are kept.
- Page log:
  - Transcribed into D9: 1, 3--37, 41--44.
  - Transcribed into D10: 47--85, 87--141.
  - Blank: 2, 38, 40, 46, 142.
  - Not included, not study notes: 39, 45, 86.
- 21 of the author's drawings are kept as figures (`d9-figure-*` and `d10-figure-*`). They are cropped from the scan at 400 dpi, and neighbouring handwriting that is transcribed in the text was painted out of the crops.

## CMM233 (chapters D11 and D12) — 24 December 2026

- CMM233 is a 60-page handwritten scan of the respiratory half of the cardiovascular and respiratory course. It holds a written-up review summary (chapter D11) and the notes taken in each lecture (chapter D12). Where both cover a topic, both versions are kept.
- Chapter D1 holds the cardiovascular notes and the laboratory checklists and had no respiratory notes. It is unchanged.
- Page log:
  - Transcribed into D11: 1--21. Page 20 comes before page 19, following the author's own page numbers.
  - Transcribed into D12: 23--60.
  - Blank: 22.
- Nine of the author's drawings are kept as figures (`d11-figure-*` and `d12-figure-*`), cropped from the scan at 400 dpi. Neighbouring handwriting that is transcribed in the text was painted out of the crops.

## CMM234 (chapters D14 and D15) — 26 December 2026

- CMM234 (neuroscience and behaviour) came as three handwritten scans: `CMM234.pdf` (110 pages), a black-and-white copy of part of it (78 pages), and `CMM234_216_2` (114 pages). The first and third overlap in subject but not in pages. The written-up review summary is chapter D14 and the notes taken in each lecture are chapter D15. Where both cover a topic, both versions are kept.
- Two sheets that were cut off in the first scan were read from the black-and-white copy.
- Not included, not study notes: `CMM234_216_2` pages 1--10 (timetables with staff details). A name and student number written on two sheets were left out.
- Diagrams that were lists of labels are typed out in square brackets as text. No drawing was kept as a picture.
- Several sheets hold only the answers to practice questions. The questions were not supplied.

## MD215/CMM235 lecture scan (chapter D16) — 26 December 2026

- `215-SCAN.pdf` (184 pages) holds the handwritten notes taken in the MD215/CMM235 genitourinary lectures and the course laboratory sheets. They are chapter D16. The typed summary of the same course is chapter D6. Where both cover a topic, both versions are kept.
- `MD215 Summary-2 (2).docx` is an earlier, shorter version of the document already used for D6 and adds nothing.
- Not included, not study notes: pages 1--7 (timetable with staff names) and page 119 (personal reminders).
- The dissection plates (pages 107--117) are given as lists of labels. The cadaver photographs are not published. The photographs and micrographs in the pathology laboratory slides (pages 125--184) come from textbooks and image libraries and are also left out; their text, cases and answers are typed in full.
- All 24 timetabled lectures are represented. The first 15 minutes of the last lecture (menstrual disorders) were not written down; the sheet says to see the video.

## CMM111 (chapter D13) — 24 December 2026

- CMM111 is two typed summaries of the cell biology laboratory course: midterm (53 pages) and final (14 pages). Both are in chapter D13. The introduction and test-taking advice are almost the same in both files and are given once.
- Not reproduced: a mitosis diagram and set of micrographs from a published textbook (midterm page 35), a microscope photograph with a company copyright notice (midterm page 17, its labels are listed instead), and a link to a shared working document (final page 5). Each has an editorial note in the text.
- Pictures typed out as text, tables or equations (midterm pages): 8, 10, 11, 12, 13, 15, 19, 22, 28, 46, 47. Final: page 10.
- 23 source pictures are kept as 21 figures (`d13-figure-*`). Their origin is not recorded in the source, so image rights still need checking.

## CMM127 / CMM110 / MD212 / MD215 source reconciliation checkpoint — 9 December 2026

This checkpoint records the source-to-repository comparisons made from the ten individually recovered DOCX files. It does not certify that every source image is represented or that the B1--B11 outline is complete.

### D2 — CMM127 Midterm.docx

- Source inventory: **422 non-empty paragraphs, 26 embedded images, no DOCX tables**.
- The 26 image placements have been mapped into the research-methods chapter as **12 retained/recreated figures, 13 transcribed tables, and one sample-size formula**. The sample-size formula from source image 14 is represented as \(n=(1.96/d)^2p(1-p)\).
- The chapter structure includes epidemiology/research, clinical epidemiology, theoretical design, domain and sample, outcomes, data collection, critical appraisal, study designs, validity, sampling/allocation, sample size, and error.
- PDF-export instructions, the author's personal introduction/sign-off, test-taking advice, and the “no resources” note are non-course/editorial material and are intentionally not carried into the academic chapter.
- This establishes a reasonable content mapping for the academic D2 source, but does not mean the 26 original raster images themselves are all embedded unchanged.

### D3 — CMM110 Midterm Review Question.docx

- Source inventory: **387 non-empty paragraphs, two embedded source figures, no DOCX tables**. The two figures show ADH-related aquaporin localization and localization of wild-type/mutant CFTR.
- The current TeX retains 16 short-answer prompts, 50 multiple-choice questions, both source figures, and the 50-entry source answer list.
- The source itself labels the multiple-choice material “The Power of CHATGPT” and the response list “CHATGPT ANSWERS”. The source heading and attribution are retained. The 50 answers are now explicitly marked **unverified** and not an approved answer key.
- Initial consistency spot-check found apparent mismatches: the response to the super-resolution microscopy question describes confocal pinhole imaging; a response about the hydrophilic portion of a phosphoglyceride names a fatty-acid component; and a response about peripheral membrane proteins describes a membrane-spanning protein. The complete 50-item answer list still requires review against the questions and a reliable answer key. The answers have not been silently corrected.

### D4 — CMM110 Final (Lectures 13–21).docx

- Source inventory: **317 non-empty paragraphs**, one empty DOCX table, and **105 media parts**. The document has 108 drawing placements and 104 distinct referenced media targets; one referenced target is a 1×1 transparent placeholder used twice. This leaves 103 meaningful referenced image targets. A separate unreferenced media part, `word/media/image2.png`, is a glycolysis diagram not placed in the document body and is not counted as a source image used in the notes.
- The D4 image directory contains **96 derivative assets**. The TeX uses **86** as figure images; **10** repository assets are not directly referenced by TeX and have been dispositioned as text/table equivalents:
  - glucogenic/ketogenic amino-acid classification — represented by the amino-acid metabolic-fate table;
  - glutamine-synthase recap slides I and II — summarized in the amino-acid metabolism bullets;
  - human-genetics terminology and Mendelian terminology — represented in Human Genetics / Inheritance text;
  - hyperammonemia and urea-cycle enzyme overview — represented by prose and urea-cycle tables;
  - whole pentose-phosphate pathway overview — the oxidative and non-oxidative phases are shown separately;
  - overview of amino-acid removal by transamination/deamination — represented by separate step-focused figures and explanatory text;
  - urea-cycle disorder / hyperammonemia summary — represented by text;
  - transamination amino-acid / alpha-keto-acid pairs — represented by explanatory bullets.
- The 96 repository assets do not yet reconcile one-to-one with the 103 meaningful referenced DOCX image targets. **Seven source media targets remain without a confirmed image-asset match or explicit equivalent/omit decision.** The unreferenced glycolysis package media part is not a body placement and should not be added merely because it exists in the DOCX ZIP. Do not claim D4 image-level completeness.

#### Lecture headings without source notes

The CMM110 Final DOCX has headings for Lecture 18 (DNA replication and gene expression) and Lecture 19 (regulation of gene expression) followed only by `TODO` placeholders; there is no explanatory content or figure under those headings. Related genetic-material and gene-regulation material appears later in Lecture 21 and is represented in D4's Genome Organization and Human Genetics sections. No notes were invented under the empty Lecture 18/19 headings.

### D5 — MD212 Summary P1.docx and MD212 Summary P2.docx

- Combined source inventory: **1,658 non-empty paragraphs and 75 embedded images** (16 in P1; 59 in P2; no DOCX tables).
- The current D5 images directory has **63 derivative assets**. TeX uses **49** as figures; the remaining **14 files** have been checked against the chapter rather than treated automatically as omissions:
  - synovial-fluid findings and arthritis-onset timing graphics are transcribed into labelled comparison tables;
  - the postmenopausal osteoporosis therapy-tier graphic is represented by separate treatment-tier and dose tables;
  - the two closely repeated abnormal-calcium / bone-mineral drug-class overview graphics are consolidated into the labelled drug-class table; the associated bone-disorder flowchart remains a figure;
  - the calcium and vitamin D recommendation graphic is transcribed into a labelled table, including the source note attributing paediatric vitamin D recommendations to the American Academy of Pediatrics;
  - the phosphate-binder comparison graphic is transcribed into a table (binder, binding method, advantages, disadvantages);
  - the PTH / 1,25(OH)\(_2\)D\(_3\) / FGF23 comparison is transcribed into a table;
  - the neuromuscular-blocker pharmacokinetic/dynamic graphic is transcribed into a table, including onset, clearance, duration, and relative potency. The two red asterisks visible in the source have no key and are not reproduced.
  - the corticosteroid-adverse-effect infographic is represented by the side-effect bullets and the source's “HIGGGH HOMIE” mnemonic;
  - the respiratory-alkalosis / ionized-calcium graph is represented by the accompanying explanatory text.
  - two cartilage-growth / epiphyseal-plate images are not included as figures; the corresponding text describes hyaline-cartilage appositional/interstitial growth and the epiphyseal-plate zones. The original visuals are still available among the unreferenced assets and remain possible editorial additions.
  - the rheumatoid-arthritis treatment algorithm is not reproduced as a figure. General treatment classes and JAK-inhibitor notes are present, together with a separate general RA-treatment figure; the detailed decision-tree is not represented and remains an editorial omission/candidate.
- The source DOCX has 75 images but only 63 derivative assets are currently in the repository directory. The remaining source-to-asset differences still need individual verification; do not claim complete MD212 media reconciliation on the basis of these counts.
- Source heading-only or thin-content checks remain: L7 (back/vertebral column), L17 (leg/foot), L18 (neck), L22 (face/infratemporal region), and L27 (development of head and neck) are headings without substantive notes; L31 contains only “Nope sorry”; L32 says “See the slides” but contains retained stenosis notes. L12 includes two clinical points and is represented in D5. These source gaps are recorded, not filled by invention.

### D6 — MD215 Summary P1, P2, P3, and P4

- Combined source inventory: **1,628 non-empty paragraphs, 207 embedded images, and one DOCX table** across four source documents.
- The D6 images directory contains **207 assets**; **128** are referenced by TeX figure environments and **79** are not directly referenced. The unreferenced assets require individual source-heading and content disposition (included by equivalent table/text, duplicate, intentionally omitted, or still missing); count similarity alone does not prove correspondence.
- The recovered source parts cover L1--L5, L8--L12, L14--L15, L17--L18, and L21--L22. L6, L7, L13, L16, L19, and L20 do not appear in the four recovered DOCX files. The L22 female-reproductive-drug subheading is followed only by a `TODO`. No material was invented for these absent or placeholder-only source areas.
- D6 therefore remains incomplete at source-image level even though its chapter text and many tables/figures are present.

### B1--B11 chapter-stub check

The main-book files `chapters/chapter2.tex`, `chapter3.tex`, `chapter8.tex`, and `chapter11.tex` were reopened at current head. Each contains only its chapter title, four B-domain section headings (normal, abnormal, therapeutics, and health/social factors), and empty `\\labsec` placeholders. They contain no substantive chapter prose. These files therefore do not close the B2 (haematopoietic/lymphoreticular), B3 (central/peripheral nervous), B8 (gastrointestinal), or B11 (endocrine) content gaps identified in Appendix E. Related Appendix C/D material remains cross-domain supplementary material, not a substitute for those integrated system chapters.

The latest build run #156 (run ID `48331806095`) at head `a324e410fdf638a3e3434cc20bf17d25555d38c0` was still in progress when this audit was written. The LaTeX formatting job had passed; the full compile/render/package job had not yet completed. Its output must be checked before calling the current head render-validated.


### D6 targeted disposition of unreferenced media — 9 December 2026

The current D6 image directory has 207 assets, of which 128 are referenced by TeX and 79 are not directly referenced by an `\\includegraphics` call. A targeted visual/text comparison confirms that a number of these unreferenced assets are represented elsewhere in the TeX as transcribed tables, lists, or equivalent figures. This is a partial disposition only; **the 79-image D6 inventory is not yet fully reconciled**.

Confirmed examples:

- The former A/B/C/D/X pregnancy-category graphic (`d6-figure-medications-pregnancy-pregnancy-category-drugs.png`) is transcribed in the `Other Content` section. The TeX explicitly flags these letter categories as a former system requiring verification against current pregnancy-labeling standards.
- The two pregnancy drug-effect comparison graphics (`d6-figure-medications-pregnancy-medications-pregnancy.png` and `d6-figure-medications-pregnancy-cleft-lip-palette-causes.png`) have corresponding TeX tables for selected drugs/classes and teratogenic effects (`appendix-table-d6-drugs-and-teratogenic-effects-a/b`). The source table content, rather than the original screenshot asset, is retained.
- The oral phosphate-binder comparison is represented by `appendix-table-d6-phosphate-binder-comparison`; the potassium-sparing trade-name/product comparison by `appendix-table-d6-potassium-sparing-diuretic-products`; and the diuretic classes/site/electrolyte comparison by `appendix-table-d6-diuretic-electrolyte-effects`.
- Female reproductive physiology: the source graphics for estrogen and progesterone functions are transcribed as detailed enumerated lists; the interstitial-cell description and primordial-follicle count are in the text; the ovum/follicle developmental sequence is captured in `appendix-table-d6-development-of-ovum-and-follicle`; corpus-luteum morphology/function is retained in prose and in related figures; the basal-temperature/hormone-cycle graph is represented by the included menstrual-cycle figure. Some alternative overview slides remain candidates for editorial disposition rather than exact figure-equivalents.
- Male reproductive physiology: the hormone requirements at each spermatogenesis stage are in `appendix-table-d6-spermatogenesis-stage-hormones`; semen composition by gland is in `appendix-table-d6-semen-composition-by-gland`; myoid cells are described in text and shown in the seminiferous-tubule figure; testosterone negative feedback is described in text and shown in the HPG-axis figure; and the temperature effect on spermatogenesis is stated in text.
- Urology: the KUB/U/S/IVP investigation items, extraperitoneal bladder-injury catheterization, conservative-versus-operative notes, and acute/chronic urinary retention descriptions are transcribed in the related urology subsections. The drug-induced urinary-incontinence comparison is represented by `appendix-table-d6-drug-induced-urinary-incontinence`; the definition of urinary incontinence is stated in text.

These examples account for content in specific source images but do not mean every screenshot/diagram has an exact one-to-one replacement. In particular, some female-reproductive summary visuals, D6 normal-flora and urine-specimen teaching images, medication recap slides, and pathology/KUB visuals still require image-by-image review to decide whether they are duplicated by other figures, fully represented in text/tables, low-value, or should be added as figures. Preserve the source assets until that review is finished; do not delete images solely because they are unreferenced.


### Additional D6 text/table-equivalence checks — 9 December 2026

Further comparison of D6 source images with the rendered TeX structure confirms that the unused-image count must not be interpreted as a missing-content count:

- **Female reproductive physiology:** the source graphics labelled “Functions of Estrogen” and “Functions of Progesterone” correspond to detailed enumerated TeX lists, including effects on ovarian follicles, uterus, fallopian tubes, cervix, and mammary glands. The “6 million primordial follicles” sequence is stated in text and the development sequence is tabulated in `appendix-table-d6-development-of-ovum-and-follicle`. The theca-derived ovarian interstitial-cell description is transcribed. The unreferenced basal-temperature/estradiol/progesterone graph is equivalent to the included menstrual-cycle hormone/temperature figure. A separate lifecycle-stage graphic and other overview slides still need editorial disposition.
- **Male reproductive physiology:** the unreferenced stage/hormone graphic is transcribed into `appendix-table-d6-spermatogenesis-stage-hormones`; semen source/volume/composition is presented in `appendix-table-d6-semen-composition-by-gland`; myoid cells appear in both explanatory text and the seminiferous-tubule architecture figure; testosterone negative feedback is in the text and HPG-axis figure; increased temperature as an inhibitor of spermatogenesis is stated in text. This accounts for several unused male-reproductive assets as equivalent content, not omitted subject matter.
- **Micturition and urinary incontinence:** the unreferenced urinary-incontinence definition is stated in text, and the drug-induced incontinence graphic is represented by `appendix-table-d6-drug-induced-urinary-incontinence`. Acute, chronic, and acute-on-chronic retention descriptions are retained in text.
- **Urinary specimen / urinalysis:** the source image group includes collection and preservation instructions, urine volume and specific-gravity interpretations, odour and pH associations, reagent-strip colours, proteinuria, RBC morphology, WBC forms, casts, crystals, parasites, and urine culture. The D6 TeX contains corresponding detailed figures, source-derived tables, and explanatory bullets (including urine collection/preservation, specific gravity, pH, proteinuria, cellular elements, casts, crystals, and organisms). The exact original screenshots are not all used as figure files. Remaining individual image-to-table matches should still be spot-checked before declaring this media group closed.
- **Normal genitourinary flora:** the text preserves urethral microbiota, defence mechanisms, organisms, sexual-activity association, Trichomonas, Lactobacillus-dominant vaginal ecology, antimicrobial activity, and Candida risk. Related tables and selected figures are included; the remaining overview screenshots need a final duplicate/low-value/content-equivalence decision.
- **Urology:** the source graphics for KUB/U/S/IVP investigations, bladder-injury management (including prolonged catheterization for extraperitoneal injury), and acute urinary retention correspond to the investigation/treatment bullets and retention subsections. The related urology material is also covered by retained figures for urethral anatomy, renal cysts, prostate cancer, torsion, and obstructive uropathy.

The 79 D6 files remain unreferenced at file-path level. These checks show that several are transcribed, duplicates, or alternate views; they do **not** resolve every individual D6 file. Keep all derivative source assets until each remaining image is tagged as equivalent/transcribed, duplicate/alternate, intentionally omitted, or image-import candidate.

## CMM334 and CMM331 (chapter D8) — 24 December 2026

- CMM334 (one handwritten page) is the "Principles of Endocrinology" section of D8.
- CMM331 is a 104-page scan. Its file name says haematology, but the content is endocrinology. Page log:
  - Transcribed into D8: 1 (the CMM334 page), 3, 5--7, 9--13, 15--17, 19--27, 29--31, 33, 35--41, 43--49, 59--62 (histology figures), 79--97.
  - Blank or header only: 2, 4, 8, 14, 18, 28, 42, 50, 98, 104.
  - Stray sheets already covered in D5: 32, 34.
  - Not included, teaching handouts or slides that are not the author's own: 51--58, 99--103, and the pineal gland panel on 62.
  - Not included, not study notes: 63--78.
- The first practice examination is incomplete in the scan: only questions 1--11 and 20--35 and the explanations for questions 32--50 are present.
