# Publisher archives in PMC's store: what the reader settles, and what it costs

**Subjects:** the archive reader of RM774 (`just_dna_enricher.literature`, `_SupplementReport`), on real
`.tgz` and `.zip` supplements. Asked by RM815, whose numbers set RM801's reading budget.
**Basis:** PMC's open-data store (`pmc-oa-opendata.s3.amazonaws.com`) on 2027-01-01, read by commit
`14586fc6` (branch `build/017-s290`, merged into `build/017-reader`).
**Date of analysis:** 2027-01-01.

**This is evidence, never contract**, the standing rule for everything under `docs/probes/`. No `RMn` is
filed here.

## 0. Summary

| Question | Answer |
|---|---|
| Quotes whose verdict an archive changes (set 1) | **0**. No quoted article has an archive |
| Articles searched to the end (set 2) | 118 |
| Slowest article to read | `PMC6281024`, 33.2 s in the run, 37.6 s in the slowest of three repeats |
| Reading budget for RM801, by the entry's rule | **2 minutes** |
| Download rule (slowest article within 150 s) | **holds**: `PMC6171561`, 8.9 s with its listing. Store only, see § 4 |
| Articles reaching the 200-file cap | **0**. Most counted: 28. In 18 articles the allowance hid some files (§ 3) |
| Archives read wrongly | **0** of 469 |

Two defects in the article-body reader turned up beside the question (§ 6). Neither is in the archive reader.

## 1. What was asked, and how it was run

Set 1 asks whether reading archives changes a verdict on a quote the reference examples make. Set 2 asks what
reading costs when nothing stops the search early.

Each article went through `_search_quotes`, the function the literature pass calls for an article's quotes, with the
package's client, its default 100 MB allowance, its 0.5 s pacing and its 300 s limit a file. One article at a time, one
request in flight, at nice 18. The clocks wrap the reader's own functions from outside. The HTTP transport is wrapped
too, to keep each downloaded file. No package file was changed.

What differs from a real run of the pass:

- **`enrich_literature` itself was not called.** It also asks PubMed and Crossref, whose clients look for credentials in
  a `.env`, and the run was to read none. Existence, DOI and licence checks were therefore not run.
- **The article body came from the store's JATS file**, parsed by the package's `_jats_article`. The pass asks Europe PMC
  for it.
- **Europe PMC's `supplementaryFiles` archive was blocked**, to keep files to one source. The wrapper answered those
  requests with a 404 and recorded them.
- **Europe PMC's search was used for metadata only**: three searches that define set 2 (`survey_lib.py`'s own), and the
  PMID to PMCID lookup for set 1. No file came from it.

"Seconds reading" is the whole search less the downloads and the listing, so it includes unpacking and matching. It is wall
time on a shared host. "MB unpacked" is what the article was charged beyond its downloads, Office parts included.

## 2. Set 1, the misses

The CSV files of `reference_examples/` cite 124 PubMed ids. 83 have a PMCID. 51 are open access with a supplement flag, and the
store lists supplement files for all 51. **2 of the 51 hold an archive**, as on 2026-12-29:

| PMID | Article | Module | Archive | Quotes on it |
|---|---|---|---|---|
| 35195259 | PMC9076396 | `metaprs_cad` | `ehac093_supplementary_data.zip` | 0 |
| 38789058 | PMC12048010 | `hfe_hemochromatosis` | `NIHMS2077411-supplement-Supplementary_Materials.zip` | 0 |

The 51 are the cited articles, not the quoted ones. Only `longevity_studies` carries quotes: 7 rows, of which 6
name a PubMed id (4 articles) and one cites a preprint by DOI alone. None of the 4 articles has an archive. **The set as specified is
empty, so no verdict can differ.**

The six quotes were run both ways anyway, as a control. Archives were left unread by setting the reader's tuple of archive
suffixes, `literature._ARCHIVES`, to `()`. An archive is then an `unsupported type`, as before RM774.

