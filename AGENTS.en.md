# Profile maintenance rules

[Русский](AGENTS.md) · **English**

## Scope

These rules apply only to the `TalonSQU/TalonSQU` repository. This is a public developer profile, not the source code of the featured projects. Do not change other repositories when working on the profile. Prefer working directly on GitHub; use a local copy only when justified.

## Documentation

- Russian is the primary and canonical language. English is a complete synchronized translation, preserving facts, limitations, and links.
- The main profile file is [README.md](README.md); the English version is [README.en.md](README.en.md). For new human-readable documents, use paired `NAME.md` and `NAME.en.md` files in the same directory. Put reciprocal language links at the beginning of each version.
- The compact overview highlights three flagship projects in this order: TESSERA, 21%, YAPLIX; detailed evidence, competency map, Mermaid and refreshed statistics live in [PORTFOLIO.md](PORTFOLIO.md) and [PORTFOLIO.en.md](PORTFOLIO.en.md). Do not duplicate long-form material on the landing page; validator budget: up to 450 words and at most four graphic blocks.
- This applies to descriptions, instructions, architecture documents, roadmaps, changelogs, and reports if they are added to the repository. Do not duplicate machine-readable data, code, technical identifiers, or raw logs.
- Update both language versions in the same change. In case of discrepancies, consult the Russian original and correct the translation. `AGENTS.md` is the canonical instruction file; `AGENTS.en.md` is a reference translation.

## Content and verification

- Publish only verified public information about projects, contributions, technologies, and checks. Compare claims against current primary sources; do not present documentation as a test you performed yourself.
- Preserve verification boundaries, attribution, and links; do not disclose secrets, personal data, or private materials.
- Before publishing, verify that all language pairs exist, reciprocal links work, sections are structurally and semantically equivalent, facts and terminology agree, and external links are valid. Formal checks do not replace semantic translation review.

## Releases

- `VERSION` records the version; the [changelog](CHANGELOG.en.md) and Russian version remain synchronized. Each independent meaningful change increments PATCH by one alongside the bilingual changelog. Ordinary microversions do not create a tag or Release; publication requires a separate owner decision. After exact source acceptance by CI, owner verification of immutable releases and creation of an annotated tag, run the separate Prepare attested website release workflow from main with the successful Profile checks run ID. It verifies source and tag, reruns tests, independently rebuilds the ZIP, compares SHA-256 and creates a GitHub attestation. Publish only verified archive and checksum through a draft; never move an existing tag. Use existing GitHub CLI authentication, without new PATs. Do not commit generated ZIPs.

## Git and acceptance

- Before writing, check the current branch, HEAD, permissions, and repository rules. Preserve existing changes and do not rewrite history.
- Keep commit messages short, natural, and in Russian, reflecting the actual change. Review the message before and after writing it.
- Save both versions in one consistent change. After publishing, reread the files at the exact published commit and check the language links. Do not claim unverified results as confirmed.

## Automated checks

- `python3 -B scripts/check_profile.py` checks language pairs, structure, file links, Mermaid topology, and static SVGs. `python3 -B -m unittest discover -s scripts -p 'test_*.py' -v` runs validator tests.
- GitHub Actions runs checks on push, PR and manually; external HTTP links are checked on main, manually and daily. Allowed public URLs are HTTPS on github.com and docs.github.com without query/fragment; exceptions are the exactly listed commit-pinned YAPLIX PNGs, the public 21% landing page in SHOWCASE, the own website, and the owner-confirmed exact HTTPS VK community address in README, PORTFOLIO and CASES (RU/EN). Checks verify exact Git blob SHA, size, and PNG header; exceptions do not allow redirects. New formats require explicit validator and test updates. A network failure means unverified availability, not proof of a broken link. Predeployment VK availability is observed separately (non-gating) so an external service cannot prevent publication; messaging is not verified by HTTP. Full `--external` remains strict for all URLs. VK is never a resource or API; automated redirects are disallowed.
- Navigation in the compact and detailed portfolio pages uses native GitHub Markdown heading fragments, without hidden HTML anchors. The validator checks five numbered sections, link order, and return to the portfolio heading in each language. In CASES the validator also checks the five existing case headings, direct link order and return to the top with matching identities across languages. External URL fragments and fragments in other files are not supported.
- For commit-pinned bilingual external documents, include both language links in the same order in both versions. Strict external URL parity remains in force; tests cover real documents and negative scenarios.
- Snapshot refresh starts from the exact validated SHA, not the moving main branch. If main changes, the stale run stops; force push is prohibited. After snapshot changes, the final SHA reruns tests and local browser checks before deployment. Source freshness is checked just before deployment; this is a point-in-time check, not a lock against external writes.
- Automated checks do not replace semantic review, fact-checking, or visual acceptance.

