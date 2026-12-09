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


## Editorial and source reconciliation update — 9 December 2026

- D1 now uses two existing CMM233 source photos with clear exam value: the histologic layers of the heart wall and the endocardium/subendocardial Purkinje-fibre region. Together with the three existing thoracic-anatomy images, D1 references five image assets. No external histology images were introduced.
- D3 retains the existing aquaporin-localization immunofluorescence and CFTR wild-type/mutant electron-microscopy figures because they demonstrate transporter localization and a clinically relevant molecular defect.
- D5 retains explanatory diagrams for muscle organisation, osteoid mineralisation, and bone remodelling. The two lower-value cartilage/growth-plate micrographs were removed in the earlier PR update. The bone-remodelling asset retains its original filename for source traceability, but its semantic figure label is now \`d5-bone-remodelling-interface\`; an editorial verification note records that the image shows a general bone-remodelling interface rather than specifically the basolateral exocytosis process described in the neighbouring source note.
- D6 retains the nephron-architecture, ovarian follicle-stage, sperm-maturation, and seminiferous-tubule cross-sectional schematic diagrams because they are useful structural and process references. The isolated seminiferous-tubule micrograph was removed in the earlier PR update; the retained schematic is not a micrograph and its caption now describes the visible cellular architecture. A second copy of the six-row nephron-segment/transporter/hormone/diuretic table was removed; the source-transcribed table from MD215 Summary_P1 remains in its original location and is now cross-referenced from the later pharmacology section.
- The D6 image asset named \`d6-figure-histology-urinary-dendritic-cells-mononuclear-phagocyte.png\` is a renin--angiotensin--aldosterone/tubuloglomerular-feedback infographic, not a dendritic-cell histology image. Its in-text caption and semantic label already describe the visible content accurately; the legacy asset filename is retained.

A fresh re-access of the uploaded file \`own notes.zip\` on 9 December 2026 found a **203,522,048-byte** file with a missing ZIP central directory. Six DOCX entries were fully recoverable (MD212 Summary P2, MD215 Summary_P1, CMM127 Midterm, MD215 summary p3, MD215 summary p4, and MD215 Summary p2); a later entry was truncated. This upload is not byte-identical to the 252,706,320-byte archive recorded in the original inventory above, and the remaining files could not be verified from this copy. Do not mark archive-wide reconciliation complete on the basis of this partial upload. The original ZIP/DOCX binaries also remain absent from Git LFS.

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
- A full source-archive match remains blocked: the latest ZIP was truncated and is not byte-identical to the historical archive inventory. The manifest's earlier source mapping/counts are audit evidence, not proof that every original asset has been reconciled.