| PMID | Article | Quote begins | Archives read | Archives unread | Differs |
|---|---|---|---|---|---|
| 29227965 | PMC5764389 | Subjects meeting inclusion criteria (Table 1) | not found, `supplement` | the same | no |
| 30642433 | PMC6333444 | Summary statistics for the 1,012,240 | found, `fulltext` | the same | no |
| 30642433 | PMC6333444 | N – Number of lives used | found, `fulltext` | the same | no |
| 30642433 | PMC6333444 | A1 – the effect allele | found, `fulltext` | the same | no |
| 31413261 | PMC6694136 | Consistent with previous reports | found, `fulltext` | the same | no |
| 32678081 | PMC7366647 | We explored three public | not found, `fulltext` | the same | no |

The two not found are both in the article, checked by eye in its XML. § 6 says why they are missed.

The preprint was not run: its files are not in PMC's store. The two articles with an archive were read with set 2's phrase,
and are listed first in § 3.

## 3. Set 2, the limits

The three searches gave 80, 30 and 59 articles. Of these, 80, 25 and 13 hold an archive, the same counts as RM774's sample. All 118
were run. The phrase asked for was `zqxv RM815 no article contains this phrase vxqz`, found in none.

Totals over the 118 (the two cited articles excluded):

| Measure | Value |
|---|---|
| Files read whole / read with a gap | 230 / 83 |
| Files inside archives, as the reader counted them | 522 |
| Downloaded / unpacked | 987 MB / 834 MB |
| Seconds downloading / listing / reading | 243 / 42 / 255 |
| Median article, seconds reading | 0.8 |
| Articles over 10 s of reading | 4 |
| Articles where no file could be read | 23 |

| Type | Files | MB | Seconds | Slowest file, s |
|---|---|---|---|---|
| `.pdf` | 88 | 92.3 | 105.6 | 16.7 |
| `.xlsx` | 75 | 5.8 | 70.8 | 18.5 |
| `.docx` | 137 | 37.4 | 15.6 | 0.7 |
| `.txt` and `.csv` | 13 | 0.2 | under 0.1 | under 0.1 |

The other 63 s of reading are unpacking, matching and the reader's own work.

| Left unread | Files or parts of files | Articles |
|---|---|---|
| unsupported type | 430 | 61 |
| over the 100 MB allowance | 61 | 18 |
| a Word file's images, equations or symbols | 59 | 24 |
| an archive inside the archive | 45 | 20 |
| a PDF page with no text layer | 11 | 4 |
| a workbook's charts, images or comments | 11 | 6 |
| a formula with no cached value | 2 | 1 |
| the 200-file cap, an unreadable archive or member, a time limit | 0 | 0 |

Of the unsupported files, 328 are `.jpg`. 15 are old Word `.doc` and 5 old Excel `.xls`.

**The allowance is the limit that real archives reach, and the file cap is not.** 39 archives, in 15 articles, were too large for what was
left of the allowance and were not downloaded. The largest is 935 MB. Nobody has counted their files, so the cap is
unreached under the default allowance only. The largest count over the archives that were downloaded is 47 files,
in PMC7425125, where the reader counted 27 before the allowance ran out.

In the tables, † marks an article for which the pass would also have asked Europe PMC (§ 6.1). An article's versions are
all read, so a file kept from one version to the next counts once in each.


**cited** (2 articles)

| Article | Read (whole + with a gap) | Archive members counted | Unread, by reason | MB down | MB unpacked | s down | s reading | of which, by type |
|---|---|---|---|---|---|---|---|---|
| PMC9076396 | 1 + 1 | 2 | Word part 1 | 3.5 | 11.7 | 1.0 | 4.3 | docx 1.0, xlsx 2.9 |
| PMC12048010 | 1 + 1 | 2 | Word part 1 | 3.9 | 29.6 | 0.9 | 65.1 | docx 0.2, xlsx 63.2 |

