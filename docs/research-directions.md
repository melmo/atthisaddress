# Research Directions

This project now has two connected research modes:

- interactive map/generation experiments in the app
- offline exploratory analysis of the Sands & McDougall directory records

The offline scripts are not production ML or finished historical claims. They are a way to turn the dataset into inspectable prompts, leads, and hypotheses.

## Current Research Tools

UMAP workflow:

- Entry point: `npm run umap:sands`
- Docs: [umap-sands.md](umap-sands.md)
- Purpose: compare text, trade, address, year, and geographic structure in Sands records.

Question reports:

- Entry point: `npm run sands:question`
- Docs: [sands-question-reports.md](sands-question-reports.md)
- Purpose: test concrete historical questions with direct filters, timelines, examples, and exportable records.

Generated outputs are intentionally ignored by git. Re-run the scripts locally when outputs are needed.

## Useful Lenses So Far

### Street Ecologies

The CBD street-hierarchy report suggests different street types carry different commercial roles:

- Major streets: professional, medical, legal, institutional, prestige retail, and corporate visibility.
- Little streets: rag trade, importers, manufacturers' agents, restaurants, smaller workshops, and Chinatown visibility.
- Lanes/places/courts: smaller makers, service uses, repair, and more ambiguous back-of-house activity.
- CBD fringe and other CBD streets: heavier trades, carriers, depots, and industrial remnants.

This is a useful frame for thinking about Melbourne as a city with a built-in service/backstage layer rather than only frontage streets.

### Suburban Strips

Street-only summaries can be misleading because names repeat across suburbs. Use `adopted_street_locality_label` for suburbanisation questions.

Examples:

- `High Street, Northcote` is different from `High Street, St Kilda`, `High Street, Kew`, and `High Street, Armadale`.
- Chinese laundry, women-proprietor, and rag-trade patterns should be read as distributed retail-strip geographies unless explicit corridor grouping is added.

### Naming Signals

Women and Chinese proprietor reports are text-signal reports, not demographic counts.

- Women reports use explicit titles and, optionally, SSA-backed given-name inference.
- Chinese reports use explicit `Chinese` text plus Cantonese surname candidates.
- Both require manual verification before publication-level interpretation.

### Industry And Noxious Trades

CBD noxious/heavy/livestock reports distinguish likely physical sites from office/broker/merchant listings. Late CBD records often show the business presence of dirty or bulky trades, not necessarily the dirty work itself.

## Generative City Direction

The reports can become a rulebook for a generative historical city tool.

Instead of generating a generic old street, the system could sample historically grounded street ecologies:

- a 1935 Little street behind a prestige CBD frontage
- a 1925 suburban retail strip with women proprietors and Chinese laundries
- a 1945 Flinders Lane rag-trade block
- a 1974 CBD remnant-industrial block with offices, carriers, butchers, and workshops
- a Collins Street medical/professional frontage

Possible outputs:

- fictional but data-grounded street directories
- block dossiers for historical fiction
- game-map seeds
- street-scene prompts
- "walk down the street" narrative sketches

The important constraint is that generation should preserve uncertainty. The tool should say when it is sampling from patterns, when a record is directly observed, and when an interpretation is speculative.

## Next Good Experiments

- Add explicit corridor grouping for repeated street names: `High Street Northcote-Thornbury-Preston`, `High Street Prahran/Armadale/St Kilda`, `Sydney Road Brunswick-Coburg`, etc.
- Create a small "block generator" that samples records by year, street hierarchy, and trade ecology.
- Add report-level curated examples with SLV links for the strongest historical leads.
- Compare street hierarchy against building/storey assumptions only if a reliable source can be added.
- Decide which reports deserve frontend views and which should remain offline analysis.
