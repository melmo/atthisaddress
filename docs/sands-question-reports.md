# Sands Question Reports

This workflow generates small question-driven reports from the existing Sands & McDougall CSV.

It is meant to complement the UMAP work. UMAP is useful for noticing possible structure; these reports test specific historical questions with direct filters, timelines, and example records.

## Run

List available reports:

```sh
npm run sands:question -- --list
```

Generate all reports:

```sh
npm run sands:question -- all
```

Generate one report:

```sh
npm run sands:question -- cordial-makers
npm run sands:question -- collins-medical
npm run sands:question -- oyster-bars-bourke
npm run sands:question -- missing-friends
npm run sands:question -- noxious-cbd
npm run sands:question -- rag-trade
npm run sands:question -- cbd-street-hierarchy
npm run sands:question -- colonial-economy
npm run sands:question -- communications
npm run sands:question -- metropolitan-mail
```

## Outputs

Reports are written to `reports/sands/<question>/`:

- `summary.md`: timeline, context share, top trades, top street-localities or streets, top localities, and examples.
- `records.json`: capped export of matching records, with `matched_count` and `exported_count`.
- `timeline.json`: counts by directory year.

Reports export both `adopted_street_label` and `adopted_street_locality_label`. The street label is built from `adopted_street_name` plus `adopted_street_type`, with common suffixes such as `St`, `La`, and `Rd` normalized. Geography/suburbanisation tables use the street-locality label so repeated street names such as High Street, Victoria Street, and Church Street are not silently merged across suburbs.

Generated report folders are ignored by git.

## Current Reports

- `cordial-makers`: cordial, aerated water, and soft-drink keyword records.
- `oyster-bars-bourke`: oyster-related records on Bourke Street numbers up to 350.
- `collins-medical`: health and medical records on adopted Collins Street.
- `inner-north-industry`: approximate inner-north industrial/manufacturing records.
- `women-signals`: records with explicit `Mrs`, `Miss`, `Misses`, `Madame`, or `Mme` in the business name.
- `women-followup`: decomposes women text signals by title marker, trade, within-trade share, and company-style naming.
- `women-ssa-inference`: a less conservative pass combining explicit women title markers with likely given-name gender inferred from the SSA national baby names format.
- `women-geography`: geography of likely women-run or women-named records by broad area, locality, and street over time.
- `chinese-signals`: records that explicitly contain `Chinese` in name, trade, or address.
- `missing-friends`: missing-friends offices, enquiry/inquiry agents, detectives, and tracing/investigation businesses.
- `chinese-surname-candidates`: exploratory expansion using explicit Chinese text plus Cantonese surname romanisation candidates from the common Chinese surnames table.
- `noxious-cbd`: heavy, noxious, fuel, animal-product, livestock/meat, and transport-yard records in the CBD core and near-CBD fringe, with a rough physical-site versus office/broker confidence label.
- `rag-trade`: dressmaking, tailoring, drapery, textile/clothing manufacture, wholesalers/dealers, millinery, footwear, hosiery, fur/leather apparel, knitting/yarn, and raw-textile commerce.
- `cbd-street-hierarchy`: compares major CBD streets, Little streets, lanes/places/courts, and other CBD streets across broad trade/signalling categories.
- `colonial-economy`: wool/pastoral commerce, finance, land speculation, stock/share brokers, gold/mining, shipping/export, and insurance/trust infrastructure.
- `communications`: newspapers, publishing, printing, post/courier, telephone/telegraph, radio/wireless, advertising/signage, stationers/newsagents, and photographic/reproduction trades.
- `metropolitan-mail`: narrower split of the post/courier signal into official post, direct mail, messengers, parcel/cash delivery, carriers/cartage, forwarding agents, newspaper distribution, and telegraph/telephone-adjacent services.
- `weird-trades`: rare, long, or unusually specific trade labels ranked for inspection.

`noxious-cbd` also writes:

- `analysis.json`: timelines, category counts, confidence counts, top trades/streets, late-survivor samples, and capped records.
- `late-survivors.json`: post-1945 CBD-core records selected for manual review.
- `late-survivors.csv`: the same late-survivor review queue in spreadsheet-friendly form.

`rag-trade` also writes:

- `analysis.json`: timelines, category counts, broad geography, top street-localities/localities, Flinders Lane trades, factory/maker trades, and late-suburban rankings.
- `flinders-lane.json`: records detected as Flinders Lane from address text.
- `factories-makers.json`: records whose trade label suggests manufacture, factory, mill, works, or making.
- `late-suburban.json` / `late-suburban.csv`: post-1945 inner/outer suburban rag-trade records for corridor review.

`cbd-street-hierarchy` also writes:

- `analysis.json`: street-hierarchy timelines, signal shares, top trades/streets, and major/little street pair comparisons.
- `records.json`: capped export of CBD records with street hierarchy and signal flags.

`colonial-economy` also writes:

- `analysis.json`: timelines, category profiles, geography, street/locality rankings, and examples.
- `records.json`: capped export of classified records with overlapping colonial-economy categories.

`communications` also writes:

- `analysis.json`: timelines, category profiles, geography, street/locality rankings, and examples.
- `records.json`: capped export of classified communications/media infrastructure records.

`metropolitan-mail` also writes:

- `analysis.json`: timelines, category profiles, geography, street/locality rankings, and examples.
- `records.json`: capped export of classified mail, messenger, carrier, and communication-substitute records.

## Caveats

These are keyword reports, not finished historical claims.

The women and Chinese reports are text-signal reports only. They are not counts of women-run or Chinese-run businesses.

`chinese-surname-candidates` is intentionally broad. Romanised Chinese surnames collide with many non-Chinese names, so the report separates explicit, review-grade, and collision-prone candidates.

`women-ssa-inference` is probabilistic and uses a non-Australian reference source. Treat it as a naming-pattern experiment, not demographic truth. If `data/reference/ssa/names.zip` is unavailable or invalid, the script uses a small built-in historical fallback list and says so in the report.

The inner-north report uses locality keywords, not a polygon.

The noxious CBD report is a keyword classification of trade labels. A central city listing may be a physical shop/workshop/yard, an office, a broker, a depot, or an inherited trade category. The confidence label is only a triage aid.

The rag-trade report is intentionally broad. `raw_textiles` includes wool brokers and wool merchants, which may be pastoral commodity commerce rather than fashion production. Flinders Lane uses the canonical street label plus address-text detection as a fallback.

The CBD street-hierarchy report uses broad text signals from other reports. Top trades are all trades within a hierarchy, not necessarily trades contributing to a specific signal such as rag trade.

The colonial-economy report uses overlapping keyword categories. It is designed to reveal control systems and commercial geography, not to isolate one formal industry class.

The communications report is broad. Printing, advertising, photography, stationery, newsagents, and couriers are adjacent systems rather than one formal communications industry.

The metropolitan-mail report is still a trade-label report, not a Post Office timetable. Sands captures many private carriers/cartage contractors and forwarding agents, but very few explicit official postal-system records.

The weird-trades score is a prompt for inspection, not an objective measure.