**F1000Research** (80 articles)

| Article | Read (whole + with a gap) | Archive members counted | Unread, by reason | MB down | MB unpacked | s down | s reading | of which, by type |
|---|---|---|---|---|---|---|---|---|
| PMC8931447 | 0 + 0 | 0 | allowance 1 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| PMC11301133 | 0 + 0 | 6 | type 14 | 8.7 | 8.7 | 2.9 | 0.5 | - |
| PMC7968529 | 0 + 0 | 15 | type 29 | 38.2 | 38.4 | 6.7 | 4.1 | - |
| PMC7670479 | 0 + 0 | 3 | type 3 | 11.7 | 11.7 | 1.7 | 0.6 | - |
| PMC7684678 | 0 + 0 | 1 | allowance 2 | 68.5 | 0.0 | 5.0 | 0.1 | - |
| PMC7477647 † | 4 + 0 | 28 | type 24, allowance 1 | 34.9 | 36.0 | 4.0 | 3.6 | xlsx 0.9 |
| PMC8958977 | 0 + 0 | 0 | allowance 2 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| PMC7425125 † | 2 + 0 | 27 | type 23, allowance 6 | 64.7 | 35.3 | 5.1 | 5.4 | xlsx 1.9 |
| PMC7309417 | 0 + 0 | 4 | type 7 | 13.2 | 13.8 | 2.1 | 2.2 | - |
| PMC6652103 | 1 + 0 | 1 | none | 0.2 | 0.2 | 0.5 | 8.6 | pdf 8.6 |
| PMC6480958 | 1 + 0 | 1 | none | 0.2 | 1.2 | 0.6 | 0.1 | docx 0.1 |
| PMC6402079 | 1 + 0 | 1 | none | 0.2 | 1.1 | 0.5 | 1.0 | xlsx 0.8 |
| PMC6357995 | 0 + 4 | 4 | PDF page without text 4 | 0.3 | 0.5 | 1.4 | 0.8 | pdf 0.7 |
| PMC6489523 † | 2 + 1 | 5 | allowance 2, type 2, Word part 1 | 5.2 | 11.4 | 2.3 | 1.2 | docx 0.4 |
| PMC6406175 † | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.5 | 0.3 | xlsx 0.2 |
| PMC6468707 † | 2 + 0 | 4 | type 3, nested 2 | 0.0 | 0.5 | 1.5 | 0.8 | docx 0.5 |
| PMC6426098 | 2 + 0 | 2 | none | 0.0 | 0.3 | 0.9 | 0.1 | docx 0.1 |
| PMC6530604 † | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.5 | 0.4 | xlsx 0.2 |
| PMC6915813 † | 0 + 2 | 2 | type 2, workbook part 2 | 0.5 | 1.9 | 0.8 | 4.1 | xlsx 3.8 |
| PMC6544131 † | 0 + 2 | 4 | type 2, Word part 2 | 0.1 | 1.1 | 2.1 | 0.8 | docx 0.5 |
| PMC6852292 † | 2 + 0 | 3 | nested 1 | 0.1 | 0.3 | 1.3 | 0.6 | xlsx 0.5 |
| PMC6281009 † | 0 + 0 | 0 | allowance 1 | 0.0 | 0.0 | 0.0 | 0.4 | - |
| PMC6357992 † | 2 + 0 | 2 | none | 0.0 | 0.2 | 0.8 | 0.5 | xlsx 0.5 |
| PMC6823898 † | 3 + 0 | 3 | none | 0.0 | 0.4 | 1.0 | 0.9 | xlsx 0.9 |
| PMC6584968 † | 6 + 0 | 6 | type 6 | 0.1 | 0.6 | 2.1 | 1.7 | docx 0.1, xlsx 1.3 |
| PMC6456833 | 1 + 1 | 2 | Word part 1 | 0.0 | 0.5 | 1.0 | 0.2 | docx 0.1 |
| PMC6396844 † | 0 + 0 | 8 | type 17, nested 2, allowance 8 | 54.4 | 42.9 | 5.1 | 2.6 | - |
| PMC6419979 † | 2 + 0 | 5 | type 3, nested 2 | 3.3 | 12.7 | 2.0 | 2.5 | pdf 1.3 |
| PMC6305238 † | 2 + 0 | 2 | none | 0.0 | 0.2 | 0.7 | 0.8 | xlsx 0.7 |
| PMC6556997 † | 6 + 0 | 6 | type 4 | 0.1 | 0.9 | 2.1 | 3.5 | docx 0.2, xlsx 3.0 |
| PMC6283379 † | 4 + 0 | 4 | type 2 | 0.0 | 0.0 | 1.7 | 0.3 | - |
| PMC8210691 | 0 + 2 | 4 | type 3, workbook part 2 | 10.9 | 11.3 | 2.0 | 1.6 | xlsx 0.7 |
| PMC6659763 † | 1 + 2 | 4 | type 1, Word part 2 | 0.7 | 39.2 | 1.5 | 1.2 | docx 0.7, xlsx 0.2 |
| PMC6290969 † | 2 + 2 | 4 | type 3, workbook part 2 | 0.9 | 1.2 | 1.3 | 7.6 | pdf 6.6, xlsx 0.6 |
| PMC6468736 † | 1 + 0 | 1 | none | 0.0 | 0.3 | 0.5 | 0.6 | xlsx 0.6 |
| PMC6208699 | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.5 | 0.6 | xlsx 0.6 |
| PMC6347033 † | 2 + 1 | 4 | type 1, Word part 1 | 1.5 | 3.9 | 1.9 | 0.5 | docx 0.2, pdf 0.1, xlsx 0.1 |
| PMC6707402 | 2 + 0 | 2 | type 2 | 0.0 | 0.3 | 1.0 | 0.1 | docx 0.1 |
| PMC6441880 † | 2 + 0 | 6 | type 12, nested 3, allowance 2 | 48.7 | 51.1 | 3.8 | 4.2 | pdf 1.6 |
| PMC6415334 | 2 + 0 | 2 | type 6 | 2.7 | 2.9 | 0.8 | 1.2 | pdf 1.0 |
| PMC6611135 † | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.5 | 0.4 | xlsx 0.1 |
| PMC6305208 † | 1 + 1 | 2 | Word part 1 | 0.1 | 0.4 | 1.0 | 0.3 | docx 0.2 |
| PMC6206614 | 2 + 0 | 2 | none | 0.0 | 0.8 | 0.9 | 4.0 | docx 0.1, xlsx 3.8 |
| PMC6281024 † | 10 + 4 | 14 | type 9, formula without a cached value 2, PDF page without text 2 | 1.3 | 13.6 | 6.4 | 33.2 | docx 0.2, pdf 1.6, xlsx 31.1 |
| PMC6376254 † | 6 + 0 | 6 | type 3 | 3.3 | 3.6 | 1.8 | 2.4 | pdf 2.2 |
| PMC6221075 † | 0 + 0 | 2 | type 4, nested 2 | 0.1 | 0.1 | 1.0 | 0.4 | - |
| PMC6844134 † | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.5 | 0.3 | xlsx 0.1 |
| PMC7025771 | 4 + 4 | 8 | Word part 4 | 0.4 | 3.9 | 3.0 | 1.7 | docx 1.6 |
| PMC6234738 † | 1 + 1 | 5 | type 5, nested 1, Word part 1, allowance 7 | 26.0 | 73.9 | 2.9 | 5.6 | docx 0.1, pdf 0.8 |
| PMC7076337 | 0 + 0 | 3 | type 9 | 0.5 | 0.6 | 1.5 | 0.1 | - |
| PMC6234746 † | 2 + 4 | 15 | type 15, allowance 3, Word part 4 | 35.3 | 59.4 | 5.9 | 6.3 | docx 0.7, pdf 1.8 |
| PMC6584970 † | 3 + 3 | 6 | type 8, Word part 3 | 0.1 | 1.3 | 2.3 | 1.1 | docx 0.9 |
| PMC6234719 † | 1 + 0 | 1 | none | 0.0 | 0.2 | 0.5 | 0.3 | xlsx 0.3 |
| PMC6206607 † | 0 + 0 | 1 | nested 1 | 0.0 | 0.0 | 0.5 | 0.3 | - |
| PMC6248266 | 0 + 2 | 2 | type 4, Word part 2 | 0.0 | 0.3 | 1.0 | 0.2 | docx 0.2 |
| PMC6464069 † | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.6 | 0.3 | xlsx 0.2 |
| PMC6644830 | 3 + 0 | 3 | type 14 | 3.2 | 3.5 | 1.0 | 11.4 | pdf 11.1 |
| PMC6305207 † | 0 + 0 | 1 | nested 1 | 0.1 | 0.1 | 0.5 | 0.3 | - |
| PMC6234749 † | 0 + 6 | 12 | type 14, allowance 6, workbook part 3, Word part 3 | 5.8 | 15.8 | 5.2 | 6.1 | docx 0.3, xlsx 4.4 |
| PMC6173118 † | 0 + 0 | 1 | nested 1 | 8.1 | 8.1 | 1.0 | 0.5 | - |
| PMC6509956 † | 8 + 0 | 8 | none | 1.1 | 1.7 | 2.8 | 6.0 | pdf 4.2, xlsx 1.6 |
| PMC6173120 † | 0 + 0 | 1 | type 1 | 0.0 | 0.1 | 0.7 | 0.2 | - |
| PMC6281017 † | 2 + 0 | 14 | type 16 | 0.5 | 0.9 | 6.4 | 1.9 | pdf 1.5 |
| PMC6347038 † | 2 + 2 | 9 | type 5, nested 1, Word part 2, allowance 1 | 36.8 | 42.3 | 5.1 | 4.3 | docx 0.3 |
| PMC6249637 † | 6 + 0 | 8 | type 2, nested 2 | 0.2 | 1.7 | 3.6 | 0.8 | docx 0.4 |
| PMC6281013 | 2 + 0 | 2 | type 1 | 0.0 | 0.3 | 1.0 | 0.1 | docx 0.1 |
| PMC6178904 † | 1 + 0 | 2 | allowance 2 | 63.7 | 0.1 | 4.1 | 0.2 | xlsx 0.1 |
| PMC6259492 † | 0 + 1 | 1 | workbook part 1 | 0.0 | 0.3 | 0.6 | 0.3 | xlsx 0.3 |
| PMC6137409 | 2 + 0 | 2 | none | 0.2 | 0.2 | 0.7 | 1.1 | pdf 1.1 |
| PMC6738191 † | 6 + 0 | 6 | type 8 | 0.1 | 1.0 | 1.6 | 3.3 | xlsx 3.3 |
| PMC6234742 | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.6 | 0.0 | - |
| PMC6134332 † | 2 + 0 | 6 | type 6 | 0.1 | 0.4 | 3.0 | 0.4 | - |
| PMC6206604 † | 0 + 0 | 1 | nested 1 | 1.6 | 1.6 | 0.6 | 0.3 | - |
| PMC6124375 | 1 + 1 | 2 | Word part 1 | 0.0 | 0.4 | 1.0 | 0.1 | docx 0.1 |
| PMC6290977 † | 0 + 0 | 1 | type 2, allowance 3 | 84.2 | 0.0 | 4.5 | 0.0 | - |
| PMC6173132 † | 0 + 1 | 2 | nested 1, Word part 1 | 0.1 | 0.2 | 1.1 | 0.3 | docx 0.1 |
| PMC6208568 † | 1 + 0 | 1 | none | 0.0 | 0.0 | 0.7 | 0.2 | - |
| PMC6343231 † | 0 + 0 | 10 | type 8, nested 10 | 39.3 | 39.3 | 6.6 | 2.2 | - |
| PMC6124388 † | 0 + 0 | 1 | nested 1 | 0.1 | 0.1 | 0.5 | 0.3 | - |
| PMC6124381 | 0 + 0 | 2 | nested 1, type 1 | 12.8 | 13.1 | 1.3 | 1.0 | - |

