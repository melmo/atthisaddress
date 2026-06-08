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

### Women And Chinese Business Capital

The next broad research question is how small businesses obtained startup capital, especially women-run/women-named businesses and Chinese-owned/Chinese-signalled businesses.

For women, the Sands signal rises into the interwar period and then falls sharply after World War II. The current less-conservative women-name pass suggests approximate visibility of 12.1% in 1896, 14.2% in 1905, 16.8% in 1915, 18.9% in 1925, 15.5% in 1935, 15.6% in 1945, 9.6% in 1955, 6.2% in 1965, and 4.6% in 1974. Treat this as directory visibility, not ownership truth. It likely combines a real decline in visible woman sole proprietors with postwar directory modernisation, professionalisation, and company-style naming.

Women appear especially visible in smaller, skill-based, service, retail, and semi-domestic trades: dressmaking, millinery, lodging and boarding houses, cafes, confectionery, hairdressing/beauty, nursing/maternity, music/teaching, and small retail. This suggests many businesses may have been capitalised through skill, rooms, stock, tenancy, family resources, widowhood/inheritance, supplier credit, informal loans, or goodwill purchase rather than formal bank finance.

For Chinese businesses, the safest base signal remains explicit `Chinese` text in Sands, supplemented only cautiously by Cantonese surname romanisation candidates. Chinese laundries are the dominant visible category, but the directory increasingly anonymises them: 1925 has 95 of 96 Chinese laundry records effectively generic/anonymous, and 1935 has 104 of 105. That is a directory and racial-classification signal as much as a business signal.

Chinese business geography starts from the obvious Little Bourke Street/CBD centre but spreads through suburban strips and regional/goldfields-adjacent communities. Beyond laundries, visible categories include merchants/importers, cabinet and furniture makers, herbalists, grocers, restaurateurs, confectioners, and other small retail/service trades. Likely capital routes to investigate include kinship and district networks, clan/community credit, rotating credit, supplier credit, partnerships, transnational merchant networks, and exclusion from mainstream finance.

Useful external sources for this question include probate and wills, insolvency records, company and business-name registrations, rate books, newspaper advertisements, court records, bank and building-society histories, benevolent/friendly society records, Chinese association records, immigration and naturalisation files, and local histories. Sands can show visible businesses, trades, addresses, continuity, and disappearance; it cannot directly show startup capital.

### Industry And Noxious Trades

CBD noxious/heavy/livestock reports distinguish likely physical sites from office/broker/merchant listings. Late CBD records often show the business presence of dirty or bulky trades, not necessarily the dirty work itself.

## Potential Outputs

The research reports can support several public-facing or writer-facing outputs without requiring the app to run heavy analysis live.

### Historical Fiction Prompt Tool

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

### Generative Poetry

The original generative-poetry direction still fits the project: Sands records can become a poetic source text rather than only a research table.

Full notes: [poetic-directions.md](poetic-directions.md)

Possible forms:

- address poems built from year, street, trade, proprietor name, and locality
- street liturgies that repeat the commercial ecology of a block or strip
- disappearance poems using trades, names, or streets that vanish between directory years
- persona fragments for women proprietors, Chinese laundries, missing-friends agents, carriers, nurses, oyster bars, cordial makers, and other recurring figures
- constraint-based poems where each line must be grounded in a real or sampled Sands record
- contrast poems pairing geographic coordinates with UMAP neighbours: records far apart in the city but close in trade/name space, or close in place but semantically unlike

The poetry layer should keep the archival relation visible. It can transform language, rhythm, and juxtaposition, but should distinguish direct record text from generated connective language.

### Educational Resource

The pre-run reports could become structured teaching material about how cities change:

- guided questions by theme: Chinatown, women proprietors, rag trade, noxious industry, communications, colonial finance, suburbanisation
- year-by-year comparison activities using timelines and example records
- map-based prompts asking students to compare CBD streets, little streets, lanes, and suburban strips
- source-literacy activities that ask what Sands can show, what it hides, and where external evidence is needed
- short "claim, evidence, caveat" cards generated from report summaries

This would keep the interpretive layer explicit: reports are prompts for historical inquiry, not finished answers.

### Local History Research Tool

The reports could also become a lightweight local-history interface for researchers, councils, schools, libraries, and family/local historians.

One practical architecture would be:

- pre-run the expensive reports and UMAP workflows offline
- store compact report summaries, timelines, curated examples, SLV links, and capped record exports
- let users query those prepared outputs by place, year, street, trade, cohort, or theme
- optionally add a lightweight LLM layer that answers against the prepared reports only, with citations back to records and caveats
- make uncertainty visible by separating direct record evidence, keyword classification, name inference, and speculative interpretation

Useful query patterns:

- "What was happening on Little Bourke Street in 1925?"
- "Show women-run or women-named businesses near Northcote in the interwar period."
- "What trades made Flinders Lane distinctive?"
- "Where do Chinese laundries appear outside the CBD?"
- "What dirty or bulky trades survived in central Melbourne after 1945?"
- "Give me story leads from unusual businesses in Richmond around 1935."

## Next Good Experiments

- Add explicit corridor grouping for repeated street names: `High Street Northcote-Thornbury-Preston`, `High Street Prahran/Armadale/St Kilda`, `Sydney Road Brunswick-Coburg`, etc.
- Create a small "block generator" that samples records by year, street hierarchy, and trade ecology.
- Add report-level curated examples with SLV links for the strongest historical leads.
- Compare street hierarchy against building/storey assumptions only if a reliable source can be added.
- Decide which reports deserve frontend views and which should remain offline analysis.
- Prototype a prepared-report query layer before connecting any live LLM. The first version can search and summarize static JSON/Markdown outputs deterministically.

### Statistical Next Steps

These should complement UMAP rather than replace it. UMAP gives visual and poetic proximity; these tools should make suspected patterns easier to test and explain.

- Location quotients: measure what is unusually concentrated in a street, locality, corridor, or decade compared with the whole dataset. Useful for Collins Street doctors, Flinders Lane rag trade, Little Bourke Chinese businesses, women-named suburban strips, and noxious CBD remnants.
- Co-occurrence and street ecology: identify trades and cohorts that tend to appear near each other in the same street, locality, or year. Useful for turning "street ecologies" into reportable patterns.
- Change-over-time summaries: add peak years, before/after shares, slopes, and possible change points for cohorts and trades. Useful for women-name decline, Chinese laundry anonymisation, Flinders Lane peaks, oyster bars, noxious trades, and communications shifts.
- Outlier detection: rank rare or surprising records by trade, trade/place, cohort/trade, year, geography, or UMAP isolation. Useful for historical fiction leads and manual research queues.
- Correspondence analysis: use count tables such as trade by street, trade by locality, or trade by year to produce a more statistically interpretable companion to UMAP for categorical associations.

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
