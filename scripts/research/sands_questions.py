#!/usr/bin/env python3
"""Generate small question-driven reports from the Sands & McDougall CSV."""

from __future__ import annotations

import argparse
import collections
import csv
import json
import math
import re
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple


DEFAULT_INPUT = Path("data/raw/sands-mcdougall/sands_mcdougall_public.csv")
DEFAULT_OUTPUT = Path("reports/sands")
DEFAULT_SSA_NAMES_ZIP = Path("data/reference/ssa/names.zip")
PRACTICAL_LOCATION_TYPES = {"Street Address Match", "Street Address Interpolated"}
POINT_RE = re.compile(r"^POINT \((-?\d+(?:\.\d+)?) (-?\d+(?:\.\d+)?)\)$")
STREET_SUFFIXES = {
    "st": "Street",
    "street": "Street",
    "la": "Lane",
    "lane": "Lane",
    "ln": "Lane",
    "rd": "Road",
    "road": "Road",
    "ave": "Avenue",
    "av": "Avenue",
    "avenue": "Avenue",
    "pl": "Place",
    "place": "Place",
    "ct": "Court",
    "court": "Court",
    "sq": "Square",
    "square": "Square",
}

MEDICAL_TERMS = [
    "medical",
    "physician",
    "surgeon",
    "dentist",
    "dental",
    "aurist",
    "oculist",
    "optician",
    "optometrist",
    "chiropodist",
    "nurse",
    "nursing",
    "hospital",
    "x-ray",
    "x ray",
]

INDUSTRIAL_TERMS = [
    "manufacturer",
    "manufacturers",
    "manufacturing",
    "factory",
    "factories",
    "works",
    "foundry",
    "founders",
    "engineers",
    "engineering",
    "machinists",
    "metal",
    "iron",
    "steel",
    "timber",
    "mills",
    "millers",
    "printers",
    "lithographers",
    "boot",
    "shoe",
    "clothing",
    "textile",
    "wool",
    "tanners",
    "curriers",
    "joinery",
    "cabinet",
    "rope",
    "twine",
]

INNER_NORTH_LOCALITIES = [
    "abbotsford",
    "brunswick",
    "brunswick east",
    "brunswick west",
    "carlton",
    "clifton hill",
    "coburg",
    "collingwood",
    "fitzroy",
    "fitzroy north",
    "north carlton",
    "north fitzroy",
    "north melbourne",
    "northcote",
    "princes hill",
    "thornbury",
]

CBD_LOCALITY_TERMS = [
    "melbourne",
    "east melbourne",
    "west melbourne",
    "south melbourne",
    "north melbourne",
]

INNER_SUBURB_TERMS = [
    "abbotsford",
    "albert park",
    "armadale",
    "ascot vale",
    "balaclava",
    "brunswick",
    "brunswick east",
    "brunswick west",
    "burnley",
    "carlton",
    "carlton north",
    "clifton hill",
    "collingwood",
    "cremorne",
    "fitzroy",
    "fitzroy north",
    "flemington",
    "hawthorn",
    "kensington",
    "northcote",
    "parkville",
    "port melbourne",
    "prahran",
    "richmond",
    "south yarra",
    "st kilda",
    "windsor",
]

CBD_CORE_LOCALITIES = {"melbourne"}
CBD_FRINGE_LOCALITIES = {
    "carlton",
    "east melbourne",
    "north melbourne",
    "south melbourne",
    "west melbourne",
}
MAJOR_CBD_STREETS = {
    "bourke street",
    "collins street",
    "elizabeth street",
    "exhibition street",
    "flinders street",
    "king street",
    "latrobe street",
    "lonsdale street",
    "queen street",
    "russell street",
    "spencer street",
    "spring street",
    "swanston street",
    "william street",
}
LITTLE_CBD_STREETS = {
    "little bourke street",
    "little collins street",
    "little lonsdale street",
    "little latrobe street",
    "flinders lane",
}

NOXIOUS_CATEGORY_TERMS = {
    "meat_livestock": [
        "abattoir",
        "abattoirs",
        "butcher",
        "butchers",
        "cattle",
        "fellmonger",
        "fellmongers",
        "hide",
        "hides",
        "meat",
        "pig",
        "pigs",
        "sheep",
        "live stock",
        "skins",
        "slaughter",
        "slaughtermen",
        "tallow",
        "wool",
    ],
    "animal_products": [
        "fellmonger",
        "fellmongers",
        "hide",
        "hides",
        "skins",
        "tallow",
        "wool",
    ],
    "noxious_processing": [
        "acid",
        "acids",
        "candle",
        "candles",
        "chemical",
        "chemicals",
        "currier",
        "curriers",
        "fertiliser",
        "fertilizer",
        "glue",
        "manure",
        "oil",
        "rendering",
        "soap",
        "tanner",
        "tanners",
        "tannery",
        "tallow",
    ],
    "heavy_workshop": [
        "boiler",
        "brass",
        "electroplater",
        "electroplaters",
        "engineer",
        "engineers",
        "founder",
        "founders",
        "foundry",
        "iron",
        "machinist",
        "machinists",
        "metal",
        "plumber",
        "plumbers",
        "sheet metal",
        "steel",
    ],
    "fuel_yards": [
        "bitumen",
        "coal",
        "coke",
        "fuel",
        "wood",
    ],
    "transport_yards": [
        "carrier",
        "carriers",
        "cartage",
        "coach",
        "horse",
        "livery",
        "stable",
        "stables",
        "transport",
    ],
}

LIKELY_OFFICE_TERMS = [
    "agent",
    "agents",
    "broker",
    "brokers",
    "commission",
    "consulting",
    "exporter",
    "exporters",
    "head office",
    "importer",
    "importers",
    "merchant",
    "merchants",
    "representative",
    "representatives",
    "secretaries",
]

LIKELY_PHYSICAL_TERMS = [
    "abattoir",
    "boiler maker",
    "boiler makers",
    "brass finisher",
    "brass finishers",
    "brass founder",
    "brass founders",
    "butcher",
    "butchers",
    "candle manufacturer",
    "carrier",
    "carriers",
    "cartage",
    "coal and wood",
    "coal yard",
    "currier",
    "curriers",
    "electroplater",
    "electroplaters",
    "fellmonger",
    "fellmongers",
    "founder",
    "founders",
    "foundry",
    "gasfitter",
    "gasfitters",
    "livery",
    "plumber",
    "plumbers",
    "soap manufacturer",
    "stable",
    "stables",
    "tanner",
    "tanners",
    "tannery",
]

RAG_TRADE_CATEGORY_PATTERNS = {
    "dressmaking_tailoring": [
        r"\bdress\s*makers?\b",
        r"\bdressmakers?\b",
        r"\bdresses\b",
        r"\bfrock\b",
        r"\bfrocks\b",
        r"\bgown\b",
        r"\bgowns\b",
        r"\btailor\b",
        r"\btailors\b",
        r"\bcostumier",
        r"\bcostumiers\b",
        r"\btheatrical supplies\b",
    ],
    "millinery": [
        r"\bmilliner",
        r"\bmilliners\b",
        r"\bhats?\b",
        r"\bhatters?\b",
        r"\bbonnet",
    ],
    "drapery_soft_goods": [
        r"\bdraper",
        r"\bdrapers\b",
        r"\bsoft goods\b",
        r"\bmercers?\b",
        r"\bmanchester\b",
        r"\bhaberdasher",
        r"\bhaberdashery\b",
        r"\blinen\b",
        r"\blace\b",
        r"\bribbon",
        r"\bbuttons?\b",
    ],
    "clothing_textile_manufacturing": [
        r"\bclothing manufacturers?\b",
        r"\bclothing factories\b",
        r"\bgarment manufacturers?\b",
        r"\btextile manufacturers?\b",
        r"\btextile mills?\b",
        r"\bknitwear manufacturers?\b",
        r"\bshirt manufacturers?\b",
        r"\bcollar manufacturers?\b",
        r"\bunderclothing manufacturers?\b",
        r"\bunderwear manufacturers?\b",
        r"\bcorset manufacturers?\b",
        r"\bbrassiere manufacturers?\b",
        r"\btie manufacturers?\b",
        r"\bnecktie manufacturers?\b",
        r"\bwear manufacturers?\b",
        r"\bapparel manufacturers?\b",
        r"\bsewing contractors?\b",
    ],
    "wholesale_dealers_importers": [
        r"\bclothing wholesalers?\b",
        r"\bclothing merchants?\b",
        r"\bclothing importers?\b",
        r"\bdrapery wholesalers?\b",
        r"\bdrapery merchants?\b",
        r"\btextile merchants?\b",
        r"\btextile wholesalers?\b",
        r"\btextile importers?\b",
        r"\bwarehousemen\b",
        r"\bwarehouse\s*men\b",
        r"\bcloth merchants?\b",
        r"\bcloth importers?\b",
    ],
    "retail_clothing": [
        r"\bclothing\b",
        r"\bclothiers?\b",
        r"\boutfitters?\b",
        r"\bladies'? wear\b",
        r"\bmen'?s wear\b",
        r"\bchildren'?s wear\b",
        r"\bbaby wear\b",
        r"\bblouses?\b",
        r"\bcoats?\b",
        r"\bsuits?\b",
        r"\bslacks?\b",
        r"\bjeans?\b",
        r"\bfashion\b",
        r"\bfashions\b",
        r"\bboutiques?\b",
    ],
    "hosiery_underwear": [
        r"\bhosiery\b",
        r"\bunderclothing\b",
        r"\bunderwear\b",
        r"\blingerie\b",
        r"\bcorsets?\b",
        r"\bbrassieres?\b",
        r"\bbras\b",
        r"\bsocks?\b",
        r"\bstockings?\b",
    ],
    "footwear": [
        r"\bboot makers?\b",
        r"\bboot manufacturers?\b",
        r"\bboot repairers?\b",
        r"\bboot retailers?\b",
        r"\bboots? and shoes?\b",
        r"\bshoe makers?\b",
        r"\bshoe manufacturers?\b",
        r"\bshoe repairers?\b",
        r"\bshoe retailers?\b",
        r"\bfootwear\b",
    ],
    "fur_leather_apparel": [
        r"\bfurriers?\b",
        r"\bfurs\b",
        r"\bfurskin\b",
        r"\bfur skin\b",
        r"\bleather clothing\b",
        r"\bleather goods\b",
    ],
    "yarn_knitting": [
        r"\byarn\b",
        r"\byarns\b",
        r"\bknitting\b",
        r"\bknitwear\b",
        r"\bwool - retail\b",
        r"\bwool retail\b",
    ],
    "raw_textiles": [
        r"\bwool buyers?\b",
        r"\bwool brokers?\b",
        r"\bwool merchants?\b",
        r"\bwool selling brokers?\b",
        r"\bwool scourers?\b",
        r"\bwool & produce brokers?\b",
        r"\bwool and produce brokers?\b",
    ],
}

RAG_FACTORY_PATTERN = re.compile(
    r"\b(manufacturers?|manufacturing|factories|factory|mills?|works|sewing contractors?)\b",
    re.IGNORECASE,
)

RAG_DEALER_PATTERN = re.compile(
    r"\b(wholesalers?|merchants?|importers?|dealers?|warehousemen|warehouse\s*men|agents?|representatives?)\b",
    re.IGNORECASE,
)

COLONIAL_ECONOMY_PATTERNS = {
    "wool_pastoral": [
        r"\bwool\b",
        r"\bpastoral\b",
        r"\bstock\s*&\s*station\b",
        r"\bstock and station\b",
        r"\bstation agents?\b",
        r"\blive stock\b",
        r"\bcattle\b",
        r"\bsheep\b",
        r"\bhides?\b",
        r"\bskin merchants?\b",
        r"\bskin brokers?\b",
        r"\bhide\s*&\s*skin\b",
        r"\btallow\b",
        r"\bproduce brokers?\b",
        r"\bproduce merchants?\b",
    ],
    "finance_banking": [
        r"\bbanks?\b",
        r"\bbanking\b",
        r"\bfinance\b",
        r"\bfinancial\b",
        r"\bmortgage\b",
        r"\bbuilding societies\b",
        r"\binvestment\b",
        r"\bloan\b",
        r"\bcredit foncier\b",
        r"\btrustee\b",
    ],
    "land_real_estate": [
        r"\bestate agents?\b",
        r"\breal estate\b",
        r"\bland agents?\b",
        r"\bland brokers?\b",
        r"\bauctioneers?\b",
        r"\bvaluators?\b",
        r"\bproperty\b",
        r"\bsubdivision\b",
    ],
    "stock_share_speculation": [
        r"\bstock\s*&\s*share\b",
        r"\bstock and share\b",
        r"\bshare brokers?\b",
        r"\bsharebrokers?\b",
        r"\bmining brokers?\b",
        r"\bexchange\b",
    ],
    "gold_mining": [
        r"\bgold buyers?\b",
        r"\bgold mines?\b",
        r"\bgold mining\b",
        r"\bgold dredg",
        r"\bmining\b",
        r"\bmines?\b",
        r"\bmineral\b",
        r"\bassayers?\b",
        r"\bquartz\b",
        r"\bdredging\b",
    ],
    "shipping_export": [
        r"\bshipping\b",
        r"\bship owners?\b",
        r"\bshipbrokers?\b",
        r"\bsteamship\b",
        r"\bsteam ship\b",
        r"\bexporters?\b",
        r"\bimporters?\b",
        r"\bcustoms agents?\b",
        r"\bforwarding agents?\b",
        r"\bfreight\b",
        r"\bwharf\b",
        r"\bmarine stores?\b",
    ],
    "insurance_trust": [
        r"\binsurance\b",
        r"\bassurance\b",
        r"\btrustee\b",
        r"\bexecutor\b",
        r"\bguarantee\b",
        r"\bindemnity\b",
    ],
}