**Wellcome Open Research** (25 articles)

| Article | Read (whole + with a gap) | Archive members counted | Unread, by reason | MB down | MB unpacked | s down | s reading | of which, by type |
|---|---|---|---|---|---|---|---|---|
| PMC10620852 | 0 + 0 | 0 | type 13, allowance 2 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| PMC7405262 | 0 + 0 | 1 | type 4, allowance 3 | 88.5 | 0.0 | 4.3 | 0.1 | - |
| PMC6367660 | 0 + 0 | 1 | type 1 | 2.1 | 2.5 | 0.7 | 0.4 | - |
| PMC6329041 | 2 + 0 | 2 | none | 0.0 | 0.1 | 0.9 | 0.2 | xlsx 0.2 |
| PMC6259598 | 6 + 0 | 12 | type 5, nested 6 | 11.6 | 12.0 | 7.5 | 12.7 | pdf 11.6 |
| PMC6081977 | 6 + 0 | 6 | type 6 | 0.1 | 2.2 | 2.6 | 0.5 | docx 0.5 |
| PMC6305241 | 8 + 0 | 8 | type 9 | 1.9 | 2.1 | 2.3 | 4.4 | pdf 4.2 |
| PMC6234743 | 6 + 4 | 10 | type 7, Word part 4 | 0.8 | 9.9 | 4.7 | 0.5 | docx 0.3 |
| PMC6338129 | 2 + 0 | 2 | none | 0.0 | 0.2 | 1.0 | 0.0 | - |
| PMC6073094 | 3 + 0 | 7 | type 10, allowance 9 | 83.8 | 14.1 | 6.6 | 1.3 | docx 0.8 |
| PMC6137410 | 10 + 6 | 16 | type 3, Word part 6 | 10.4 | 33.9 | 7.2 | 3.7 | docx 1.2, pdf 0.8 |
| PMC6171561 | 8 + 2 | 22 | type 21, Word part 2 | 6.7 | 22.1 | 8.6 | 4.9 | pdf 1.2, xlsx 2.4 |
| PMC6305234 | 0 + 1 | 1 | Word part 1 | 0.7 | 3.7 | 0.6 | 0.8 | docx 0.6 |
| PMC6206618 | 2 + 4 | 6 | type 4, PDF page without text 4 | 0.6 | 0.8 | 2.9 | 1.7 | pdf 1.4 |
| PMC5954342 | 8 + 0 | 8 | none | 1.9 | 2.4 | 3.3 | 7.0 | docx 0.3, pdf 6.4 |
| PMC6290971 | 4 + 0 | 4 | type 2 | 0.8 | 1.2 | 1.7 | 2.9 | docx 0.2, pdf 2.6 |
| PMC6259593 | 0 + 6 | 6 | type 2, Word part 6 | 5.4 | 17.7 | 2.3 | 3.5 | docx 2.6 |
| PMC6134339 | 7 + 0 | 9 | type 22 | 41.6 | 48.0 | 5.7 | 28.0 | pdf 23.6, xlsx 1.0 |
| PMC6234741 | 0 + 4 | 8 | type 6, Word part 4, nested 4 | 27.9 | 28.8 | 5.4 | 2.8 | docx 0.5 |
| PMC6352926 | 3 + 0 | 3 | none | 1.6 | 1.7 | 1.1 | 1.3 | pdf 1.1 |
| PMC5930551 | 0 + 1 | 1 | type 3, Word part 1 | 0.6 | 1.5 | 0.6 | 0.1 | - |
| PMC6372971 | 0 + 2 | 8 | type 5, Word part 2, nested 2 | 0.5 | 1.4 | 3.9 | 0.2 | docx 0.1 |
| PMC6234721 | 8 + 4 | 12 | type 1, Word part 4 | 0.5 | 1.5 | 5.3 | 2.4 | docx 0.2, pdf 1.8, xlsx 0.2 |
| PMC6178907 | 1 + 0 | 1 | none | 0.0 | 0.0 | 0.5 | 0.1 | xlsx 0.1 |
| PMC6171563 | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.6 | 0.0 | - |

