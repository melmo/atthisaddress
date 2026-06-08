# Poetic Directions

The Sands & McDougall records can be used as poetic source text as well as research evidence. The dataset already has a compressed literary texture: names, addresses, trades, years, abbreviations, repetitions, disappearances, and awkward classifications.

The poetry layer should keep its archival relation visible. It can transform language, rhythm, and juxtaposition, but should distinguish direct record text from generated connective language.

## Core Principle

Poems should be grounded in visible records, report outputs, or explicitly marked sampled patterns.

Each generated poem should ideally carry a small evidence panel:

- seed records used
- year, street, trade, proprietor/business name, and locality
- whether each element is directly observed, sampled from a report pattern, inferred, or generated
- caveats for women-name, Chinese-name, UMAP, and keyword classifications
- SLV links where available

Two useful modes:

- Archival mode: constrained, transparent, close to the records.
- Lyric mode: more generative, but still shows seed records and marks invention clearly.

## Address Poems

Start from one listing or one address, preserving the directory skeleton:

```text
1925
391 Little Bourke Street
District Messengers Pty Ltd
Messengers
```

Then let generated lines orbit that record:

```text
391 Little Bourke Street, 1925

District Messengers wait
between two errands,
between two doors,
between the city knowing
and the city being told.
```

This form is suited to short, intimate pieces. A user could enter a street, year, trade, person, or theme, and the system could select one or several real listings as seeds.

## Street Liturgies

Use repetition and accumulation from a street, block, or corridor. The form should make the commercial ecology of a place felt.

Examples:

- Flinders Lane in 1945: cutters, wholesalers, dressmakers, woollen merchants, manufacturers' agents.
- Little Bourke Street in 1925: restaurants, cabinet makers, herbalists, importers, Chinese visibility, messengers.
- A suburban retail strip in 1935: laundries, grocers, hairdressers, dressmakers, estate agents.

Possible form:

```text
In Flinders Lane there is a maker.
In Flinders Lane there is a cutter.
In Flinders Lane there is a woman with pins in her mouth.
In Flinders Lane there is wool waiting to become account books.
```

Street liturgies connect directly to the street-hierarchy and suburban-strip findings: major streets, little streets, lanes, CBD fringe streets, and repeated suburban street names.

## Disappearance Poems

Compare years and write from what vanishes, changes label, or loses individual names.

Useful inputs:

- trades present in 1896 but rare by 1974
- named women proprietors visible in 1925 but much less visible after 1955
- oyster bars near the top end of Bourke Street
- noxious and livestock trades fading from the CBD core
- Chinese laundry records becoming generic and anonymous in 1925 and 1935
- trade labels replaced by modern service categories

Possible form:

```text
In 1925 she is Mrs.
In 1935 she is still Mrs.
In 1945 the name holds.

By 1955 the street remembers
only companies,
plate glass,
initials,
and the clean typography of disappearance.
```

This form is especially strong for women-proprietor visibility, Chinese anonymisation, obsolete trades, and postwar directory modernisation.

## Persona Fragments

Write short fragments inspired by listing types rather than pretending to recover a real interior life.

Good seeds:

- a Chinese laundry proprietor anonymised by Sands
- a woman lodging-house keeper
- a missing-friends or inquiry agent
- a nurse with a professional address
- a carrier at the Yarra bank
- a cordial maker
- a fencing teacher
- an oyster bar proprietor

The poem should say, in effect, "generated from a listing pattern", not "this person thought these things."

Possible form:

```text
I am written as Chinese,
which is not my name.

The collars arrive with other men's names,
ink at the cuff,
soap in the seams,
the city folded damp into my hands.
```

This is a way to surface archival erasure without pretending the dataset can recover what it does not contain.

## Constraint-Based Directory Poems

Impose rules so the poem remains close to the archive.

Possible constraints:

- every line must include a real trade label
- every stanza must use one real street
- every poem must include year, address, name, and trade
- no invented proper nouns
- only words from Sands records plus a small connective vocabulary
- one stanza per directory year
- one line per nearest UMAP neighbour

Possible form:

```text
Dressmakers, 1925.
Milliners, 1925.
Boarding houses, 1925.
Cafes, 1925.
Nurses, 1925.

The city lists them
until it learns
another kind of silence.
```

This is the most computational-poetry version and should be relatively easy to prototype from pre-run report outputs.

## UMAP And Geography Contrast Poems

Use the tension between two kinds of nearness:

- geographic nearness from latitude/longitude
- semantic nearness from UMAP embeddings

Possible pairings:

- far apart geographically but close semantically: dressmakers in Northcote and Prahran, Chinese laundries across suburban strips, carriers in Melbourne and Ballarat
- close geographically but semantically different: Collins Street doctors near finance/legal offices, Little Bourke restaurants near cabinet makers and herbalists, Flinders Lane rag trade near carriers/importers

Possible form:

```text
Near in the map:
doctor, broker, insurer.

Near in the machine:
doctor, dentist, nurse.

The street knows rent.
The model knows resemblance.
Neither knows the whole city.
```

This gives the UMAP work an aesthetic role as well as an analytical one.

## Directory As Oracle

Let a user ask a question and respond with a poem assembled from prepared report outputs.

Example prompt:

```text
What does 1935 Richmond remember?
```

Possible sources:

- Richmond records from the chosen year
- top local trades
- women-name, Chinese-signal, noxious, rag-trade, and communications report signals
- nearest UMAP neighbours if available

The response should include a poem plus evidence:

- seed records
- report summaries used
- citations and SLV links where available
- uncertainty labels

This can be playful, but it should stay research-grounded.

## Elegies For Trade Labels

Some trade labels are evocative by themselves:

- Missing Friends
- Cordial Makers
- Oyster Saloons
- Cash Carriers
- Electroplaters
- Mantle Makers
- Bottle Merchants
- Inquiry Agents
- Circulating Libraries

A poem can start from one trade label and follow its timeline, geography, and disappearance.

Possible form:

```text
Missing Friends

First an office,
then an inquiry,
then an agent,
then only the modern word
for looking:
service.
```

## Women's Business Cycle Poems

Use the apparent rise and postwar collapse of women-run or women-named business visibility as a poetic cycle.

Possible structure:

- 1896: first visibility
- 1915: wartime presence
- 1925: interwar peak
- 1945: persistence
- 1955: postwar collapse
- 1974: company names, initials, and erased proprietors

The poem should keep the caveat visible: this is directory visibility, not direct ownership truth.

## Chinatown And Anonymisation Poems

The movement from named Chinese proprietors to generic `Chinese` laundry labels is one of the strongest poetic and historical problems in the dataset.

Possible form:

```text
The directory has a word
where a name should be.

Chinese.
Chinese.
Chinese.

A hundred laundries
and almost no one
allowed the dignity
of being misremembered individually.
```

This should be handled carefully. The aim is not to aestheticise erasure for its own sake, but to make the archival violence visible.

## Prototype Ideas

Good first prototypes:

- generate one address poem from one selected record
- generate a street liturgy from `reports/sands/<question>/records.json`
- generate a disappearance poem by comparing two years for one trade or cohort
- generate a UMAP contrast poem from nearest semantic neighbours plus geographic distance
- generate a poem plus evidence panel from a prepared report summary

Implementation should start from deterministic templates and sampled records before using any live LLM. A lightweight LLM layer can be added later, constrained to prepared report outputs and required to show evidence.
