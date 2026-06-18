from lxml import etree
from pathlib import Path
import sys

import pandas as pd

from svitl.utils.cad import SP_CITIES


COLUMNS = {
    "Municipio": "municipality",
    "Direccion": "address",
    "AnoConstruccion": "construction_year",
    "TipoDeEdificio": "building_type",
    "ReferenciaCatastral": "cad_id",
}
FILTER_TAG = "IdentificacionEdificio"
ANDALUCIA_DIR = Path(sys.prefix.replace(".venv", "data/epc/raw/andalucia"))
OUTPUT_DIR = Path(sys.prefix.replace(".venv", "data/epc/extracted/spain"))
REPL_CHARS = {
    "à": "a",
    "á": "a",
    "è": "e",
    "é": "e",
    "í": "i",
    "ò": "o",
    "ó": "o",
    "õ": "o",
    "ù": "u",
    "ú": "u",
    "ý": "y",
    "ñ": "n",
}


if __name__ == "__main__":

    province = sys.argv[1]
    municipalities = SP_CITIES[province]["cities"]
    fields = list(COLUMNS.keys())
    data = {field: [] for field in fields}
    xml_file = ANDALUCIA_DIR / province.capitalize() / f"{province.upper()}.xml"
    context = etree.iterparse(xml_file, events=("end",), tag=FILTER_TAG)

    for _, elem in context:

        municipality = elem.find("Municipio").text
        if municipality is not None:
            municipality = municipality.lower()
            for char, repl in REPL_CHARS.items():
                municipality = municipality.replace(char, repl)
        else:
            continue

        if municipality in municipalities:
            for child in elem.iter(fields):
                data[child.tag].append(child.text)

        # Dump element/ancestors from memory
        elem.clear()
        for ancestor in elem.xpath("ancestor-or-self::*"):
            while ancestor.getprevious() is not None:
                del ancestor.getparent()[0]

    del context

    df = pd.DataFrame.from_dict(data).rename(columns=COLUMNS)
    df["cert_id"] = None
    for municipality in municipalities:
        output_path = OUTPUT_DIR / f"{municipality}_epc.csv"
        df[df.municipality == municipality].to_csv(output_path, index=False)