**genetics, 2024** (13 articles)

| Article | Read (whole + with a gap) | Archive members counted | Unread, by reason | MB down | MB unpacked | s down | s reading | of which, by type |
|---|---|---|---|---|---|---|---|---|
| PMC11722758 | 1 + 0 | 1 | none | 0.3 | 0.4 | 0.7 | 0.3 | pdf 0.3 |
| PMC11641632 | 3 + 0 | 3 | none | 0.2 | 0.2 | 0.7 | 1.4 | pdf 1.3, xlsx 0.1 |
| PMC11768335 | 1 + 0 | 1 | none | 0.7 | 0.7 | 0.6 | 0.8 | pdf 0.8 |
| PMC11721630 | 1 + 0 | 1 | none | 0.2 | 0.2 | 0.5 | 0.7 | pdf 0.7 |
| PMC11596321 | 3 + 0 | 3 | none | 0.0 | 0.2 | 0.5 | 1.5 | xlsx 1.5 |
| PMC11675177 | 0 + 1 | 1 | workbook part 1 | 0.0 | 0.1 | 0.6 | 0.5 | xlsx 0.5 |
| PMC11593446 | 1 + 0 | 1 | none | 0.0 | 0.1 | 0.6 | 0.4 | pdf 0.4 |
| PMC11545172 | 1 + 0 | 1 | none | 0.1 | 0.1 | 0.6 | 0.8 | pdf 0.7 |
| PMC11678387 | 1 + 0 | 1 | none | 0.1 | 0.1 | 0.6 | 0.4 | pdf 0.4 |
| PMC11677773 | 0 + 1 | 1 | PDF page without text 1 | 0.3 | 0.3 | 0.6 | 1.2 | pdf 1.2 |
| PMC11676378 | 1 + 0 | 1 | none | 0.7 | 0.7 | 0.6 | 0.3 | pdf 0.3 |
| PMC11640799 | 1 + 0 | 1 | none | 0.2 | 0.2 | 0.6 | 0.4 | pdf 0.4 |
| PMC11591944 | 3 + 0 | 5 | type 2 | 0.5 | 2.2 | 0.6 | 2.5 | pdf 0.3, xlsx 2.1 |

