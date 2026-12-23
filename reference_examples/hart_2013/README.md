# Hart 2013 pigmentation rules

Hart KL et al., *Improved eye- and skin-color prediction based on 8 SNPs*,
Croat Med J 54 (2013), 248–256, PMID 23771755, doi:10.3325/cmj.2013.54.248.
This example restates the conditions in the repository's Hart trial. The article links
to CC BY 2.5 and says the licence “permits unrestricted non-commercial use, distribution,
and reproduction”. Commercial use stays unknown.
GRCh38 coordinates and alleles come from the local Ensembl variation snapshot. Array calls
at rs16891982, rs6119471 and rs1545397 need a known strand.

## What broke

Independent combinations reported later eye colours even when an earlier step had answered.
Here the first two ranks name colours, and rank 3 retains the root exclusion.
For green we follow Figure 2, which includes A/A as well as A/G at rs12913832 with T/T
at rs12203592. The text names only A/G. A tied rank can give two colours. Keep both.

A single rank order also hid a skin answer. The light rule outranks the two-of-five
rule, but neither outranks the separate not-light rule. Read both sets. Only when
both are settled and neither supplies a skin classification is the result inconclusive.
An uncalled site can require withholding instead. Single-marker rows supply inputs only.
The genotype coverage warning is intentional. Hart tests homozygotes at rs16891982
and rs12896399. A called C/G at the former or G/T at the latter fails those tests
and falls through. Neither has its own rule or input row. A no-call remains unknown.

The article gives step-level errors, which do not establish accuracy for a particular
leaf. The local trial records no numerical error rate for eye step 1 (root and
refinements), none for eye step 2 (remaining colour calls), and none for the skin
decision (light, not dark and the independent not-light test).

From the repository root, run
`uv run just-dna-compiler compile reference_examples/hart_2013 /tmp/hart-2013 --strict`.
The rules are in `meta_rules.parquet`. The two ordinary meta files are empty.
The exhaustive test uses the paper's biallelic contrasts. The snapshot also contains
other alleles, so the module never infers a listed genotype by eliminating alternatives.