COMMUNICATIONS_PATTERNS = {
    "newspapers_publishing": [
        r"\bnewspapers?\b",
        r"\bperiodicals?\b",
        r"\bpublishers?\b",
        r"\bpublishing\b",
        r"\bpress\b",
        r"\bjournal\b",
        r"\bmagazines?\b",
    ],
    "printing_lithography": [
        r"\bprinters?\b",
        r"\bprinting\b",
        r"\blithographers?\b",
        r"\blithography\b",
        r"\btypesetters?\b",
        r"\bphoto-?engravers?\b",
        r"\bengravers?\b",
        r"\bbookbinders?\b",
    ],
    "post_courier": [
        r"\bpost offices?\b",
        r"\bpostal\b",
        r"\bmail\b",
        r"\bcouriers?\b",
        r"\bdelivery services?\b",
        r"\bparcel\b",
        r"\bcarriers?\b",
        r"\bmessenger services?\b",
    ],
    "telephone_telegraph": [
        r"\btelephone\b",
        r"\btelephones?\b",
        r"\btelegraph\b",
        r"\btelegraphs?\b",
        r"\bcable\b",
        r"\bintercommunication\b",
        r"\bswitchboards?\b",
    ],
    "radio_wireless": [
        r"\bradio\b",
        r"\bradios?\b",
        r"\bwireless\b",
        r"\btelevision\b",
        r"\btv\b",
        r"\btransmitters?\b",
        r"\breceivers?\b",
    ],
    "advertising_signage": [
        r"\badvertising\b",
        r"\badvertisers?\b",
        r"\bsignwriters?\b",
        r"\bsigns?\b",
        r"\bbillposters?\b",
        r"\bposter\b",
        r"\bdisplay\b",
        r"\bcommercial artists?\b",
    ],
    "stationery_newsagents": [
        r"\bstationers?\b",
        r"\bstationery\b",
        r"\bnewsagents?\b",
        r"\bbooksellers?\b",
        r"\bbook sellers?\b",
        r"\blibraries?\b",
        r"\bcirculating libraries?\b",
    ],
    "photography_reproduction": [
        r"\bphotographers?\b",
        r"\bphotography\b",
        r"\bphotographic\b",
        r"\bphotostat\b",
        r"\bblue printers?\b",
        r"\bblueprinters?\b",
        r"\bcopying\b",
        r"\bduplicating\b",
        r"\breproduction\b",
    ],
}

METROPOLITAN_MAIL_PATTERNS = {
    "official_post": [
        r"\bpost offices?\b",
        r"\bpostal services?\b",
        r"\bmail service\b",
    ],
    "mailing_direct_mail": [
        r"\bdirect mail\b",
        r"\bmailing services?\b",
        r"\bmail advertising\b",
        r"\badvertising - direct mail\b",
        r"\bautomail\b",
    ],
    "messenger_services": [
        r"\bmessenger services?\b",
        r"\bmessengers?\b",
        r"\bdespatch\b",
        r"\bdispatch\b",
    ],
    "parcel_cash_delivery": [
        r"\bparcel\b",
        r"\bcash carriers?\b",
        r"\bcouriers?\b",
        r"\bdelivery services?\b",
        r"\bpick-?up\b",
    ],
    "carriers_cartage": [
        r"\bcarriers?\b",
        r"\bcartage\b",
        r"\bmotor carriers?\b",
    ],
    "forwarding_agents": [
        r"\bforwarding agents?\b",
        r"\bfreight forward",
    ],
    "newspaper_distribution": [
        r"\bnewspaper delivery\b",
        r"\bnewspaper distributors?\b",
        r"\bnews distributors?\b",
    ],
    "telegraph_telephone_substitutes": [
        r"\btelegraph\b",
        r"\btelegraphs?\b",
        r"\btelephone\b",
        r"\btelephones?\b",
        r"\bcable\b",
    ],
}

WEIRD_PENALTY_TERMS = {
    "retail",
    "agents",
    "general",
    "manufacturers",
    "importers",
    "dealers",
    "merchants",
}

CHINESE_CANTONESE_SURNAME_SOURCE = "https://en.wikipedia.org/wiki/List_of_common_Chinese_surnames"
CHINESE_CANTONESE_SURNAME_TOKENS = {
    "au", "baak", "bahk", "banh", "can", "ceoi", "ceon", "chan", "chang", "chao", "chau", "chaw",
    "che", "chean", "cheang", "chee", "cheng", "cheong", "cheung", "chiang", "chin", "ching", "chio",
    "chiu", "cho", "choi", "chon", "chong", "chow", "choy", "chu", "chue", "chui", "chun", "chung",
    "cin", "cing", "coi", "cou", "daai", "dang", "ding", "do", "dong", "dou", "dung", "dyun", "eng",
    "faan", "fan", "fong", "foo", "fu", "fung", "ga", "gaa", "gam", "geung", "go", "goeng", "gong",
    "goo", "gou", "gu", "gum", "gung", "gwok", "ha", "haa", "ham", "hao", "hau", "heoi", "heung",
    "ho", "hoe", "hoeng", "hoi", "hom", "hon", "hong", "huhng", "hui", "hung", "iam", "iao", "iau",
    "ieong", "im", "io", "ip", "iu", "jam", "jao", "jau", "jim", "jip", "jiu", "joeng", "jong",
    "jyun", "ka", "kam", "keong", "keung", "khoo", "kiu", "ko", "kok", "kong", "kou", "ku", "kung",
    "kuok", "kwok", "kwong", "laai", "lai", "lam", "lang", "lao", "lau", "law", "lay", "lee", "lei",
    "leng", "leoi", "leong", "leow", "leung", "lew", "li", "liew", "lio", "liu", "lo", "loeng",
    "loh", "loi", "lok", "long", "loong", "lor", "lou", "lowe", "lui", "luk", "lum", "lung", "luu",
    "ly", "ma", "maa", "maan", "maang", "mah", "man", "mang", "mar", "meng", "mo", "mok", "mou",
    "ng", "ngai", "ngo", "pak", "pang", "poon", "pun", "sam", "san", "seac", "seak", "sek", "sen",
    "sham", "shaw", "shek", "sheung", "shiu", "shum", "si", "sio", "sit", "siu", "so", "soeng",
    "sou", "suen", "sum", "sun", "sung", "syun", "sze", "taam", "tai", "tam", "tang", "tao", "teng",
    "theng", "tin", "ting", "to", "tom", "tong", "tou", "tow", "toy", "tsang", "tse", "tseon",
    "tseun", "tseung", "tso", "tsoi", "tsong", "tsua", "tsui", "tuen", "tun", "tung", "ung", "uyee",
    "vai", "vang", "vong", "vu", "wai", "wan", "wang", "wong", "woo", "wu", "wung", "xi", "yam",
    "yau", "yeap", "yeong", "yeow", "yeung", "yi", "yik", "yim", "yip", "yiu", "you", "young", "yu",
    "yue", "yuen", "yum", "zang", "zau", "ze", "zeng", "ziu", "zoeng", "zong", "zung", "zyu",
}
CHINESE_SURNAME_COLLISION_TOKENS = {
    "au", "can", "do", "eng", "ga", "go", "ha", "ham", "ho", "hon", "iam", "im", "ka", "lang", "law", "lay",
    "lee", "li", "long", "lowe", "ma", "man", "mar", "ng", "sam", "san", "sen", "shaw", "sun",
    "tin", "to", "tom", "wang", "young", "fan", "hoe", "jim", "lou", "pak", "toy",
}

FALLBACK_FEMALE_NAMES = {
    "ada",
    "adelaide",
    "agnes",
    "alice",
    "alma",
    "annie",
    "beatrice",
    "bessie",
    "caroline",
    "catherine",
    "charlotte",
    "clara",
    "daisy",
    "dorothy",
    "edith",
    "edna",
    "eileen",
    "eliza",
    "elizabeth",
    "ellen",
    "elsie",
    "emily",
    "emma",
    "esther",
    "eva",
    "florence",
    "frances",
    "gertrude",
    "grace",
    "hannah",
    "harriet",
    "helen",
    "ida",
    "isabella",
    "jane",
    "jean",
    "jessie",
    "joan",
    "kate",
    "katherine",
    "laura",
    "lilian",
    "lillian",
    "louisa",
    "lucy",
    "mabel",
    "margaret",
    "maria",
    "marie",
    "marion",
    "martha",
    "mary",
    "matilda",
    "maud",
    "may",
    "minnie",
    "nellie",
    "nora",
    "olive",
    "phyllis",
    "rose",
    "ruby",
    "sarah",
    "sophia",
    "susannah",
    "violet",
    "winifred",
}

FALLBACK_MALE_NAMES = {
    "alfred",
    "arthur",
    "charles",
    "david",
    "edward",
    "ernest",
    "frank",
    "frederick",
    "george",
    "harold",
    "henry",
    "herbert",
    "james",
    "john",
    "joseph",
    "lewis",
    "robert",
    "samuel",
    "thomas",
    "walter",
    "william",
}