## 4. What the numbers decide

**Reading budget: 2 minutes an article.** The rule is twice the slowest article of set 2, rounded up to a whole minute, and not under 2.
`PMC6281024` took 33.2 s in the run and 23.6, 30.4 and 37.6 s in three repeats from disk. Twice the worst is 75 s. Two workbooks of
569 kB, one in each version, take most of it. `PMC6134339` was second, at 28.0 s, and 29.4, 29.9 and 29.1 s repeated.

One figure outside set 2 is worth knowing. The cited article `PMC12048010` took **65.1 s**, for one workbook of 3.6 MB (25 MB unpacked).
It used 12 s of processor time, so most of the wait was the host. It fits in 2 minutes. Had the rule covered it, the budget would be 3.

No reading was cut short. Packed PDFs share 60 s an article, and the article that used most of it had 37 s left.

**Download rule: holds, for the store.** The slowest article, `PMC6171561`, spent 8.6 s on 22 files and 0.3 s on the listing, against a
limit of 150 s. Half a second a file of that is the client's pacing. The slowest single file took 5.0 s for 68 MB.
Europe PMC's archive was not measured, and RM671 found it slow: its server takes 10 to 65 s before the first byte.
The pass would have asked for it in 53 of the 118 articles (§ 6.1).

**Conditions that send RM801 back to the pm:**

