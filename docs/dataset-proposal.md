# Proposed public dataset (not approved, not downloaded)

Status: proposal for the owner. Nothing has been downloaded. The figures below come from the dataset's public description and have not been checked against a download. Verify them before approving.

| Item | Proposal |
|---|---|
| Name | SQuAD 2.0, development split (`dev-v2.0.json`) |
| Source | https://rajpurkar.github.io/SQuAD-explorer/ |
| Licence | CC BY-SA 4.0 (share-alike: derived files need attribution and the same licence) |
| Size | About 4 MB; about 12,000 questions over about 35 articles, roughly a third unanswerable |
| Why | Public Wikipedia passages with answer spans test citation validity, and unanswerable questions test required refusals |
| Gap | It has no tool or approval cases. The five workflow cases stay synthetic. |

Share-alike implication: a converted sample committed to this public repository must carry CC BY-SA 4.0 attribution and its own licence file, in a separate directory from the repository's own files. The repository itself is MIT, which doesn't cover a CC BY-SA sample, so adding one needs an owner licence decision first. The size, question count and article count above are unverified.

Pinning plan once approved: download one tagged file, record its SHA-256 and version in a `manifest.json` (`origin.kind` = `public`), convert a small fixed sample to cases with a reviewed script, commit only the converted sample if the licence allows, and keep the held-out split frozen before any run. Until then the harness runs only on the synthetic fixture in `datasets/synthetic/`.
