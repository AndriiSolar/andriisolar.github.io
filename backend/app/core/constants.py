"""Fachliche Konstanten für deutsche Bundesländer, ZVG-Objekttypen und Standard-Regeln."""

from typing import Final

# Alle 16 deutschen Bundesländer gemäß offiziellem ZVG-Portal land_abk-Code
BUNDESLAENDER: Final[dict[str, str]] = {
    "bw": "Baden-Württemberg",
    "by": "Bayern",
    "be": "Berlin",
    "br": "Brandenburg",
    "hb": "Bremen",
    "hh": "Hamburg",
    "he": "Hessen",
    "mv": "Mecklenburg-Vorpommern",
    "ni": "Niedersachsen",
    "nw": "Nordrhein-Westfalen",
    "rp": "Rheinland-Pfalz",
    "sl": "Saarland",
    "sn": "Sachsen",
    "st": "Sachsen-Anhalt",
    "sh": "Schleswig-Holstein",
    "th": "Thüringen",
}

# Offizielle ZVG-Objekttypen-Zuordnung
OBJEKT_TYPEN: Final[dict[str, str]] = {
    "1": "Reihenhaus",
    "2": "Doppelhaushälfte",
    "3": "Einfamilienhaus",
    "19": "Zweifamilienhaus",
    "4": "Mehrfamilienhaus",
    "5": "Eigentumswohnung (1-2 Zimmer)",
    "6": "Eigentumswohnung (3-4 Zimmer)",
    "7": "Eigentumswohnung (ab 5 Zimmer)",
    "8": "Gewerbeeinheit",
    "13": "Wohn-/Geschäftshaus",
    "9": "Garage",
    "10": "Kfz-Stellplatz",
    "11": "Kfz-Stellplatz (Tiefgarage)",
    "12": "Sonstiges Teileigentum",
    "14": "Gewerbegrundstück",
    "15": "Baugrundstück",
    "16": "Unbebautes Grundstück",
    "17": "Land-/Forstwirtschaft",
    "18": "Sonstiges",
}

# Schlüsselwörter für robustes Objekttyp-Matching aus Freitexten des ZVG-Portals
OBJEKT_TYP_KEYWORDS: Final[list[tuple[str, str]]] = [
    ("mehrfamilienhaus", "4"),
    ("zweifamilienhaus", "19"),
    ("einfamilienhaus", "3"),
    ("doppelhaushälfte", "2"),
    ("reihenhaus", "1"),
    ("wohn-/geschäftshaus", "13"),
    ("wohn- und geschäftshaus", "13"),
    ("gewerbeeinheit", "8"),
    ("gewerbegrundstück", "14"),
    ("baugrundstück", "15"),
    ("unbebautes grundstück", "16"),
    ("forstwirtschaft", "17"),
    ("landwirtschaft", "17"),
    ("tiefgarage", "11"),
    ("stellplatz", "10"),
    ("garage", "9"),
    ("teileigentum", "12"),
    ("eigentumswohnung", "6"),
    ("wohnung", "6"),
]

# Standard-Klassifizierungsregeln für die Kategorisierung
DEFAULT_CLASSIFICATION_RULES: Final[list[dict[str, object]]] = [
    {"id": "1", "name": "Wohnhäuser", "objekt_typ_ids": ["1", "2", "3", "19", "4"], "active": True},
    {"id": "2", "name": "Wohnungen", "objekt_typ_ids": ["5", "6", "7"], "active": True},
    {"id": "3", "name": "Gewerbe", "objekt_typ_ids": ["8", "13", "14"], "active": True},
    {"id": "4", "name": "Grundstücke", "objekt_typ_ids": ["15", "16", "17"], "active": True},
    {"id": "5", "name": "Stellplätze", "objekt_typ_ids": ["9", "10", "11"], "active": True},
    {"id": "6", "name": "Sonstiges", "objekt_typ_ids": ["12", "18"], "active": True},
]

# Deutsche Monatsnamen für das Datums-Parsing
GERMAN_MONTHS: Final[dict[str, int]] = {
    "januar": 1,
    "februar": 2,
    "märz": 3,
    "maerz": 3,
    "april": 4,
    "mai": 5,
    "juni": 6,
    "juli": 7,
    "august": 8,
    "september": 9,
    "oktober": 10,
    "november": 11,
    "dezember": 12,
}