| Condition | Met |
|---|---|
| The budget passes 10 minutes | no |
| The download rule fails | no |
| An article reaches the 200-file cap | no |

## 5. Archives read wrongly

None found. Each of the 469 downloaded archives was listed with Python's `tarfile` or `zipfile`, names and sizes only, and compared with the
reader's report. They hold 549 files: 317 were parsed at their full size and 209 named as unread. The other 23 come after the point where
the allowance ran out, in an archive itself named under `size cap`. No file was unaccounted for, and no parser raised an error.

This shows that no file was lost or cut. It does not compare the extracted text with the documents.

## 6. Two defects beside the question

Both are in how an article's body is read, and both were reproduced on the store's XML.

### 6.1 A licence link inside a supplement is taken for a file name

`_jats_article` takes every `xlink:href` inside `<supplementary-material>` as the name of a supplement. F1000Research puts
the data's licence there, so `http://creativecommons.org/publicdomain/zero/1.0/` becomes a file called `1.0`:

```xml
<supplementary-material id="DS0" ...>
  <media xlink:href="f1000research-8-18382-s0000.tgz" .../>
  <permissions><license xlink:href="http://creativecommons.org/publicdomain/zero/1.0/">...
```

That is from `PMC6406175`. `<ext-link>` does the same with a DOI or an accession (`MN633285.1` in PMC7477647), and three names are an unfilled
template, `${data-license-link}`. The store has no such file, so the pass asks Europe PMC for its archive and reports the name unread.

