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

## Research Backlog

These are candidate report families and interpretive directions to develop from the Sands records.

### Colonial And Metropolitan Economy

- Export and colonial economy: wool, hides, tallow, produce, pastoral agents, commodity brokers, import/export firms, and the CBD as a control point for rural extraction.
- Finance, land speculation, estate agents, investment companies, stock/share brokers, building societies, mortgage brokers, trustee companies, and real estate consolidation.
- The long recession, stagnation, vacancy/demolition signals, Whelan the Wrecker, and whether directory churn reveals contraction, clearance, or delayed redevelopment.

### Transport And Infrastructure

- Trains and trams: railway contractors, tramway offices, rolling stock, signalling, stations, depots, and businesses clustering around transport corridors.
- Shipping: shipping companies, agents, chandlers, dock/wharf-adjacent trades, freight forwarders, customs agents, exporters, and port geography.
- Communications infrastructure: newspapers, printers, publishers, telegraph/telephone/radio businesses, advertising agencies, stationers, newsagents, and distribution networks.
- Rise of the auto industry: motor engineers, garages, service stations, spare parts, coachbuilders, tyre firms, car dealers, trucking, and the displacement of horse/carrier trades.

### Labour, Administration, And The Office City

- Bureaucracy and clerical work: clerks, bookkeepers, typists, stenographers, accountants, auditors, secretarial services, registries, government offices, and professional office support.
- Who financed women businesses in the 1920s: women proprietors near banks, building societies, estate agents, business colleges, family-name networks, and possible links between women-run trades and credit/land institutions.
- Names as evidence: what can and cannot be inferred from proprietor names, including postwar migration, Irish names, religious/ethnic clusters, initials, company naming, and changing directory style.

### Manufacturing And Repair Systems

- Machines for machines: specialised parts manufacturers, machine tools, engineers, pattern makers, foundries, boiler makers, electroplaters, instrument makers, and repair ecosystems.
- What electroplating was doing in the city: jewellery, machinery, automotive, printing, domestic goods, and whether electroplaters sit near manufacturing lanes or retail jewellers.
- Heavy manufacturing in western Melbourne: Footscray, Kensington, North Melbourne, West Melbourne, Newport, Spotswood, Yarraville, Williamstown, and port/rail/river relationships.
- Builders and construction trades: builders, contractors, architects, plumbers, glaziers, plasterers, brick makers, joiners, timber yards, hardware, and the geography of development cycles.

### Culture, Leisure, And Public Life

- Arts-adjacent trades: lithography, pottery, engraving, signwriting, photography, theatre supplies, music teachers, instrument makers, printers, galleries, framers, and decorative manufacturers.
- Circulating libraries and reading culture: circulating libraries, booksellers, stationers, newsagents, lending libraries, subscription libraries, and their relationship to suburban retail strips.
- Cafes and restaurants: food cultures, Chinese restaurants, oyster bars, temperance/coffee palaces, the six o'clock swill, hotels, wine saloons, milk bars, and postwar dining shifts.

### Suburbanisation And Built Form

- Suburbanisation and modernist/commercial architecture: curtain-wall office geography, suburban showrooms, department stores, service stations, shopping strips, and where 1955-1974 directory patterns imply new built forms.
- Boring majority: greengrocers, hairdressers, estate agents, milk bars, boot repairers, drapers, grocers, butchers, and how ordinary commerce changes through consolidation, chains, and suburban spread.
- Housing for the poor and institutional accommodation: lodging houses, boarding houses, cheap hotels, workhouses, orphanages, missions, refuges, hostels, charitable homes, and the geography of precarious residence.

## Possibly Overlooked Lenses

- Health beyond Collins Street: chemists, dentists, opticians, nurses, private hospitals, x-ray, mental health, maternity homes, and suburban health services.
- Education and training: business colleges, typing schools, trade schools, music/dance/swimming/fencing teachers, tutoring, and vocational shifts.
- Religion, missions, and mutual aid: churches, missions, temperance groups, friendly societies, ethnic associations, and welfare institutions.
- Poverty and welfare institutions: orphanages, refuges, benevolent homes, hostels, workhouses, labour homes, and the overlap between charity, discipline, gender, age, and housing.
- Waste, sanitation, and urban maintenance: nightsoil, sanitary contractors, bottle merchants, rag dealers, scrap metal, dust/destructor services, cleaners, and municipal servicing.
- Food systems beyond cafes: dairies, milk bars, cordial makers, bakers, fishmongers, fruiterers, markets, cold storage, wholesalers, and supply chains into suburbs.
- Domestic service and home technologies: laundries, cleaners, sewing machines, vacuum/electrical appliance dealers, furniture, upholsterers, and repair trades.
- Legal conflict and policing-adjacent trades: bailiffs, inquiry agents, missing-friends offices, pawnbrokers, locksmiths, private detectives, and debt collection.
- Absence and disappearance: trades that vanish, trade labels that get renamed, and streets/localities whose commercial diversity collapses.