Before deployment, the website's own URL is checked structurally; the verify-website job checks published bytes after deployment to avoid blocking website recovery. The full `--external` command still checks every URL.

## Public statistics

- `data/public-projects.json` is the metadata snapshot of the four featured public projects; `scripts/public_stats.py` checks both generated full portfolio blocks. Local `--refresh` retrieves public metadata anonymously. In CI, `scripts/refresh_public.py --collect` uses the short-lived built-in GitHub Actions token with `contents: read` only in the read-only job; fixed HTTPS GETs without redirects, checking public visibility of all four projects first. Only bounded JSON, not the token, passes to the write job; `--apply` validates all three snapshots before writing. No PAT or new secrets are required. Do not edit generated blocks manually.
- Refresh on main pushes, manual runs and the daily schedule; only trusted main after successful checks may publish changed data as `github-actions[bot]`. Writes are limited to the bilingual portfolio, activity and project-status pages and their three JSON snapshots, with no force push. Do not publish a new snapshot on API failure or create a commit when unchanged. Do not expose private repositories or interpret push dates or primary languages as personal contribution ratings.

- [PROJECT-STATUS.md](PROJECT-STATUS.md) and [PROJECT-STATUS.en.md](PROJECT-STATUS.en.md) are generated from public repository metadata, pinned source versions and stable releases. Discovery excludes private repositories, forks and this profile. Historical evidence remains scoped to its cited revision.

## Engineering activity and cases

- [ACTIVITY.md](ACTIVITY.md) and [ACTIVITY.en.md](ACTIVITY.en.md) contain an automatically refreshed sample of published GitHub Releases from four public projects; `scripts/release_activity.py` bounds the sample and checks metadata, URLs, release type, and bilingual blocks. Do not add standalone tags, drafts, or unverified achievements.
- [CASES.md](CASES.md) and [CASES.en.md](CASES.en.md) are engineering case studies with exact public sources, attribution, and evidence boundaries. Update manually only with verified data; do not infer new outcomes from push dates or releases.

- [ECOSYSTEM.md](ECOSYSTEM.md) and [ECOSYSTEM.en.md](ECOSYSTEM.en.md) map the thematic directions of the four public projects. Arrows mean grouping only; do not add unverified dependencies. When the showcase changes, update the map, text links, and regression checks together.

- [SHOWCASE.md](SHOWCASE.md) and [SHOWCASE.en.md](SHOWCASE.en.md) contain demonstrations from primary public sources. Do not copy binary screenshots or fabricate interfaces; record source version, viewport type, and limitations. Replacing screenshots requires inspection of the originals and coordinated updates to exact URLs, blob SHAs, dimensions, and tests.

## Public project identity

- [IDENTITY.md](IDENTITY.md) and [IDENTITY.en.md](IDENTITY.en.md) define the recommended presentation standard, README template, and checklist. Reviews of other repositories are read-only; adoption and license selection require separate approval. Do not add a standard link to the compact README; it is reachable from the full portfolio.

## Engineering research

- [RESEARCH.md](RESEARCH.md) and [RESEARCH.en.md](RESEARCH.en.md) record documented experiments, methods, negative results and limitations. Distinguish measurements, calculations and hypotheses; do not present a report summary as a new run. Pin immutable documents to commit SHAs and mutable records to issue numbers with explicit versions. Link only from the full portfolio; do not add unverified results or private reports.

## Developer website

- [WEBSITE.md](WEBSITE.md) and [WEBSITE.en.md](WEBSITE.en.md) describe the static showcase. Reuse validated public snapshots and assets; do not commit generated output. Deploy only the exact main source after checks and snapshot refresh, with GitHub Actions source enabled. The verified public website link is allowed only in the compact READMEs and WEBSITE documents; do not broaden the allowlist to arbitrary Pages URLs.