It affects **53 of the 80 F1000Research articles** and none of the other 38. In 12 of the 53 nothing else was left unread, so this alone
keeps a miss open: 24 of the 118 searches were complete, and 36 would be. With the request unblocked the name should still be
unread, as `missing from archive`. That part was read from the code and not run.

### 6.2 A quote across inline markup is missed

The body's text is joined with a space at every tag. A quote cut from the page has none there:

| Article | The quote | The text searched |
|---|---|---|
| PMC5764389 | `(Table 1) were` | `(Table 1 ) were`, from `(Table <xref>1</xref>)` |
| PMC7366647 | `(N = 300,477` and `Ncases` | `( N = 300,477` and `N cases`, from `<italic>N</italic><sub>cases</sub>` |

The first is the worse one. All of that article's supplements were read, so the miss is **settled**: the pass would record a quote
that is in the paper as absent from it.

## 7. What was not covered

- The contents of the 39 archives over the allowance, 9.6 GB in all.
- Europe PMC's archive route and the preprint route.
- The text itself, as § 5 says.
- How many real misses archives settle. The reference examples cannot answer it, since none of their quotes is on such an article.

Disk use was 1.0 GB, against a bound of 20 GB.

## 8. How to re-run it

The scripts are in `/data/just-dna-repro/s290/rm815/scripts/`, outside the repository. From a checkout of the reader:

```bash
S=/data/just-dna-repro/s290/rm815/scripts
nice -n 18 uv run --no-sync python $S/sets.py "$PWD"   # the two sets and every listing -> out/sets.json
nice -n 18 uv run --no-sync python $S/measure.py       # set 2 -> out/set2.jsonl; resumes where it stopped
nice -n 18 uv run --no-sync python $S/set1.py          # the six quotes, both ways -> out/set1.json
nice -n 18 uv run --no-sync python $S/census.py        # section 5
python3 -I $S/tables.py                                # the totals and the table
nice -n 18 uv run --no-sync python $S/measure.py --again PMC6281024 PMC6134339   # the repeats
```

Files already under `bytes/` are replayed from disk, so their download times are not comparable. Move `bytes/` and
`out/set2.jsonl` aside to time the downloads again. The searches are live, so the article lists can change. This run's are in
`out/sets.json`.