PERSON_SKIP_WORDS = {
    "and",
    "co",
    "company",
    "ltd",
    "limited",
    "pty",
    "py",
    "ld",
    "sons",
    "son",
    "bros",
    "brothers",
    "the",
    "estate",
    "association",
    "assoc",
    "bureau",
    "center",
    "centre",
    "clinic",
    "clinics",
    "council",
    "district",
    "dstrct",
    "home",
    "homes",
    "hospital",
    "hospitals",
    "hostel",
    "hostels",
    "mission",
    "nrsng",
    "nurses",
    "nursing",
    "service",
    "services",
    "society",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run predefined Sands research questions.")
    parser.add_argument(
        "question",
        nargs="?",
        default="all",
        help="Question id, or 'all'. Use --list to show ids.",
    )
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--mode", choices=("practical", "all"), default="practical")
    parser.add_argument("--max-records", type=int, default=5000)
    parser.add_argument("--ssa-names-zip", type=Path, default=DEFAULT_SSA_NAMES_ZIP)
    return parser.parse_args()


def parse_point(wkt: str) -> Tuple[Optional[float], Optional[float]]:
    match = POINT_RE.match(wkt or "")
    if not match:
        return None, None
    return float(match.group(1)), float(match.group(2))


def clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def clean_int(value: Any) -> Optional[int]:
    text = clean(value)
    if text is None:
        return None
    try:
        return int(text)
    except ValueError:
        return None


def lower_text(*values: Any) -> str:
    return " ".join(str(value or "").lower() for value in values)


def parse_street_number(value: Any) -> Optional[int]:
    text = clean(value)
    if not text:
        return None
    match = re.search(r"\d+", text)
    return int(match.group(0)) if match else None


def street_label(record: Dict[str, Any]) -> str:
    name = clean(record.get("adopted_street_name")) or "(blank)"
    street_type = clean(record.get("adopted_street_type"))
    if street_type and not re.search(rf"\b{re.escape(street_type)}\b", name, re.IGNORECASE):
        name = f"{name} {street_type}"
    tokens = name.split()
    if tokens:
        suffix_key = tokens[-1].strip(".,").lower()
        if suffix_key in STREET_SUFFIXES:
            tokens[-1] = STREET_SUFFIXES[suffix_key]
            name = " ".join(tokens)
    return name


def street_locality_label(record: Dict[str, Any]) -> str:
    street = record.get("adopted_street_label") or street_label(record)
    locality = clean(record.get("adopted_locality"))
    return f"{street}, {locality}" if locality else street


def read_records(path: Path, mode: str) -> List[Dict[str, Any]]:
    records = []
    with path.open("r", encoding="utf8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if mode == "practical" and clean(row.get("qa_locationtype")) not in PRACTICAL_LOCATION_TYPES:
                continue
            longitude, latitude = parse_point(row.get("geom", ""))
            record = {
                "id": clean(row.get("vdpid")),
                "unique_id": clean_int(row.get("unique_id")),
                "year": clean_int(row.get("directory")),
                "business_type": clean(row.get("business_type")),
                "business_name": clean(row.get("business_name")),
                "address": clean(row.get("address")),
                "adopted_street_no": clean(row.get("adopted_street_no")),
                "adopted_street_name": clean(row.get("adopted_street_name")),
                "adopted_street_type": clean(row.get("adopted_street_type")),
                "adopted_locality": clean(row.get("adopted_locality")),
                "qa_locationtype": clean(row.get("qa_locationtype")),
                "post_geocode_location_quality": clean(row.get("post_geocode_location_quality")),
                "longitude": longitude,
                "latitude": latitude,
                "slv_url": clean(row.get("slv_url")),
            }
            record["adopted_street_label"] = street_label(record)
            record["adopted_street_locality_label"] = street_locality_label(record)
            records.append(record)
    return records


def contains_any(text: str, terms: Iterable[str]) -> bool:
    return any(term in text for term in terms)


def is_collins_medical(record: Dict[str, Any]) -> bool:
    street = (record.get("adopted_street_label") or "").lower()
    if street not in {"collins street", "collins st"}:
        return False
    return contains_any(lower_text(record.get("business_type"), record.get("business_name")), MEDICAL_TERMS)


def is_cordial_maker(record: Dict[str, Any]) -> bool:
    text = lower_text(record.get("business_type"), record.get("business_name"))
    return "cordial" in text or "aerated water" in text or "soft drink" in text


def is_oyster_bourke(record: Dict[str, Any]) -> bool:
    text = lower_text(record.get("business_type"), record.get("business_name"), record.get("address"))
    street = (record.get("adopted_street_label") or "").lower()
    if "oyster" not in text or street not in {"bourke street", "bourke st"}:
        return False
    number = parse_street_number(record.get("adopted_street_no"))
    return number is None or number <= 350


def is_inner_north_industry(record: Dict[str, Any]) -> bool:
    if not is_inner_north(record):
        return False
    return contains_any(lower_text(record.get("business_type")), INDUSTRIAL_TERMS)


def is_inner_north(record: Dict[str, Any]) -> bool:
    locality_text = lower_text(record.get("adopted_locality"), record.get("address"))
    return any(locality in locality_text for locality in INNER_NORTH_LOCALITIES)


def is_missing_friends(record: Dict[str, Any]) -> bool:
    text = lower_text(record.get("business_type"), record.get("business_name"), record.get("address"))
    return bool(
        re.search(
            r"\bmissing\s+friends?\b|\benquiry\s+agents?\b|\binquiry\s+agents?\b|"
            r"\benquiry\s+offices?\b|\binquiry\s+offices?\b|\bprivate\s+detectives?\b|"
            r"\bdetective\s+agenc(?:y|ies)\b|\bdetectives?\b|\btracing\s+agents?\b",
            text,
        )
    )


def is_collins_street(record: Dict[str, Any]) -> bool:
    return (record.get("adopted_street_label") or "").lower() in {"collins street", "collins st"}


def is_bourke_top_end(record: Dict[str, Any]) -> bool:
    if (record.get("adopted_street_label") or "").lower() not in {"bourke street", "bourke st"}:
        return False
    number = parse_street_number(record.get("adopted_street_no"))
    return number is None or number <= 350


def has_women_signal(record: Dict[str, Any]) -> bool:
    name = f" {record.get('business_name') or ''} "
    return bool(re.search(r"\b(Mrs|Miss|Misses|Madame|Mme)\b", name, re.IGNORECASE))


def women_title(record: Dict[str, Any]) -> Optional[str]:
    name = f" {record.get('business_name') or ''} "
    match = re.search(r"\b(Misses|Miss|Mrs|Madame|Mme)\b", name, re.IGNORECASE)
    if not match:
        return None
    title = match.group(1).lower()
    if title == "misses":
        return "Misses"
    if title == "miss":
        return "Miss"
    if title == "mrs":
        return "Mrs"
    if title == "madame":
        return "Madame"
    return "Mme"


def has_company_signal(record: Dict[str, Any]) -> bool:
    name = f" {record.get('business_name') or ''} "
    return bool(
        re.search(
            r"\b(Pty|Py|Ltd|Ld|Limited|Co|Coy|Company|Corp|Corporation|Inc)\b",
            name,
            re.IGNORECASE,
        )
    )


def load_name_gender_index(names_zip: Path) -> Tuple[Dict[str, Dict[str, int]], str]:
    counts: Dict[str, Dict[str, int]] = collections.defaultdict(lambda: {"F": 0, "M": 0})
    if names_zip.exists() and zipfile.is_zipfile(names_zip):
        with zipfile.ZipFile(names_zip) as archive:
            for name in archive.namelist():
                match = re.fullmatch(r"yob(\d{4})\.txt", Path(name).name)
                if not match:
                    continue
                year = int(match.group(1))
                if year < 1880 or year > 1974:
                    continue
                with archive.open(name) as handle:
                    for raw_line in handle:
                        given_name, sex, count = raw_line.decode("utf8").strip().split(",")
                        if sex in {"F", "M"}:
                            counts[given_name.lower()][sex] += int(count)
        if counts:
            return dict(counts), f"SSA national baby names zip: {names_zip}"

    for name in FALLBACK_FEMALE_NAMES:
        counts[name]["F"] = 100
        counts[name]["M"] = 0
    for name in FALLBACK_MALE_NAMES:
        counts[name]["F"] = 0
        counts[name]["M"] = 100
    return dict(counts), "built-in fallback name list; SSA zip unavailable or invalid"


def clean_name_token(token: str) -> str:
    token = re.sub(r"[^A-Za-z'-]", "", token).strip("'-").lower()
    return token


def extract_given_name(record: Dict[str, Any]) -> Tuple[Optional[str], str]:
    name = record.get("business_name") or ""
    if not name:
        return None, "unknown"
    if has_company_signal(record):
        return None, "company_or_nonperson"

    cleaned = re.sub(r"\([^)]*\)", " ", name)
    cleaned = re.sub(
        r"\b(Mrs|Misses|Miss|Madame|Mme|Mr|Dr|Prof|Sister)\b\.?",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None, "unknown"

    has_comma = "," in cleaned
    candidate_section = cleaned.split(",", 1)[1] if has_comma else cleaned
    tokens = [clean_name_token(token) for token in candidate_section.split()]
    tokens = [token for token in tokens if token]

    if not has_comma and len(tokens) > 1:
        for token in tokens:
            if token in PERSON_SKIP_WORDS:
                return None, "company_or_nonperson"
        for token in tokens[1:]:
            if len(token) > 1:
                return token, "given_name"
        if any(len(token) == 1 for token in tokens[1:]):
            return None, "initial_only"

    for token in tokens:
        if token in PERSON_SKIP_WORDS:
            return None, "company_or_nonperson"
        if len(token) == 1:
            continue
        return token, "given_name"

    if any(len(token) == 1 for token in tokens):
        return None, "initial_only"

    return None, "unknown"


def classify_given_name(given_name: Optional[str], extraction_status: str, name_index: Dict[str, Dict[str, int]]) -> Tuple[str, Optional[float]]:
    if extraction_status != "given_name" or not given_name:
        return extraction_status, None
    counts = name_index.get(given_name.lower())
    if not counts:
        return "unknown_given_name", None
    female = counts.get("F", 0)
    male = counts.get("M", 0)
    total = female + male
    if total < 20:
        return "unknown_given_name", None
    female_share = female / total
    if female_share >= 0.85:
        return "likely_woman_given_name", female_share
    if female_share <= 0.15:
        return "likely_man_given_name", 1 - female_share
    return "ambiguous_given_name", max(female_share, 1 - female_share)


def infer_name_category(record: Dict[str, Any], name_index: Dict[str, Dict[str, int]]) -> Tuple[str, Optional[str], Optional[float]]:
    title = women_title(record)
    if title:
        return "explicit_woman_title", None, 1.0
    given_name, extraction_status = extract_given_name(record)
    category, confidence = classify_given_name(given_name, extraction_status, name_index)
    return category, given_name, confidence


def broad_geography(record: Dict[str, Any]) -> str:
    locality = lower_text(record.get("adopted_locality"))
    if any(term in locality for term in CBD_LOCALITY_TERMS):
        return "CBD and central Melbourne"
    if any(term in locality for term in INNER_SUBURB_TERMS):
        return "inner suburbs"
    if locality:
        return "outer/suburban/regional"
    return "unknown locality"


def has_chinese_signal(record: Dict[str, Any]) -> bool:
    text = lower_text(record.get("business_name"), record.get("business_type"), record.get("address"))
    return bool(re.search(r"\bchinese\b", text))


def name_word_tokens(value: Any) -> List[str]:
    return [
        token.strip("'").lower()
        for token in re.findall(r"[A-Za-z][A-Za-z']*", str(value or ""))
        if token.strip("'")
    ]


def chinese_surname_hits(record: Dict[str, Any]) -> List[str]:
    tokens = [
        token
        for token in name_word_tokens(record.get("business_name"))
        if token not in PERSON_SKIP_WORDS
    ]
    return sorted(set(token for token in tokens if token in CHINESE_CANTONESE_SURNAME_TOKENS))


def chinese_candidate_category(record: Dict[str, Any]) -> Tuple[Optional[str], List[str]]:
    hits = chinese_surname_hits(record)
    explicit = has_chinese_signal(record)
    if explicit and hits:
        return "explicit_chinese_and_surname", hits
    if explicit:
        return "explicit_chinese_text", hits
    if not hits:
        return None, []
    non_collision_hits = [
        token
        for token in hits
        if token not in CHINESE_SURNAME_COLLISION_TOKENS and len(token) >= 3
    ]
    if non_collision_hits:
        return "surname_candidate_review", non_collision_hits
    return "surname_collision_prone", hits


def noxious_zone(record: Dict[str, Any]) -> Optional[str]:
    locality = (record.get("adopted_locality") or "").strip().lower()
    if locality in CBD_CORE_LOCALITIES:
        return "cbd_core"
    if locality in CBD_FRINGE_LOCALITIES:
        return "near_cbd_fringe"
    return None


def term_pattern(term: str) -> str:
    return r"\b" + r"\s+".join(re.escape(part) for part in term.split()) + r"s?\b"


def noxious_categories(record: Dict[str, Any]) -> List[str]:
    trade = lower_text(record.get("business_type"))
    if re.search(r"\bstock\s*&\s*share\b|\bshare\s*brokers?\b", trade):
        return []
    if re.search(r"\bskin\s+specialists?\b", trade):
        return []
    categories = []
    for category, terms in NOXIOUS_CATEGORY_TERMS.items():
        if any(re.search(term_pattern(term), trade) for term in terms):
            categories.append(category)
    if "animal_products" in categories and "meat_livestock" not in categories:
        categories.append("meat_livestock")
    return sorted(set(categories))


def noxious_site_confidence(record: Dict[str, Any]) -> Tuple[str, str]:
    trade = lower_text(record.get("business_type"))
    if any(re.search(term_pattern(term), trade) for term in LIKELY_OFFICE_TERMS):
        return "likely_office_or_broker", "trade label contains broker/agent/importer/exporter/merchant/representative language"
    if any(re.search(term_pattern(term), trade) for term in LIKELY_PHYSICAL_TERMS):
        return "likely_physical_site", "trade label names a shop, workshop, yard, stable, or processing activity"
    if re.search(r"\bmanufacturer?s?\b|\bmanufacturing\b|\bworks\b", trade):
        return "maybe_physical", "manufacturer/works label may be a site, office, or city trade address"
    return "maybe_physical", "category match without enough wording to separate site from office"


def noxious_row(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    zone = noxious_zone(record)
    if not zone:
        return None
    categories = noxious_categories(record)
    if not categories:
        return None
    confidence, reason = noxious_site_confidence(record)
    return {
        **compact_record(record),
        "slv_url": record.get("slv_url"),
        "zone": zone,
        "categories": categories,
        "primary_category": categories[0],
        "site_confidence": confidence,
        "site_confidence_reason": reason,
    }


def rag_trade_categories(record: Dict[str, Any]) -> List[str]:
    trade = lower_text(record.get("business_type"))
    categories = []
    for category, patterns in RAG_TRADE_CATEGORY_PATTERNS.items():
        if any(re.search(pattern, trade) for pattern in patterns):
            categories.append(category)
    return sorted(set(categories))


def rag_trade_row(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    categories = rag_trade_categories(record)
    if not categories:
        return None
    trade = record.get("business_type") or ""
    address_text = lower_text(record.get("address"))
    label = (record.get("adopted_street_label") or street_label(record)).lower()
    locality = record.get("adopted_locality") or ""
    flinders_lane = bool(
        label == "flinders lane"
        or re.search(r"\b(flinders|flindrs|flinders?)\s*[- ]?(la|lane)\b|\bflinders-la\b", address_text)
    )
    row = {
        **compact_record(record),
        "slv_url": record.get("slv_url"),
        "categories": categories,
        "primary_category": categories[0],
        "is_factory_or_maker": bool(RAG_FACTORY_PATTERN.search(trade)),
        "is_dealer_or_wholesale": bool(RAG_DEALER_PATTERN.search(trade)),
        "is_flinders_lane": flinders_lane,
        "geography": broad_geography(record),
    }
    if (locality or "").lower() == "melbourne":
        row["geography"] = "CBD core"
    return row


def cbd_street_hierarchy(record: Dict[str, Any]) -> Optional[str]:
    if (record.get("adopted_locality") or "").lower() != "melbourne":
        return None
    label = (record.get("adopted_street_label") or street_label(record)).lower()
    street_type = (record.get("adopted_street_type") or "").lower()
    if label in LITTLE_CBD_STREETS or label.startswith("little "):
        return "little_street"
    if street_type in {"lane", "place", "court", "square"}:
        return "lane_place_court"
    if label in MAJOR_CBD_STREETS:
        return "major_street"
    return "other_cbd_street"


def is_rag_trade(record: Dict[str, Any]) -> bool:
    return bool(rag_trade_categories(record))


def is_noxious_like(record: Dict[str, Any]) -> bool:
    return bool(noxious_categories(record))


def is_medical_like(record: Dict[str, Any]) -> bool:
    return contains_any(lower_text(record.get("business_type"), record.get("business_name")), MEDICAL_TERMS)


def colonial_economy_categories(record: Dict[str, Any]) -> List[str]:
    trade = lower_text(record.get("business_type"))
    name = lower_text(record.get("business_name"))
    categories = []
    for category, patterns in COLONIAL_ECONOMY_PATTERNS.items():
        haystack = f"{trade} {name}" if category == "gold_mining" else trade
        if any(re.search(pattern, haystack) for pattern in patterns):
            categories.append(category)
    if "finance_banking" in categories and "insurance_trust" in categories:
        categories = sorted(set(categories))
    return sorted(set(categories))


def colonial_economy_row(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    categories = colonial_economy_categories(record)
    if not categories:
        return None
    return {
        **compact_record(record),
        "categories": categories,
        "primary_category": categories[0],
        "street_hierarchy": cbd_street_hierarchy(record),
        "broad_geography": broad_geography(record),
    }


def communications_categories(record: Dict[str, Any]) -> List[str]:
    trade = lower_text(record.get("business_type"))
    categories = []
    for category, patterns in COMMUNICATIONS_PATTERNS.items():
        if any(re.search(pattern, trade) for pattern in patterns):
            categories.append(category)
    return sorted(set(categories))


def communications_row(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    categories = communications_categories(record)
    if not categories:
        return None
    return {
        **compact_record(record),
        "categories": categories,
        "primary_category": categories[0],
        "street_hierarchy": cbd_street_hierarchy(record),
        "broad_geography": broad_geography(record),
    }


def metropolitan_mail_categories(record: Dict[str, Any]) -> List[str]:
    trade = lower_text(record.get("business_type"))
    categories = []
    for category, patterns in METROPOLITAN_MAIL_PATTERNS.items():
        if any(re.search(pattern, trade) for pattern in patterns):
            categories.append(category)
    if "carriers_cartage" in categories and "forwarding_agents" in categories:
        categories.remove("carriers_cartage")
    return categories


def metropolitan_mail_row(record: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    categories = metropolitan_mail_categories(record)
    if not categories:
        return None
    return {
        **compact_record(record),
        "categories": categories,
        "primary_category": categories[0],
        "street_hierarchy": cbd_street_hierarchy(record),
        "broad_geography": broad_geography(record),
    }


def timeline(records: List[Dict[str, Any]]) -> Dict[int, int]:
    counts = collections.Counter(record["year"] for record in records if record.get("year") is not None)
    return dict(sorted(counts.items()))


def top_counts(records: List[Dict[str, Any]], field: str, limit: int = 20) -> List[Dict[str, Any]]:
    counter = collections.Counter(record.get(field) or "(blank)" for record in records)
    return [{"value": value, "count": count} for value, count in counter.most_common(limit)]


def decade_counts(records: List[Dict[str, Any]], field: str, limit: int = 8) -> Dict[int, List[Dict[str, Any]]]:
    grouped: Dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
    for record in records:
        year = record.get("year")
        if year is None:
            continue
        grouped[year][record.get(field) or "(blank)"] += 1
    return {
        year: [{"value": value, "count": count} for value, count in counter.most_common(limit)]
        for year, counter in sorted(grouped.items())
    }


def trade_frequencies(records: List[Dict[str, Any]]) -> collections.Counter:
    return collections.Counter(record.get("business_type") or "(blank)" for record in records)


def weird_trade_rows(all_records: List[Dict[str, Any]], limit: int = 80) -> List[Dict[str, Any]]:
    frequencies = trade_frequencies(all_records)
    rows = []
    for trade, count in frequencies.items():
        if trade == "(blank)":
            continue
        tokens = re.findall(r"[A-Za-z]+", trade.lower())
        rare_score = 12 / math.sqrt(count)
        length_score = min(len(trade), 80) / 10
        specificity_score = max(len(tokens) - 2, 0) * 1.3
        penalty = sum(1.2 for token in tokens if token in WEIRD_PENALTY_TERMS)
        score = rare_score + length_score + specificity_score - penalty
        examples = [record for record in all_records if (record.get("business_type") or "(blank)") == trade][:3]
        rows.append(
            {
                "trade": trade,
                "count": count,
                "score": round(score, 3),
                "examples": [compact_record(record) for record in examples],
            }
        )
    return sorted(rows, key=lambda row: (-row["score"], row["count"], row["trade"]))[:limit]


def compact_record(record: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": record.get("id"),
        "year": record.get("year"),
        "business_name": record.get("business_name"),
        "business_type": record.get("business_type"),
        "address": record.get("address"),
        "adopted_street_name": record.get("adopted_street_name"),
        "adopted_street_type": record.get("adopted_street_type"),
        "adopted_street_label": record.get("adopted_street_label") or street_label(record),
        "adopted_street_locality_label": record.get("adopted_street_locality_label") or street_locality_label(record),
        "adopted_locality": record.get("adopted_locality"),
        "longitude": record.get("longitude"),
        "latitude": record.get("latitude"),
        "qa_locationtype": record.get("qa_locationtype"),
        "slv_url": record.get("slv_url"),
    }


def markdown_table(rows: List[Dict[str, Any]], first_label: str) -> str:
    lines = [f"| {first_label} | Count |", "| --- | ---: |"]
    for row in rows:
        lines.append(f"| {row['value']} | {row['count']} |")
    return "\n".join(lines)


def percentage(value: float) -> str:
    return f"{value * 100:.1f}%"


def context_share(records: List[Dict[str, Any]], universe: List[Dict[str, Any]]) -> List[Tuple[int, int, int, float]]:
    matched = collections.Counter(record["year"] for record in records if record.get("year") is not None)
    totals = collections.Counter(record["year"] for record in universe if record.get("year") is not None)
    rows = []
    for year in sorted(totals):
        total = totals[year]
        count = matched[year]
        rows.append((year, count, total, count / total if total else 0.0))
    return rows


def render_standard_report(
    question: Dict[str, Any],
    records: List[Dict[str, Any]],
    notes: List[str],
    universe: Optional[List[Dict[str, Any]]] = None,
) -> str:
    lines = [
        f"# {question['title']}",
        "",
        question["description"],
        "",
        f"- Matched records: `{len(records)}`",
        f"- Years covered: `{min((r['year'] for r in records if r.get('year')), default='n/a')}` to `{max((r['year'] for r in records if r.get('year')), default='n/a')}`",
        "",
        "## Caveats",
        "",
    ]
    lines.extend(f"- {note}" for note in notes)
    lines.extend(["", "## Timeline", "", "| Year | Count |", "| --- | ---: |"])
    for year, count in timeline(records).items():
        lines.append(f"| {year} | {count} |")
    if universe is not None:
        lines.extend(
            [
                "",
                "## Context Share",
                "",
                f"Denominator: {question.get('universe_description', 'context records')}.",
                "",
                "| Year | Matched | Context total | Share |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for year, count, total, share in context_share(records, universe):
            lines.append(f"| {year} | {count} | {total} | {share * 100:.1f}% |")
    lines.extend(["", "## Top Trades", "", markdown_table(top_counts(records, "business_type"), "Trade")])
    lines.extend(["", "## Top Street Localities", "", markdown_table(top_counts(records, "adopted_street_locality_label"), "Street/locality")])
    lines.extend(["", "## Top Localities", "", markdown_table(top_counts(records, "adopted_locality"), "Locality")])
    lines.extend(["", "## Examples", ""])
    for record in records[:40]:
        lines.append(
            f"- {record.get('year')} | {record.get('business_name')} | {record.get('business_type')} | {record.get('address')}"
        )
    return "\n".join(lines) + "\n"


def write_outputs(
    output_dir: Path,
    question_id: str,
    records: List[Dict[str, Any]],
    exported_records: List[Dict[str, Any]],
    report: str,
) -> None:
    destination = output_dir / question_id
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "summary.md").write_text(report, encoding="utf8")
    (destination / "records.json").write_text(
        json.dumps(
            {
                "matched_count": len(records),
                "exported_count": len(exported_records),
                "records": [compact_record(record) for record in exported_records],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf8",
    )
    (destination / "timeline.json").write_text(json.dumps(timeline(records), indent=2), encoding="utf8")
    print(f"Wrote {question_id}: {len(records):,} matched records to {destination}")


def question_definitions() -> Dict[str, Dict[str, Any]]:
    return {
        "cordial-makers": {
            "title": "Cordial Makers And Aerated Water",
            "description": "Records whose trade or name mentions cordial, aerated water, or soft drinks.",
            "filter": is_cordial_maker,
            "universe_filter": lambda record: True,
            "universe_description": "all practical records",
            "notes": ["This is a keyword slice; related bottlers may be missed if neither cordial nor aerated water appears."],
        },
        "oyster-bars-bourke": {
            "title": "Oyster Bars Around The Top End Of Bourke Street",
            "description": "Oyster-related records on Bourke Street, using street numbers up to 350 where available.",
            "filter": is_oyster_bourke,
            "universe_filter": is_bourke_top_end,
            "universe_description": "all practical records on Bourke Street numbers up to 350",
            "notes": [
                "Top end is approximated as Bourke Street numbers up to 350.",
                "This captures text mentioning oyster; restaurants without oyster in the trade/name/address are excluded.",
            ],
        },
        "collins-medical": {
            "title": "Collins Street Medical And Health Professions",
            "description": "Medical and health-related records on adopted Collins Street.",
            "filter": is_collins_medical,
            "universe_filter": is_collins_street,
            "universe_description": "all practical records on adopted Collins Street",
            "notes": ["Medical is defined by keyword terms across business type and business name."],
        },
        "inner-north-industry": {
            "title": "Inner North Industrial Records",
            "description": "Manufacturing, works, engineering, textile, metal, printing, and related industrial records in inner-north localities.",
            "filter": is_inner_north_industry,
            "universe_filter": is_inner_north,
            "universe_description": "all practical records in the approximate inner-north locality set",
            "notes": [
                "Inner north is an approximate locality keyword set, not a polygon.",
                "Industry is a keyword family, so it measures a working definition rather than a formal economic class.",
            ],
        },
        "women-signals": {
            "title": "Women-Flagged Records",
            "description": "Records whose business name contains Mrs, Miss, Misses, Madame, or Mme.",
            "filter": has_women_signal,
            "universe_filter": lambda record: True,
            "universe_description": "all practical records",
            "notes": [
                "This is not a count of women-run businesses.",
                "It only counts explicit textual signals in the listing name and will miss many women and include ambiguous cases.",
            ],
        },
        "chinese-signals": {
            "title": "Chinese-Flagged Records",
            "description": "Records whose name, trade, or address explicitly contains the word Chinese.",
            "filter": has_chinese_signal,
            "universe_filter": lambda record: True,
            "universe_description": "all practical records",
            "notes": [
                "This is not a count of Chinese-run businesses.",
                "It only counts explicit textual use of Chinese and will miss names without that marker.",
            ],
        },
        "missing-friends": {
            "title": "Missing Friends, Enquiry Agents, And Detectives",
            "description": "Records whose name, trade, or address mentions missing friends, enquiry/inquiry agents, detectives, or tracing agents.",
            "filter": is_missing_friends,
            "universe_filter": lambda record: True,
            "universe_description": "all practical records",
            "notes": [
                "This is a keyword slice of a small and ambiguous trade world.",
                "It may include general inquiry/detective businesses that did not literally advertise missing friends work.",
                "The spelling `enquiry` and `inquiry` are both matched.",
            ],
        },
    }


def run_weird_trades(all_records: List[Dict[str, Any]], output_dir: Path) -> None:
    rows = weird_trade_rows(all_records)
    destination = output_dir / "weird-trades"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "records.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf8")
    lines = [
        "# Weird Trade Labels",
        "",
        "A ranked list of rare, long, or unusually specific trade labels. This is a prompt for inspection, not a definitive weirdness measure.",
        "",
        "| Rank | Trade | Count | Score |",
        "| ---: | --- | ---: | ---: |",
    ]
    for index, row in enumerate(rows[:50], start=1):
        lines.append(f"| {index} | {row['trade']} | {row['count']} | {row['score']} |")
    lines.extend(["", "## Examples", ""])
    for row in rows[:20]:
        lines.append(f"### {row['trade']} (`{row['count']}` records)")
        for example in row["examples"]:
            lines.append(
                f"- {example.get('year')} | {example.get('business_name')} | {example.get('address')}"
            )
        lines.append("")
    (destination / "summary.md").write_text("\n".join(lines), encoding="utf8")
    print(f"Wrote weird-trades: {len(rows):,} ranked labels to {destination}")


def run_chinese_surname_candidates(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "chinese-surname-candidates"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    by_year = collections.defaultdict(collections.Counter)
    by_category_trade = collections.defaultdict(collections.Counter)
    by_category_locality = collections.defaultdict(collections.Counter)
    by_token = collections.Counter()
    examples = collections.defaultdict(list)

    for record in sorted(all_records, key=lambda item: (item.get("year") or 0, item.get("business_name") or "")):
        category, hits = chinese_candidate_category(record)
        if not category:
            continue
        year = record.get("year")
        row = {
            **compact_record(record),
            "candidate_category": category,
            "surname_hits": hits,
        }
        rows.append(row)
        if year is not None:
            by_year[year][category] += 1
        by_category_trade[category][record.get("business_type") or "(blank)"] += 1
        by_category_locality[category][record.get("adopted_locality") or "(blank)"] += 1
        for hit in hits:
            by_token[hit] += 1
        if len(examples[category]) < 30:
            examples[category].append(row)

    categories = [
        "explicit_chinese_and_surname",
        "explicit_chinese_text",
        "surname_candidate_review",
        "surname_collision_prone",
    ]
    payload = {
        "source": CHINESE_CANTONESE_SURNAME_SOURCE,
        "surname_token_count": len(CHINESE_CANTONESE_SURNAME_TOKENS),
        "collision_token_count": len(CHINESE_SURNAME_COLLISION_TOKENS),
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "categories": categories,
        "timeline": {
            str(year): {category: by_year[year][category] for category in categories}
            for year in sorted(by_year)
        },
        "top_tokens": [{"token": token, "count": count} for token, count in by_token.most_common(80)],
        "top_trades_by_category": {
            category: [{"trade": trade, "count": count} for trade, count in by_category_trade[category].most_common(20)]
            for category in categories
        },
        "top_localities_by_category": {
            category: [
                {"locality": locality, "count": count}
                for locality, count in by_category_locality[category].most_common(20)
            ]
            for category in categories
        },
        "examples": dict(examples),
        "records": rows[:max_records],
    }
    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Chinese Surname Candidate Expansion",
        "",
        "Exploratory expansion of Chinese-proprietor visibility using explicit `Chinese` text plus Cantonese surname romanisation candidates.",
        "",
        f"- Surname source: {CHINESE_CANTONESE_SURNAME_SOURCE}",
        f"- Cantonese surname tokens: `{len(CHINESE_CANTONESE_SURNAME_TOKENS)}`",
        f"- Matched records: `{len(rows)}`",
        "",
        "This is not an ethnicity classifier. It expands the field for inspection and includes collision-prone names.",
        "",
        "## Candidate Categories",
        "",
        "- `explicit_chinese_and_surname`: explicit Chinese text plus a Cantonese surname token.",
        "- `explicit_chinese_text`: explicit Chinese text, with no surname token match.",
        "- `surname_candidate_review`: surname token match excluding known high-collision tokens.",
        "- `surname_collision_prone`: surname token match using a high-collision token such as Lee, Young, Law, Sun, Ma, Ho, Ng, or Shaw.",
        "",
        "## Timeline",
        "",
        "| Year | Explicit + surname | Explicit text only | Surname candidates | Collision-prone |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        lines.append(
            f"| {year} | {by_year[year]['explicit_chinese_and_surname']} | "
            f"{by_year[year]['explicit_chinese_text']} | {by_year[year]['surname_candidate_review']} | "
            f"{by_year[year]['surname_collision_prone']} |"
        )

    lines.extend(["", "## Top Review Tokens", "", "| Token | Count |", "| --- | ---: |"])
    for token, count in by_token.most_common(30):
        lines.append(f"| {token} | {count} |")

    for category in categories:
        lines.extend(["", f"## {category}", ""])
        lines.extend(["### Top Trades", "", "| Trade | Count |", "| --- | ---: |"])
        for trade, count in by_category_trade[category].most_common(12):
            lines.append(f"| {trade} | {count} |")
        lines.extend(["", "### Top Localities", "", "| Locality | Count |", "| --- | ---: |"])
        for locality, count in by_category_locality[category].most_common(12):
            lines.append(f"| {locality} | {count} |")
        lines.extend(["", "### Examples", ""])
        for row in examples.get(category, [])[:15]:
            lines.append(
                f"- {row.get('year')} | {', '.join(row.get('surname_hits') or []) or '-'} | "
                f"{row.get('business_name')} | {row.get('business_type')} | {row.get('address')}"
            )

    lines.extend(
        [
            "",
            "## Caveats",
            "",
            "- The surname list is not Australian-specific and does not capture all Chinese Australian naming forms.",
            "- Romanised Chinese surnames collide with English, Irish, Scottish, Jewish, Vietnamese, Korean, and other names.",
            "- Short tokens and compressed initials in later Sands listings create false positives.",
            "- Treat this as a discovery list for manual verification against the directory image and other sources.",
        ]
    )
    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote chinese-surname-candidates: {len(rows):,} candidates to {destination}")


def run_women_followup(all_records: List[Dict[str, Any]], output_dir: Path) -> None:
    destination = output_dir / "women-followup"
    destination.mkdir(parents=True, exist_ok=True)

    by_year = collections.defaultdict(list)
    by_year_trade = collections.defaultdict(collections.Counter)
    all_by_year_trade = collections.defaultdict(collections.Counter)
    title_by_year = collections.defaultdict(collections.Counter)
    company_by_year = collections.Counter()
    company_by_year_trade = collections.defaultdict(collections.Counter)
    women_records = []

    for record in all_records:
        year = record.get("year")
        if year is None:
            continue
        trade = record.get("business_type") or "(blank)"
        all_by_year_trade[year][trade] += 1
        if has_company_signal(record):
            company_by_year[year] += 1
            company_by_year_trade[year][trade] += 1
        title = women_title(record)
        if title:
            by_year[year].append(record)
            by_year_trade[year][trade] += 1
            title_by_year[year][title] += 1
            women_records.append(record)

    totals_by_year = collections.Counter(record.get("year") for record in all_records if record.get("year") is not None)
    all_trades_total = collections.Counter(record.get("business_type") or "(blank)" for record in all_records)
    women_trades_total = collections.Counter(record.get("business_type") or "(blank)" for record in women_records)

    focus_trades = [trade for trade, _ in women_trades_total.most_common(15)]
    trade_share_rows = []
    for trade in focus_trades:
        row = {"trade": trade, "total": all_trades_total[trade], "women_signal_total": women_trades_total[trade]}
        for year in sorted(totals_by_year):
            total = all_by_year_trade[year][trade]
            women_count = by_year_trade[year][trade]
            company_count = company_by_year_trade[year][trade]
            row[str(year)] = {
                "total": total,
                "women_signal": women_count,
                "women_signal_share": women_count / total if total else 0.0,
                "company_signal": company_count,
                "company_signal_share": company_count / total if total else 0.0,
            }
        trade_share_rows.append(row)

    payload = {
        "matched_count": len(women_records),
        "years": {
            str(year): {
                "total_records": totals_by_year[year],
                "women_signal": len(by_year[year]),
                "women_signal_share": len(by_year[year]) / totals_by_year[year],
                "company_signal": company_by_year[year],
                "company_signal_share": company_by_year[year] / totals_by_year[year],
                "titles": dict(title_by_year[year]),
                "top_women_trades": [
                    {"trade": trade, "count": count}
                    for trade, count in by_year_trade[year].most_common(12)
                ],
            }
            for year in sorted(totals_by_year)
        },
        "focus_trades": trade_share_rows,
    }
    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Women Signals Follow-Up",
        "",
        "This report decomposes the explicit `Mrs`/`Miss`/`Misses`/`Madame`/`Mme` signal by year, trade, and company-style naming.",
        "",
        "It is not a count of women-run businesses. It measures a visible naming convention in the directory records.",
        "",
        "## Overall Trend",
        "",
        "| Year | Total records | Women signal | Women share | Company signal | Company share |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(totals_by_year):
        year_payload = payload["years"][str(year)]
        lines.append(
            f"| {year} | {year_payload['total_records']} | {year_payload['women_signal']} | "
            f"{percentage(year_payload['women_signal_share'])} | {year_payload['company_signal']} | "
            f"{percentage(year_payload['company_signal_share'])} |"
        )

    lines.extend(["", "## Title Markers", "", "| Year | Mrs | Miss | Misses | Madame | Mme |", "| --- | ---: | ---: | ---: | ---: | ---: |"])
    for year in sorted(totals_by_year):
        titles = title_by_year[year]
        lines.append(
            f"| {year} | {titles['Mrs']} | {titles['Miss']} | {titles['Misses']} | "
            f"{titles['Madame']} | {titles['Mme']} |"
        )

    lines.extend(["", "## Top Women-Marked Trades By Year", ""])
    for year in sorted(totals_by_year):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Trade | Women signal count |")
        lines.append("| --- | ---: |")
        for trade, count in by_year_trade[year].most_common(12):
            lines.append(f"| {trade} | {count} |")
        lines.append("")

    lines.extend(
        [
            "",
            "## Within-Trade Women-Signal Share",
            "",
            "Top women-marked trades across the corpus, with women-signal share inside each trade/year.",
            "",
        ]
    )
    for trade in focus_trades:
        lines.append(f"### {trade}")
        lines.append("")
        lines.append("| Year | Trade records | Women signal | Women share | Company signal | Company share |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
        for year in sorted(totals_by_year):
            item = next(row for row in trade_share_rows if row["trade"] == trade)[str(year)]
            if item["total"] == 0:
                continue
            lines.append(
                f"| {year} | {item['total']} | {item['women_signal']} | "
                f"{percentage(item['women_signal_share'])} | {item['company_signal']} | "
                f"{percentage(item['company_signal_share'])} |"
            )
        lines.append("")

    lines.extend(["", "## Example Records", ""])
    for record in sorted(women_records, key=lambda item: (item.get("year") or 0, item.get("business_type") or "", item.get("business_name") or ""))[:80]:
        lines.append(
            f"- {record.get('year')} | {women_title(record)} | {record.get('business_name')} | "
            f"{record.get('business_type')} | {record.get('address')}"
        )

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote women-followup: {len(women_records):,} matched records to {destination}")


def run_women_ssa_inference(all_records: List[Dict[str, Any]], output_dir: Path, names_zip: Path) -> None:
    destination = output_dir / "women-ssa-inference"
    destination.mkdir(parents=True, exist_ok=True)
    name_index, source_note = load_name_gender_index(names_zip)

    rows = []
    by_year = collections.defaultdict(collections.Counter)
    by_year_trade = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    examples = collections.defaultdict(list)

    for record in all_records:
        year = record.get("year")
        if year is None:
            continue
        title = women_title(record)
        if title:
            category = "explicit_woman_title"
            confidence = 1.0
            given_name = None
        else:
            given_name, extraction_status = extract_given_name(record)
            category, confidence = classify_given_name(given_name, extraction_status, name_index)

        trade = record.get("business_type") or "(blank)"
        by_year[year][category] += 1
        by_year_trade[year][trade][category] += 1
        if len(examples[category]) < 25:
            examples[category].append(
                {
                    **compact_record(record),
                    "given_name": given_name,
                    "category": category,
                    "confidence": confidence,
                }
            )
        rows.append(
            {
                **compact_record(record),
                "given_name": given_name,
                "category": category,
                "confidence": confidence,
            }
        )

    categories = [
        "explicit_woman_title",
        "likely_woman_given_name",
        "likely_man_given_name",
        "ambiguous_given_name",
        "initial_only",
        "company_or_nonperson",
        "unknown_given_name",
        "unknown",
    ]
    totals_by_year = collections.Counter(record.get("year") for record in all_records if record.get("year") is not None)
    likely_women_categories = {"explicit_woman_title", "likely_woman_given_name"}

    focus_trades = [
        trade
        for trade, _ in collections.Counter(
            row["business_type"] or "(blank)"
            for row in rows
            if row["category"] in likely_women_categories
        ).most_common(20)
    ]

    payload = {
        "name_source": source_note,
        "categories": categories,
        "years": {
            str(year): {
                "total_records": totals_by_year[year],
                **{category: by_year[year][category] for category in categories},
                "likely_women_total": sum(by_year[year][category] for category in likely_women_categories),
                "likely_women_share": (
                    sum(by_year[year][category] for category in likely_women_categories) / totals_by_year[year]
                    if totals_by_year[year]
                    else 0.0
                ),
            }
            for year in sorted(totals_by_year)
        },
        "focus_trades": {},
        "examples": dict(examples),
    }

    for trade in focus_trades:
        payload["focus_trades"][trade] = {}
        for year in sorted(totals_by_year):
            total = sum(by_year_trade[year][trade].values())
            if not total:
                continue
            likely_women_total = sum(by_year_trade[year][trade][category] for category in likely_women_categories)
            payload["focus_trades"][trade][str(year)] = {
                "total": total,
                **{category: by_year_trade[year][trade][category] for category in categories},
                "likely_women_total": likely_women_total,
                "likely_women_share": likely_women_total / total,
            }

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Women SSA Given-Name Inference",
        "",
        "A less conservative pass that combines explicit women title markers with likely gender inferred from proprietor given names.",
        "",
        f"- Name source: {source_note}",
        "",
        "This is probabilistic. It is not a definitive count of women-run businesses.",
        "",
        "## Overall Categories By Year",
        "",
        "| Year | Total | Explicit title | Likely woman name | Likely women total | Likely women share | Likely man name | Ambiguous | Initial only | Company/non-person | Unknown name | Unknown |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(totals_by_year):
        item = payload["years"][str(year)]
        lines.append(
            f"| {year} | {item['total_records']} | {item['explicit_woman_title']} | "
            f"{item['likely_woman_given_name']} | {item['likely_women_total']} | "
            f"{percentage(item['likely_women_share'])} | {item['likely_man_given_name']} | "
            f"{item['ambiguous_given_name']} | {item['initial_only']} | {item['company_or_nonperson']} | "
            f"{item['unknown_given_name']} | {item['unknown']} |"
        )

    lines.extend(["", "## Focus Trades", ""])
    for trade in focus_trades:
        lines.append(f"### {trade}")
        lines.append("")
        lines.append("| Year | Total | Explicit title | Likely woman name | Likely women share | Likely man name | Company/non-person | Initial only |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for year in sorted(totals_by_year):
            item = payload["focus_trades"][trade].get(str(year))
            if not item:
                continue
            lines.append(
                f"| {year} | {item['total']} | {item['explicit_woman_title']} | "
                f"{item['likely_woman_given_name']} | {percentage(item['likely_women_share'])} | "
                f"{item['likely_man_given_name']} | {item['company_or_nonperson']} | {item['initial_only']} |"
            )
        lines.append("")

    lines.extend(["", "## Examples By Category", ""])
    for category in categories:
        sample = examples.get(category, [])
        if not sample:
            continue
        lines.append(f"### {category}")
        lines.append("")
        for example in sample[:12]:
            confidence = example.get("confidence")
            confidence_text = f" ({confidence:.2f})" if isinstance(confidence, float) else ""
            lines.append(
                f"- {example.get('year')} | {example.get('given_name') or ''}{confidence_text} | "
                f"{example.get('business_name')} | {example.get('business_type')} | {example.get('address')}"
            )
        lines.append("")

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote women-ssa-inference to {destination}")


def run_women_geography(all_records: List[Dict[str, Any]], output_dir: Path, names_zip: Path) -> None:
    destination = output_dir / "women-geography"
    destination.mkdir(parents=True, exist_ok=True)
    name_index, source_note = load_name_gender_index(names_zip)
    likely_women_categories = {"explicit_woman_title", "likely_woman_given_name"}

    by_year = collections.defaultdict(collections.Counter)
    by_year_locality = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    by_year_street = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    by_year_broad_geo = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    women_records = []

    for record in all_records:
        year = record.get("year")
        if year is None:
            continue
        category, given_name, confidence = infer_name_category(record, name_index)
        locality = record.get("adopted_locality") or "(unknown)"
        street = record.get("adopted_street_locality_label") or "(unknown)"
        broad = broad_geography(record)
        is_likely_woman = category in likely_women_categories

        by_year[year]["total"] += 1
        by_year[year][category] += 1
        by_year[year]["likely_women_total"] += int(is_likely_woman)

        by_year_locality[year][locality]["total"] += 1
        by_year_street[year][street]["total"] += 1
        by_year_broad_geo[year][broad]["total"] += 1
        if is_likely_woman:
            by_year_locality[year][locality]["likely_women_total"] += 1
            by_year_street[year][street]["likely_women_total"] += 1
            by_year_broad_geo[year][broad]["likely_women_total"] += 1
            women_records.append(
                {
                    **compact_record(record),
                    "given_name": given_name,
                    "category": category,
                    "confidence": confidence,
                    "broad_geography": broad,
                }
            )

    def ranked_rows(counter_map: Dict[str, collections.Counter], min_total: int = 0, limit: int = 15) -> List[Dict[str, Any]]:
        rows = []
        for value, counter in counter_map.items():
            total = counter["total"]
            women_total = counter["likely_women_total"]
            if total < min_total or women_total == 0:
                continue
            rows.append(
                {
                    "value": value,
                    "total": total,
                    "likely_women_total": women_total,
                    "likely_women_share": women_total / total if total else 0.0,
                }
            )
        return sorted(rows, key=lambda row: (-row["likely_women_total"], -row["likely_women_share"], row["value"]))[:limit]

    payload = {
        "name_source": source_note,
        "years": {},
        "broad_geography_by_year": {},
        "top_localities_by_year": {},
        "top_streets_by_year": {},
    }
    for year in sorted(by_year):
        total = by_year[year]["total"]
        women_total = by_year[year]["likely_women_total"]
        payload["years"][str(year)] = {
            "total": total,
            "likely_women_total": women_total,
            "likely_women_share": women_total / total if total else 0.0,
        }
        payload["broad_geography_by_year"][str(year)] = [
            {
                "value": value,
                "total": counter["total"],
                "likely_women_total": counter["likely_women_total"],
                "likely_women_share": counter["likely_women_total"] / counter["total"] if counter["total"] else 0.0,
            }
            for value, counter in sorted(by_year_broad_geo[year].items())
        ]
        payload["top_localities_by_year"][str(year)] = ranked_rows(by_year_locality[year], min_total=20)
        payload["top_streets_by_year"][str(year)] = ranked_rows(by_year_street[year], min_total=20)

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(women_records, ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Women-Run Business Geography",
        "",
        "Exploratory geography of likely women-run or women-named Sands records, using explicit women titles plus SSA-backed given-name inference.",
        "",
        f"- Name source: {source_note}",
        "",
        "This is a naming-signal geography, not a definitive ownership map.",
        "",
        "## Overall",
        "",
        "| Year | Total records | Likely women | Likely women share |",
        "| --- | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        item = payload["years"][str(year)]
        lines.append(
            f"| {year} | {item['total']} | {item['likely_women_total']} | "
            f"{percentage(item['likely_women_share'])} |"
        )

    lines.extend(["", "## Broad Geography", ""])
    for year in sorted(by_year):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Area | Total records | Likely women | Likely women share |")
        lines.append("| --- | ---: | ---: | ---: |")
        for item in payload["broad_geography_by_year"][str(year)]:
            lines.append(
                f"| {item['value']} | {item['total']} | {item['likely_women_total']} | "
                f"{percentage(item['likely_women_share'])} |"
            )
        lines.append("")

    lines.extend(["", "## Top Localities By Likely Women Count", ""])
    for year in sorted(by_year):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Locality | Total records | Likely women | Likely women share |")
        lines.append("| --- | ---: | ---: | ---: |")
        for item in payload["top_localities_by_year"][str(year)][:12]:
            lines.append(
                f"| {item['value']} | {item['total']} | {item['likely_women_total']} | "
                f"{percentage(item['likely_women_share'])} |"
            )
        lines.append("")

    lines.extend(["", "## Top Street Localities By Likely Women Count", ""])
    for year in sorted(by_year):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Street/locality | Total records | Likely women | Likely women share |")
        lines.append("| --- | ---: | ---: | ---: |")
        for item in payload["top_streets_by_year"][str(year)][:12]:
            lines.append(
                f"| {item['value']} | {item['total']} | {item['likely_women_total']} | "
                f"{percentage(item['likely_women_share'])} |"
            )
        lines.append("")

    lines.extend(["", "## Caveats", ""])
    lines.extend(
        [
            "- Locality assignment depends on the geocoded/adopted locality fields.",
            "- The broad geography buckets are rough labels, not historical municipal boundaries.",
            "- Later directory styles use more initials, institutions, and company names, so women may be undercounted.",
            "- High women share in a locality can reflect trade mix as much as ownership patterns.",
        ]
    )

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote women-geography: {len(women_records):,} likely women records to {destination}")


def run_noxious_cbd(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "noxious-cbd"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    for record in all_records:
        row = noxious_row(record)
        if row:
            rows.append(row)
    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("zone") or "",
            item.get("adopted_street_label") or "",
            item.get("adopted_street_no") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    core_rows = [row for row in rows if row["zone"] == "cbd_core"]
    fringe_rows = [row for row in rows if row["zone"] == "near_cbd_fringe"]
    late_core_rows = [row for row in core_rows if (row.get("year") or 0) >= 1945]

    def is_late_survivor(row: Dict[str, Any]) -> bool:
        categories = set(row.get("categories") or [])
        trade = lower_text(row.get("business_type"))
        if row["site_confidence"] == "likely_physical_site":
            return True
        if categories & {"meat_livestock", "animal_products", "noxious_processing", "fuel_yards", "transport_yards"}:
            return not re.search(r"\binsurance\b|\bfoods?\s*&\s*medicines?\b", trade)
        if categories == {"heavy_workshop"} and re.search(
            r"\bboiler\b|\bbrass\b|\belectroplater\b|\bfounders?\b|\bfoundry\b|\bsheet metal\b",
            trade,
        ):
            return True
        return False

    late_survivors = [
        row
        for row in late_core_rows
        if is_late_survivor(row)
    ]

    def count_by_year(items: List[Dict[str, Any]]) -> collections.Counter:
        return collections.Counter(row.get("year") for row in items if row.get("year") is not None)

    def category_counts_by_year(items: List[Dict[str, Any]]) -> Dict[int, collections.Counter]:
        grouped: Dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
        for row in items:
            year = row.get("year")
            if year is None:
                continue
            for category in row["categories"]:
                grouped[year][category] += 1
        return grouped

    def confidence_counts_by_year(items: List[Dict[str, Any]]) -> Dict[int, collections.Counter]:
        grouped: Dict[int, collections.Counter] = collections.defaultdict(collections.Counter)
        for row in items:
            year = row.get("year")
            if year is not None:
                grouped[year][row["site_confidence"]] += 1
        return grouped

    def top_counter(items: List[Dict[str, Any]], field: str, limit: int = 15) -> List[Dict[str, Any]]:
        return [
            {"value": value, "count": count}
            for value, count in collections.Counter(row.get(field) or "(blank)" for row in items).most_common(limit)
        ]

    def rows_for_json(items: List[Dict[str, Any]], limit: Optional[int] = None) -> List[Dict[str, Any]]:
        selected = items if limit is None else items[:limit]
        return selected

    core_timeline = count_by_year(core_rows)
    fringe_timeline = count_by_year(fringe_rows)
    core_categories = category_counts_by_year(core_rows)
    core_confidence = confidence_counts_by_year(core_rows)

    payload = {
        "scope": {
            "cbd_core": "Records whose adopted locality is Melbourne.",
            "near_cbd_fringe": "Records whose adopted locality is Carlton, East Melbourne, North Melbourne, South Melbourne, or West Melbourne.",
            "note": "The summary focuses on cbd_core; fringe records are exported for comparison.",
        },
        "matched_count": len(rows),
        "cbd_core_count": len(core_rows),
        "near_cbd_fringe_count": len(fringe_rows),
        "exported_count": min(len(rows), max_records),
        "core_timeline": dict(sorted(core_timeline.items())),
        "fringe_timeline": dict(sorted(fringe_timeline.items())),
        "core_categories_by_year": {
            str(year): dict(core_categories[year])
            for year in sorted(core_categories)
        },
        "core_site_confidence_by_year": {
            str(year): dict(core_confidence[year])
            for year in sorted(core_confidence)
        },
        "top_core_trades": top_counter(core_rows, "business_type", 30),
        "top_core_streets": top_counter(core_rows, "adopted_street_label", 30),
        "top_late_core_trades": top_counter(late_core_rows, "business_type", 30),
        "top_late_core_streets": top_counter(late_core_rows, "adopted_street_label", 30),
        "late_survivors": rows_for_json(late_survivors, 250),
        "records": rows_for_json(rows, max_records),
    }
    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "late-survivors.json").write_text(json.dumps(late_survivors, ensure_ascii=False, indent=2), encoding="utf8")

    csv_fields = [
        "year",
        "zone",
        "site_confidence",
        "primary_category",
        "categories",
        "business_name",
        "business_type",
        "address",
        "adopted_street_name",
        "adopted_street_type",
        "adopted_street_label",
        "adopted_street_locality_label",
        "adopted_locality",
        "latitude",
        "longitude",
        "slv_url",
    ]
    with (destination / "late-survivors.csv").open("w", encoding="utf8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields)
        writer.writeheader()
        for row in late_survivors:
            writer.writerow({field: ", ".join(row[field]) if field == "categories" else row.get(field) for field in csv_fields})

    lines = [
        "# Noxious, Heavy, And Livestock-Adjacent CBD Records",
        "",
        "Exploratory report on how long animal, fuel, chemical, workshop, and heavy trade listings remain visible in and near the CBD.",
        "",
        "## Scope",
        "",
        "- `cbd_core`: adopted locality is `Melbourne`.",
        "- `near_cbd_fringe`: adopted locality is `Carlton`, `East Melbourne`, `North Melbourne`, `South Melbourne`, or `West Melbourne`.",
        "- The main tables below focus on `cbd_core`; fringe records are exported for comparison.",
        "",
        "## Classification",
        "",
        "- Categories: `meat_livestock`, `animal_products`, `noxious_processing`, `heavy_workshop`, `fuel_yards`, `transport_yards`.",
        "- Site confidence: `likely_physical_site`, `maybe_physical`, or `likely_office_or_broker`.",
        "- Confidence is based on wording in the trade label. It is a triage aid, not proof of what occurred at the address.",
        "",
        "## CBD Core Timeline",
        "",
        "| Year | Core records | Likely physical | Maybe physical | Office/broker | Fringe comparison |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(set(core_timeline) | set(fringe_timeline)):
        confidence = core_confidence[year]
        lines.append(
            f"| {year} | {core_timeline[year]} | {confidence['likely_physical_site']} | "
            f"{confidence['maybe_physical']} | {confidence['likely_office_or_broker']} | {fringe_timeline[year]} |"
        )

    lines.extend(["", "## CBD Core Categories By Year", ""])
    category_order = [
        "meat_livestock",
        "animal_products",
        "noxious_processing",
        "heavy_workshop",
        "fuel_yards",
        "transport_yards",
    ]
    lines.append("| Year | Meat/livestock | Animal products | Noxious processing | Heavy workshop | Fuel/yards | Transport/yards |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for year in sorted(core_categories):
        counter = core_categories[year]
        lines.append(
            f"| {year} | {counter['meat_livestock']} | {counter['animal_products']} | "
            f"{counter['noxious_processing']} | {counter['heavy_workshop']} | "
            f"{counter['fuel_yards']} | {counter['transport_yards']} |"
        )

    lines.extend(["", "## Top CBD Core Trades", "", "| Trade | Count |", "| --- | ---: |"])
    for item in payload["top_core_trades"][:20]:
        lines.append(f"| {item['value']} | {item['count']} |")

    lines.extend(["", "## Top CBD Core Streets", "", "| Street | Count |", "| --- | ---: |"])
    for item in payload["top_core_streets"][:20]:
        lines.append(f"| {item['value']} | {item['count']} |")

    lines.extend(["", "## Top Late CBD Core Trades, 1945-1974", "", "| Trade | Count |", "| --- | ---: |"])
    for item in payload["top_late_core_trades"][:20]:
        lines.append(f"| {item['value']} | {item['count']} |")

    lines.extend(["", "## Late Survivors For Manual Review", ""])
    for row in late_survivors[:80]:
        lines.append(
            f"- {row.get('year')} | {row.get('site_confidence')} | {', '.join(row.get('categories') or [])} | "
            f"{row.get('business_name')} | {row.get('business_type')} | {row.get('address')}"
        )

    lines.extend(
        [
            "",
            "## Caveats",
            "",
            "- This is a keyword classification of Sands trade labels, not an environmental or land-use survey.",
            "- A city listing may be a shop, yard, workshop, office, agency, broker, warehouse, depot, or administrative address.",
            "- `Manufacturer` and `chemical manufacturer` labels are especially ambiguous in later directories.",
            "- Meat and animal-product listings do not necessarily imply live animals at the address.",
            "- The adopted locality boundary is a practical proxy for the CBD core and should be checked against historical municipal boundaries for publication.",
        ]
    )

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote noxious-cbd: {len(core_rows):,} CBD core records and {len(fringe_rows):,} fringe records to {destination}")


def run_rag_trade(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "rag-trade"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    for record in all_records:
        row = rag_trade_row(record)
        if row:
            rows.append(row)
    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("adopted_locality") or "",
            item.get("adopted_street_label") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    by_year = collections.defaultdict(collections.Counter)
    by_year_category = collections.defaultdict(collections.Counter)
    by_year_geo = collections.defaultdict(collections.Counter)
    by_year_street = collections.defaultdict(collections.Counter)
    by_year_locality = collections.defaultdict(collections.Counter)

    for row in rows:
        year = row.get("year")
        if year is None:
            continue
        by_year[year]["total"] += 1
        by_year[year]["factory_or_maker"] += int(row["is_factory_or_maker"])
        by_year[year]["dealer_or_wholesale"] += int(row["is_dealer_or_wholesale"])
        by_year[year]["flinders_lane"] += int(row["is_flinders_lane"])
        by_year_geo[year][row["geography"]] += 1
        by_year_street[year][row.get("adopted_street_locality_label") or "(blank)"] += 1
        by_year_locality[year][row.get("adopted_locality") or "(blank)"] += 1
        for category in row["categories"]:
            by_year_category[year][category] += 1

    def ranked(counter: collections.Counter, limit: int = 15) -> List[Dict[str, Any]]:
        return [{"value": value, "count": count} for value, count in counter.most_common(limit)]

    late_rows = [row for row in rows if (row.get("year") or 0) >= 1945]
    factory_rows = [row for row in rows if row["is_factory_or_maker"]]
    dealer_rows = [row for row in rows if row["is_dealer_or_wholesale"]]
    flinders_lane_rows = [row for row in rows if row["is_flinders_lane"]]
    late_suburban_rows = [
        row
        for row in late_rows
        if row["geography"] in {"inner suburbs", "outer/suburban/regional"}
    ]

    payload = {
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "timeline": {
            str(year): {
                "total": by_year[year]["total"],
                "factory_or_maker": by_year[year]["factory_or_maker"],
                "dealer_or_wholesale": by_year[year]["dealer_or_wholesale"],
                "flinders_lane": by_year[year]["flinders_lane"],
                "flinders_lane_share": by_year[year]["flinders_lane"] / by_year[year]["total"] if by_year[year]["total"] else 0.0,
            }
            for year in sorted(by_year)
        },
        "categories_by_year": {
            str(year): dict(by_year_category[year])
            for year in sorted(by_year_category)
        },
        "geography_by_year": {
            str(year): dict(by_year_geo[year])
            for year in sorted(by_year_geo)
        },
        "top_streets_by_year": {
            str(year): ranked(by_year_street[year], 15)
            for year in sorted(by_year_street)
        },
        "top_localities_by_year": {
            str(year): ranked(by_year_locality[year], 15)
            for year in sorted(by_year_locality)
        },
        "top_late_suburban_localities": ranked(collections.Counter(row.get("adopted_locality") or "(blank)" for row in late_suburban_rows), 30),
        "top_late_suburban_street_localities": ranked(collections.Counter(row.get("adopted_street_locality_label") or "(blank)" for row in late_suburban_rows), 30),
        "top_trades": ranked(collections.Counter(row.get("business_type") or "(blank)" for row in rows), 40),
        "top_flinders_lane_trades": ranked(collections.Counter(row.get("business_type") or "(blank)" for row in flinders_lane_rows), 30),
        "top_factory_trades": ranked(collections.Counter(row.get("business_type") or "(blank)" for row in factory_rows), 30),
        "records": rows[:max_records],
    }

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "flinders-lane.json").write_text(json.dumps(flinders_lane_rows, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "factories-makers.json").write_text(json.dumps(factory_rows, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "late-suburban.json").write_text(json.dumps(late_suburban_rows, ensure_ascii=False, indent=2), encoding="utf8")

    csv_fields = [
        "year",
        "geography",
        "primary_category",
        "categories",
        "is_factory_or_maker",
        "is_dealer_or_wholesale",
        "is_flinders_lane",
        "business_name",
        "business_type",
        "address",
        "adopted_street_name",
        "adopted_street_type",
        "adopted_street_label",
        "adopted_street_locality_label",
        "adopted_locality",
        "latitude",
        "longitude",
        "slv_url",
    ]
    with (destination / "late-suburban.csv").open("w", encoding="utf8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=csv_fields)
        writer.writeheader()
        for row in late_suburban_rows:
            writer.writerow({field: ", ".join(row[field]) if field == "categories" else row.get(field) for field in csv_fields})

    lines = [
        "# Rag Trade, Textile, And Fashion Records",
        "",
        "Exploratory report on Sands records for dressmaking, tailoring, drapery, soft goods, clothing/textile manufacture, wholesalers/dealers, millinery, hosiery, footwear, fur/leather apparel, yarn/knitting, and raw-textile commerce.",
        "",
        "Raw wool and wool-broker records are tagged separately as `raw_textiles` so pastoral commerce does not disappear inside the fashion story.",
        "",
        "## Timeline",
        "",
        "| Year | Records | Factory/maker | Dealer/wholesale | Flinders Lane | Flinders Lane share |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        total = by_year[year]["total"]
        flinders = by_year[year]["flinders_lane"]
        lines.append(
            f"| {year} | {total} | {by_year[year]['factory_or_maker']} | "
            f"{by_year[year]['dealer_or_wholesale']} | {flinders} | {percentage(flinders / total if total else 0.0)} |"
        )

    category_order = list(RAG_TRADE_CATEGORY_PATTERNS.keys())
    lines.extend(["", "## Categories By Year", ""])
    lines.append("| Year | " + " | ".join(category_order) + " |")
    lines.append("| --- | " + " | ".join("---:" for _ in category_order) + " |")
    for year in sorted(by_year_category):
        counter = by_year_category[year]
        lines.append("| " + str(year) + " | " + " | ".join(str(counter[category]) for category in category_order) + " |")

    lines.extend(["", "## Broad Geography By Year", ""])
    for year in sorted(by_year_geo):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Area | Count | Share |")
        lines.append("| --- | ---: | ---: |")
        total = by_year[year]["total"]
        for value, count in by_year_geo[year].most_common():
            lines.append(f"| {value} | {count} | {percentage(count / total if total else 0.0)} |")
        lines.append("")

    lines.extend(["", "## Top Street Localities By Year", ""])
    for year in sorted(by_year_street):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Street/locality | Count |")
        lines.append("| --- | ---: |")
        for item in ranked(by_year_street[year], 12):
            lines.append(f"| {item['value']} | {item['count']} |")
        lines.append("")

    lines.extend(["", "## Top Localities By Year", ""])
    for year in sorted(by_year_locality):
        lines.append(f"### {year}")
        lines.append("")
        lines.append("| Locality | Count |")
        lines.append("| --- | ---: |")
        for item in ranked(by_year_locality[year], 12):
            lines.append(f"| {item['value']} | {item['count']} |")
        lines.append("")

    lines.extend(["", "## Flinders Lane Trades", "", "| Trade | Count |", "| --- | ---: |"])
    for item in payload["top_flinders_lane_trades"][:25]:
        lines.append(f"| {item['value']} | {item['count']} |")

    lines.extend(["", "## Late Suburban Corridors, 1945-1974", "", "### Localities", "", "| Locality | Count |", "| --- | ---: |"])
    for item in payload["top_late_suburban_localities"][:20]:
        lines.append(f"| {item['value']} | {item['count']} |")
    lines.extend(["", "### Street Localities", "", "| Street/locality | Count |", "| --- | ---: |"])
    for item in payload["top_late_suburban_street_localities"][:20]:
        lines.append(f"| {item['value']} | {item['count']} |")

    lines.extend(["", "## Example Late Suburban Records", ""])
    for row in late_suburban_rows[:80]:
        lines.append(
            f"- {row.get('year')} | {row.get('adopted_locality')} | {', '.join(row.get('categories') or [])} | "
            f"{row.get('business_name')} | {row.get('business_type')} | {row.get('address')}"
        )

    lines.extend(
        [
            "",
            "## Caveats",
            "",
            "- This is a keyword classification of Sands trade labels, not a complete industry census.",
            "- Retail, wholesale, manufacturing, and raw-material commerce are deliberately kept visible as overlapping categories.",
            "- `raw_textiles` includes wool-broker and wool-merchant records, which may represent pastoral commodity commerce more than fashion production.",
            "- Street tables use a canonical label combining adopted street name and type; Flinders Lane also uses address-text detection as a fallback.",
            "- Migrant corridors cannot be inferred directly from this report; suburban movement is a geography of trade listings, not a demographic attribution.",
        ]
    )

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote rag-trade: {len(rows):,} records to {destination}")


def run_cbd_street_hierarchy(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "cbd-street-hierarchy"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    hierarchy_order = ["major_street", "little_street", "lane_place_court", "other_cbd_street"]
    for record in all_records:
        hierarchy = cbd_street_hierarchy(record)
        if not hierarchy:
            continue
        categories = {
            "rag_trade": is_rag_trade(record),
            "noxious_heavy_livestock": is_noxious_like(record),
            "medical": is_medical_like(record),
            "women_signal": has_women_signal(record),
            "chinese_signal": bool(chinese_candidate_category(record)[0]),
            "company_signal": has_company_signal(record),
        }
        rows.append(
            {
                **compact_record(record),
                "slv_url": record.get("slv_url"),
                "street_hierarchy": hierarchy,
                **categories,
            }
        )

    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("street_hierarchy") or "",
            item.get("adopted_street_label") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    by_year = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    by_hierarchy = collections.defaultdict(collections.Counter)
    by_hierarchy_trade = collections.defaultdict(collections.Counter)
    by_hierarchy_street = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    category_keys = [
        "rag_trade",
        "noxious_heavy_livestock",
        "medical",
        "women_signal",
        "chinese_signal",
        "company_signal",
    ]

    for row in rows:
        year = row.get("year")
        hierarchy = row["street_hierarchy"]
        if year is None:
            continue
        by_year[year][hierarchy]["total"] += 1
        by_hierarchy[hierarchy]["total"] += 1
        by_hierarchy_trade[hierarchy][row.get("business_type") or "(blank)"] += 1
        by_hierarchy_street[hierarchy][row.get("adopted_street_label") or "(blank)"] += 1
        for key in category_keys:
            by_year[year][hierarchy][key] += int(bool(row[key]))
            by_hierarchy[hierarchy][key] += int(bool(row[key]))
        if len(examples[hierarchy]) < 80:
            examples[hierarchy].append(row)

    pair_defs = {
        "Bourke / Little Bourke": ("Bourke Street", "Little Bourke Street"),
        "Collins / Little Collins": ("Collins Street", "Little Collins Street"),
        "Lonsdale / Little Lonsdale": ("Lonsdale Street", "Little Lonsdale Street"),
        "Latrobe / Little Latrobe": ("Latrobe Street", "Little Latrobe Street"),
        "Flinders Street / Flinders Lane": ("Flinders Street", "Flinders Lane"),
    }
    pair_rows = {}
    for pair_name, streets in pair_defs.items():
        pair_rows[pair_name] = {}
        for street in streets:
            street_rows = [row for row in rows if row.get("adopted_street_label") == street]
            pair_rows[pair_name][street] = {
                "total": len(street_rows),
                "timeline": dict(sorted(collections.Counter(row.get("year") for row in street_rows if row.get("year") is not None).items())),
                "top_trades": [
                    {"value": trade, "count": count}
                    for trade, count in collections.Counter(row.get("business_type") or "(blank)" for row in street_rows).most_common(12)
                ],
                **{
                    key: sum(int(bool(row[key])) for row in street_rows)
                    for key in category_keys
                },
            }

    def counter_rows(counter: collections.Counter, limit: int = 20) -> List[Dict[str, Any]]:
        return [{"value": value, "count": count} for value, count in counter.most_common(limit)]

    payload = {
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "hierarchy_order": hierarchy_order,
        "categories": category_keys,
        "by_year": {
            str(year): {
                hierarchy: dict(by_year[year][hierarchy])
                for hierarchy in hierarchy_order
            }
            for year in sorted(by_year)
        },
        "overall": {
            hierarchy: dict(by_hierarchy[hierarchy])
            for hierarchy in hierarchy_order
        },
        "top_trades_by_hierarchy": {
            hierarchy: counter_rows(by_hierarchy_trade[hierarchy], 25)
            for hierarchy in hierarchy_order
        },
        "top_streets_by_hierarchy": {
            hierarchy: counter_rows(by_hierarchy_street[hierarchy], 25)
            for hierarchy in hierarchy_order
        },
        "street_pairs": pair_rows,
        "examples": dict(examples),
        "records": rows[:max_records],
    }
    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# CBD Major Streets, Little Streets, And Lanes",
        "",
        "Exploratory comparison of CBD records by street hierarchy: major grid streets, Little streets, lanes/places/courts, and other CBD streets.",
        "",
        "This asks whether Melbourne's smaller street network carried different kinds of commercial life from the major frontages.",
        "",
        "## Classification",
        "",
        "- `major_street`: Bourke, Collins, Elizabeth, Exhibition, Flinders, King, Latrobe, Lonsdale, Queen, Russell, Spencer, Spring, Swanston, William.",
        "- `little_street`: Little Bourke, Little Collins, Little Lonsdale, Little Latrobe, and Flinders Lane.",
        "- `lane_place_court`: other adopted lanes, places, courts, and squares in Melbourne.",
        "- `other_cbd_street`: remaining Melbourne locality streets.",
        "",
        "## Timeline",
        "",
        "| Year | Major | Little | Lanes/places/courts | Other CBD |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        lines.append(
            f"| {year} | {by_year[year]['major_street']['total']} | {by_year[year]['little_street']['total']} | "
            f"{by_year[year]['lane_place_court']['total']} | {by_year[year]['other_cbd_street']['total']} |"
        )

    lines.extend(["", "## Signal Shares By Year", ""])
    for key in category_keys:
        lines.append(f"### {key}")
        lines.append("")
        lines.append("| Year | Major | Little | Lanes/places/courts | Other CBD |")
        lines.append("| --- | ---: | ---: | ---: | ---: |")
        for year in sorted(by_year):
            values = []
            for hierarchy in hierarchy_order:
                total = by_year[year][hierarchy]["total"]
                values.append(percentage(by_year[year][hierarchy][key] / total if total else 0.0))
            lines.append(f"| {year} | " + " | ".join(values) + " |")
        lines.append("")

    lines.extend(["", "## Major/Little Street Pairs", ""])
    for pair_name, pair_payload in pair_rows.items():
        lines.append(f"### {pair_name}")
        lines.append("")
        lines.append("| Street | Records | Rag trade | Noxious/heavy/livestock | Medical | Women signal | Chinese candidate | Company signal |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for street, item in pair_payload.items():
            total = item["total"]
            lines.append(
                f"| {street} | {total} | {percentage(item['rag_trade'] / total if total else 0.0)} | "
                f"{percentage(item['noxious_heavy_livestock'] / total if total else 0.0)} | "
                f"{percentage(item['medical'] / total if total else 0.0)} | "
                f"{percentage(item['women_signal'] / total if total else 0.0)} | "
                f"{percentage(item['chinese_signal'] / total if total else 0.0)} | "
                f"{percentage(item['company_signal'] / total if total else 0.0)} |"
            )
        lines.append("")
        for street, item in pair_payload.items():
            lines.append(f"Top trades for `{street}`:")
            for trade in item["top_trades"][:8]:
                lines.append(f"- {trade['value']}: {trade['count']}")
            lines.append("")

    lines.extend(["", "## Top Trades By Hierarchy", ""])
    for hierarchy in hierarchy_order:
        lines.append(f"### {hierarchy}")
        lines.append("")
        lines.append("| Trade | Count |")
        lines.append("| --- | ---: |")
        for item in payload["top_trades_by_hierarchy"][hierarchy][:18]:
            lines.append(f"| {item['value']} | {item['count']} |")
        lines.append("")

    lines.extend(["", "## Example Records", ""])
    for hierarchy in hierarchy_order:
        lines.append(f"### {hierarchy}")
        lines.append("")
        for row in examples[hierarchy][:20]:
            active = [key for key in category_keys if row[key]]
            lines.append(
                f"- {row.get('year')} | {row.get('adopted_street_label')} | {', '.join(active) or '-'} | "
                f"{row.get('business_name')} | {row.get('business_type')} | {row.get('address')}"
            )
        lines.append("")

    lines.extend(
        [
            "## Caveats",
            "",
            "- This is a directory-listing comparison, not a traffic, built-form, sanitation, or waste-management dataset.",
            "- Street hierarchy is based on adopted street label and type after normalization; OCR and geocoding noise remain.",
            "- `Little` streets are treated as a distinct group even though Flinders Lane is named Lane rather than Little Flinders.",
            "- Signal categories are broad text filters reused from other reports, so they indicate tendencies rather than settled historical classes.",
        ]
    )

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote cbd-street-hierarchy: {len(rows):,} CBD records to {destination}")


def run_colonial_economy(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "colonial-economy"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    for record in all_records:
        row = colonial_economy_row(record)
        if row:
            rows.append(row)
    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("primary_category") or "",
            item.get("adopted_locality") or "",
            item.get("adopted_street_label") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    category_order = list(COLONIAL_ECONOMY_PATTERNS.keys())
    by_year = collections.defaultdict(collections.Counter)
    by_category_year = collections.defaultdict(collections.Counter)
    by_category_trade = collections.defaultdict(collections.Counter)
    by_category_locality = collections.defaultdict(collections.Counter)
    by_category_street = collections.defaultdict(collections.Counter)
    by_category_hierarchy = collections.defaultdict(collections.Counter)
    by_category_geo = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    for row in rows:
        year = row.get("year")
        if year is None:
            continue
        by_year[year]["total"] += 1
        for category in row["categories"]:
            by_year[year][category] += 1
            by_category_year[category][year] += 1
            by_category_trade[category][row.get("business_type") or "(blank)"] += 1
            by_category_locality[category][row.get("adopted_locality") or "(blank)"] += 1
            by_category_street[category][row.get("adopted_street_locality_label") or "(blank)"] += 1
            by_category_hierarchy[category][row.get("street_hierarchy") or "(not CBD core)"] += 1
            by_category_geo[category][row.get("broad_geography") or "(blank)"] += 1
            if len(examples[category]) < 60:
                examples[category].append(row)

    def ranked(counter: collections.Counter, limit: int = 20) -> List[Dict[str, Any]]:
        return [{"value": value, "count": count} for value, count in counter.most_common(limit)]

    payload = {
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "categories": category_order,
        "timeline": {
            str(year): {"total": by_year[year]["total"], **{category: by_year[year][category] for category in category_order}}
            for year in sorted(by_year)
        },
        "category_timeline": {
            category: dict(sorted(by_category_year[category].items()))
            for category in category_order
        },
        "top_trades_by_category": {
            category: ranked(by_category_trade[category], 25)
            for category in category_order
        },
        "top_localities_by_category": {
            category: ranked(by_category_locality[category], 20)
            for category in category_order
        },
        "top_street_localities_by_category": {
            category: ranked(by_category_street[category], 20)
            for category in category_order
        },
        "street_hierarchy_by_category": {
            category: dict(by_category_hierarchy[category])
            for category in category_order
        },
        "broad_geography_by_category": {
            category: dict(by_category_geo[category])
            for category in category_order
        },
        "examples": dict(examples),
        "records": rows[:max_records],
    }

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Colonial Economy, Wool, Finance, Land, And Gold",
        "",
        "Exploratory report on Sands records connected to colonial/metropolitan economic control: wool and pastoral commerce, banking and finance, land and real estate, stock/share speculation, gold/mining, shipping/export, and insurance/trust infrastructure.",
        "",
        "## Caveats",
        "",
        "- This is a keyword classification of directory trade labels, not a full economic history.",
        "- Categories overlap. A wool broker can also be a produce broker; mining finance can appear under stock/share or gold/mining.",
        "- `shipping_export` includes importers and exporters, so it is broader than port activity.",
        "- `gold_mining` matches mining/mines as well as explicit gold, so it captures mining capital more broadly.",
        "",
        "## Timeline",
        "",
        "| Year | Total | Wool/pastoral | Finance/banking | Land/real estate | Stock/share | Gold/mining | Shipping/export | Insurance/trust |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        counter = by_year[year]
        lines.append(
            f"| {year} | {counter['total']} | {counter['wool_pastoral']} | {counter['finance_banking']} | "
            f"{counter['land_real_estate']} | {counter['stock_share_speculation']} | {counter['gold_mining']} | "
            f"{counter['shipping_export']} | {counter['insurance_trust']} |"
        )

    lines.extend(["", "## Category Profiles", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        lines.append("Top trades:")
        for item in payload["top_trades_by_category"][category][:12]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Top street/localities:")
        for item in payload["top_street_localities_by_category"][category][:10]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Broad geography:")
        for value, count in sorted(payload["broad_geography_by_category"][category].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- {value}: {count}")
        lines.append("")

    lines.extend(["", "## Examples By Category", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        for row in examples[category][:20]:
            lines.append(
                f"- {row.get('year')} | {row.get('adopted_street_locality_label')} | "
                f"{', '.join(row.get('categories') or [])} | {row.get('business_name')} | "
                f"{row.get('business_type')} | {row.get('address')}"
            )
        lines.append("")

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote colonial-economy: {len(rows):,} records to {destination}")


def run_communications(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "communications"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    for record in all_records:
        row = communications_row(record)
        if row:
            rows.append(row)
    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("primary_category") or "",
            item.get("adopted_locality") or "",
            item.get("adopted_street_label") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    category_order = list(COMMUNICATIONS_PATTERNS.keys())
    by_year = collections.defaultdict(collections.Counter)
    by_category_year = collections.defaultdict(collections.Counter)
    by_category_trade = collections.defaultdict(collections.Counter)
    by_category_street = collections.defaultdict(collections.Counter)
    by_category_locality = collections.defaultdict(collections.Counter)
    by_category_geo = collections.defaultdict(collections.Counter)
    by_category_hierarchy = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    for row in rows:
        year = row.get("year")
        if year is None:
            continue
        by_year[year]["total"] += 1
        for category in row["categories"]:
            by_year[year][category] += 1
            by_category_year[category][year] += 1
            by_category_trade[category][row.get("business_type") or "(blank)"] += 1
            by_category_street[category][row.get("adopted_street_locality_label") or "(blank)"] += 1
            by_category_locality[category][row.get("adopted_locality") or "(blank)"] += 1
            by_category_geo[category][row.get("broad_geography") or "(blank)"] += 1
            by_category_hierarchy[category][row.get("street_hierarchy") or "(not CBD core)"] += 1
            if len(examples[category]) < 60:
                examples[category].append(row)

    def ranked(counter: collections.Counter, limit: int = 20) -> List[Dict[str, Any]]:
        return [{"value": value, "count": count} for value, count in counter.most_common(limit)]

    payload = {
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "categories": category_order,
        "timeline": {
            str(year): {"total": by_year[year]["total"], **{category: by_year[year][category] for category in category_order}}
            for year in sorted(by_year)
        },
        "category_timeline": {
            category: dict(sorted(by_category_year[category].items()))
            for category in category_order
        },
        "top_trades_by_category": {
            category: ranked(by_category_trade[category], 25)
            for category in category_order
        },
        "top_street_localities_by_category": {
            category: ranked(by_category_street[category], 20)
            for category in category_order
        },
        "top_localities_by_category": {
            category: ranked(by_category_locality[category], 20)
            for category in category_order
        },
        "broad_geography_by_category": {
            category: dict(by_category_geo[category])
            for category in category_order
        },
        "street_hierarchy_by_category": {
            category: dict(by_category_hierarchy[category])
            for category in category_order
        },
        "examples": dict(examples),
        "records": rows[:max_records],
    }

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Communications Infrastructure And Media",
        "",
        "Exploratory report on Sands records connected to newspapers, publishing, printing, post/couriers, telegraph/telephone, radio/wireless, advertising/signage, stationers/newsagents, and photographic/reproduction trades.",
        "",
        "## Caveats",
        "",
        "- This is a keyword classification of directory trade labels, not a complete history of communication systems.",
        "- Printing and lithography include commercial printing as well as media production.",
        "- `post_courier` includes carriers and parcel/delivery services, so it is broader than the state postal system.",
        "- Radio/wireless and television terms mostly appear in later directories.",
        "",
        "## Timeline",
        "",
        "| Year | Total | Newspapers/publishing | Printing/lithography | Post/courier | Telephone/telegraph | Radio/wireless | Advertising/signage | Stationers/newsagents | Photography/reproduction |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        counter = by_year[year]
        lines.append(
            f"| {year} | {counter['total']} | {counter['newspapers_publishing']} | {counter['printing_lithography']} | "
            f"{counter['post_courier']} | {counter['telephone_telegraph']} | {counter['radio_wireless']} | "
            f"{counter['advertising_signage']} | {counter['stationery_newsagents']} | {counter['photography_reproduction']} |"
        )

    lines.extend(["", "## Category Profiles", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        lines.append("Top trades:")
        for item in payload["top_trades_by_category"][category][:12]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Top street/localities:")
        for item in payload["top_street_localities_by_category"][category][:10]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Broad geography:")
        for value, count in sorted(payload["broad_geography_by_category"][category].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- {value}: {count}")
        lines.append("")

    lines.extend(["", "## Examples By Category", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        for row in examples[category][:20]:
            lines.append(
                f"- {row.get('year')} | {row.get('adopted_street_locality_label')} | "
                f"{', '.join(row.get('categories') or [])} | {row.get('business_name')} | "
                f"{row.get('business_type')} | {row.get('address')}"
            )
        lines.append("")

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote communications: {len(rows):,} records to {destination}")


def run_metropolitan_mail(all_records: List[Dict[str, Any]], output_dir: Path, max_records: int) -> None:
    destination = output_dir / "metropolitan-mail"
    destination.mkdir(parents=True, exist_ok=True)

    rows = []
    for record in all_records:
        row = metropolitan_mail_row(record)
        if row:
            rows.append(row)
    rows = sorted(
        rows,
        key=lambda item: (
            item.get("year") or 0,
            item.get("primary_category") or "",
            item.get("adopted_locality") or "",
            item.get("adopted_street_label") or "",
            item.get("business_type") or "",
            item.get("business_name") or "",
        ),
    )

    category_order = list(METROPOLITAN_MAIL_PATTERNS.keys())
    by_year = collections.defaultdict(collections.Counter)
    by_category_year = collections.defaultdict(collections.Counter)
    by_category_trade = collections.defaultdict(collections.Counter)
    by_category_street = collections.defaultdict(collections.Counter)
    by_category_locality = collections.defaultdict(collections.Counter)
    by_category_geo = collections.defaultdict(collections.Counter)
    by_category_hierarchy = collections.defaultdict(collections.Counter)
    examples = collections.defaultdict(list)

    for row in rows:
        year = row.get("year")
        if year is None:
            continue
        by_year[year]["total"] += 1
        for category in row["categories"]:
            by_year[year][category] += 1
            by_category_year[category][year] += 1
            by_category_trade[category][row.get("business_type") or "(blank)"] += 1
            by_category_street[category][row.get("adopted_street_locality_label") or "(blank)"] += 1
            by_category_locality[category][row.get("adopted_locality") or "(blank)"] += 1
            by_category_geo[category][row.get("broad_geography") or "(blank)"] += 1
            by_category_hierarchy[category][row.get("street_hierarchy") or "(not CBD core)"] += 1
            if len(examples[category]) < 80:
                examples[category].append(row)

    def ranked(counter: collections.Counter, limit: int = 20) -> List[Dict[str, Any]]:
        return [{"value": value, "count": count} for value, count in counter.most_common(limit)]

    payload = {
        "matched_count": len(rows),
        "exported_count": min(len(rows), max_records),
        "categories": category_order,
        "timeline": {
            str(year): {"total": by_year[year]["total"], **{category: by_year[year][category] for category in category_order}}
            for year in sorted(by_year)
        },
        "category_timeline": {
            category: dict(sorted(by_category_year[category].items()))
            for category in category_order
        },
        "top_trades_by_category": {
            category: ranked(by_category_trade[category], 25)
            for category in category_order
        },
        "top_street_localities_by_category": {
            category: ranked(by_category_street[category], 20)
            for category in category_order
        },
        "top_localities_by_category": {
            category: ranked(by_category_locality[category], 20)
            for category in category_order
        },
        "broad_geography_by_category": {
            category: dict(by_category_geo[category])
            for category in category_order
        },
        "street_hierarchy_by_category": {
            category: dict(by_category_hierarchy[category])
            for category in category_order
        },
        "examples": dict(examples),
        "records": rows[:max_records],
    }

    (destination / "analysis.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf8")
    (destination / "records.json").write_text(json.dumps(rows[:max_records], ensure_ascii=False, indent=2), encoding="utf8")

    lines = [
        "# Metropolitan Mail, Messengers, And Carriers",
        "",
        "Exploratory report splitting the broad post/courier signal into official post, mailing/direct mail, messenger services, parcel/cash delivery, carriers/cartage, forwarding agents, newspaper distribution, and telegraph/telephone-adjacent services.",
        "",
        "## Caveats",
        "",
        "- This is a directory trade-label report, not a Post Office operational timetable.",
        "- Sands appears to capture very few official post-office records; most practical delivery records are private carriers, cartage contractors, forwarding agents, and later direct-mail or messenger businesses.",
        "- `carriers_cartage` is broad and includes goods movement, not just letters or parcels.",
        "- Telegraph and telephone terms are included as communication substitutes/complements, but they are not mail services.",
        "",
        "## Timeline",
        "",
        "| Year | Total | Official post | Mailing/direct mail | Messenger services | Parcel/cash delivery | Carriers/cartage | Forwarding agents | Newspaper distribution | Telegraph/telephone |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for year in sorted(by_year):
        counter = by_year[year]
        lines.append(
            f"| {year} | {counter['total']} | {counter['official_post']} | {counter['mailing_direct_mail']} | "
            f"{counter['messenger_services']} | {counter['parcel_cash_delivery']} | {counter['carriers_cartage']} | "
            f"{counter['forwarding_agents']} | {counter['newspaper_distribution']} | {counter['telegraph_telephone_substitutes']} |"
        )

    lines.extend(["", "## Category Profiles", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        lines.append("Top trades:")
        for item in payload["top_trades_by_category"][category][:12]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Top street/localities:")
        for item in payload["top_street_localities_by_category"][category][:10]:
            lines.append(f"- {item['value']}: {item['count']}")
        lines.append("")
        lines.append("Broad geography:")
        for value, count in sorted(payload["broad_geography_by_category"][category].items(), key=lambda item: (-item[1], item[0])):
            lines.append(f"- {value}: {count}")
        lines.append("")

    lines.extend(["", "## Examples By Category", ""])
    for category in category_order:
        lines.append(f"### {category}")
        lines.append("")
        for row in examples[category][:20]:
            lines.append(
                f"- {row.get('year')} | {row.get('adopted_street_locality_label')} | "
                f"{', '.join(row.get('categories') or [])} | {row.get('business_name')} | "
                f"{row.get('business_type')} | {row.get('address')}"
            )
        lines.append("")

    (destination / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Wrote metropolitan-mail: {len(rows):,} records to {destination}")


def run_question(
    question_id: str,
    all_records: List[Dict[str, Any]],
    output_dir: Path,
    max_records: int,
    names_zip: Path,
) -> None:
    questions = question_definitions()
    if question_id == "weird-trades":
        run_weird_trades(all_records, output_dir)
        return
    if question_id == "chinese-surname-candidates":
        run_chinese_surname_candidates(all_records, output_dir, max_records)
        return
    if question_id == "women-followup":
        run_women_followup(all_records, output_dir)
        return
    if question_id == "women-ssa-inference":
        run_women_ssa_inference(all_records, output_dir, names_zip)
        return
    if question_id == "women-geography":
        run_women_geography(all_records, output_dir, names_zip)
        return
    if question_id == "noxious-cbd":
        run_noxious_cbd(all_records, output_dir, max_records)
        return
    if question_id == "rag-trade":
        run_rag_trade(all_records, output_dir, max_records)
        return
    if question_id == "cbd-street-hierarchy":
        run_cbd_street_hierarchy(all_records, output_dir, max_records)
        return
    if question_id == "colonial-economy":
        run_colonial_economy(all_records, output_dir, max_records)
        return
    if question_id == "communications":
        run_communications(all_records, output_dir, max_records)
        return
    if question_id == "metropolitan-mail":
        run_metropolitan_mail(all_records, output_dir, max_records)
        return
    question = questions[question_id]
    records = [record for record in all_records if question["filter"](record)]
    records = sorted(records, key=lambda record: (record.get("year") or 0, record.get("address") or ""))
    universe_filter = question.get("universe_filter")
    universe = [record for record in all_records if universe_filter(record)] if universe_filter else None
    report = render_standard_report(question, records, question["notes"], universe)
    write_outputs(output_dir, question_id, records, records[:max_records], report)


def main() -> None:
    args = parse_args()
    questions = question_definitions()
    question_ids = [
        *questions.keys(),
        "chinese-surname-candidates",
        "women-followup",
        "women-ssa-inference",
        "women-geography",
        "noxious-cbd",
        "rag-trade",
        "cbd-street-hierarchy",
        "colonial-economy",
        "communications",
        "metropolitan-mail",
        "weird-trades",
    ]
    if args.list:
        for question_id in question_ids:
            print(question_id)
        return
    if args.question != "all" and args.question not in question_ids:
        raise SystemExit(f"Unknown question '{args.question}'. Use one of: all, {', '.join(question_ids)}")

    records = read_records(args.input, args.mode)
    selected = question_ids if args.question == "all" else [args.question]
    for question_id in selected:
        run_question(question_id, records, args.output, args.max_records, args.ssa_names_zip)


if __name__ == "__main__":
    main()
