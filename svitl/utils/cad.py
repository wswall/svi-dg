from collections import defaultdict
from lxml import etree
import re
import requests
from urllib.request import urlretrieve


REPL_DICT = {
    "à": "a",
    "á": "a",
    "â": "a",
    "ä": "a",
    "è": "e",
    "é": "e",
    "ê": "e",
    "ë": "e",
    "î": "i",
    "í": "i",
    "ï": "i",
    "ô": "o",
    "ò": "o",
    "ó": "o",
    "ö": "o",
    "õ": "o",
    "û": "u",
    "ù": "u",
    "ú": "u",
    "ü": "u",
    "ý": "y",
    "ÿ": "y",
    "ç": "c",
    "ñ": "n",
    "œ": "oe",
    "ß": "ss",
}
SP_CITIES = {
    "albacete": {"code": "02", "cities": ["albacete"]},
    "alicante": {
        "code": "03",
        "cities": [
            "alcoy alcoi",
            "alicante alacant",
            "benidorm",
            "elda",
            "elche elx",
            "torrevieja",
        ],
    },
    "almeria": {
        "code": "04",
        "cities": [
            "almeria",
            "roquetas de mar",
        ],
    },
    "badajoz": {"code": "06", "cities": ["badajoz"]},
    "baleares": {"code": "07", "cities": ["palma"]},
    "barcelona": {
        "code": "08",
        "cities": [
            "barcelona",
            "castelldefels",
            "granollers",
            "igualada",
            "manresa",
            "mataro",
            "sant andreu de la barca",
            "sant boi de llobregat",
            "sant vicen dels horts",
            "terrassa",
            "vilanova i la geltru",
        ],
    },
    "burgos": {"code": "09", "cities": ["burgos"]},
    "cadiz": {
        "code": "11",
        "cities": [
            "algeciras",
            "cadiz",
            "el puerto de santa maria",
            "la linea de la concepcion",
            "san fernando",
        ],
    },
    "castellon": {"code": "12", "cities": ["castello de la plana"]},
    "ciudad real": {"code": "13", "cities": ["ciudad real"]},
    "cordoba": {"code": "14", "cities": ["cordoba"]},
    "coruna": {
        "code": "15",
        "cities": [
            "a coruna",
            "ferrol",
        ],
    },
    "girona": {
        "code": "17",
        "cities": [
            "girona",
        ],
    },
    "granada": {"code": "18", "cities": ["granada"]},
    "guadalajara": {"code": "19", "cities": ["guadalajara"]},
    "huelva": {"code": "21", "cities": ["huelva"]},
    "jaen": {"code": "23", "cities": ["jaen"]},
    "leon": {"code": "24", "cities": ["leon"]},
    "lleida": {"code": "25", "cities": ["lleida"]},
    "rioja": {"code": "26", "cities": ["logrono"]},
    "madrid": {
        "code": "28",
        "cities": [
            "alcala de henares",
            "arganda del rey",
            "collado villalba",
            "madrid",
            "rivas vaciamadrid",
            "torrejon de ardoz",
            "valdemoro",
        ],
    },
    "malaga": {
        "code": "29",
        "cities": [
            "fuengirola",
            "malaga",
            "marbella",
            "torremolinos",
        ],
    },
    "murcia": {"code": "30", "cities": ["murcia"]},
    "ourense": {"code": "32", "cities": ["ourense"]},
    "oviedo": {
        "code": "33",
        "cities": [
            "aviles",
            "oviedo",
        ],
    },
    "palencia": {"code": "34", "cities": ["palencia"]},
    "salamanca": {"code": "37", "cities": ["salamanca"]},
    "tenerife": {"code": "38", "cities": ["la orotava"]},
    "cantabria": {"code": "39", "cities": ["santander"]},
    "sevilla": {
        "code": "41",
        "cities": ["sevilla", "dos hermanas", "mairena del aljarafe"],
    },
    "tarragona": {
        "code": "43",
        "cities": [
            "reus",
            "tarragona",
        ],
    },
    "toledo": {"code": "45", "cities": ["talavera de la reina"]},
    "valencia": {"code": "46", "cities": ["valencia"]},
    "valladolid": {"code": "47", "cities": ["valladolid"]},
    "zaragoza": {"code": "50", "cities": ["zaragoza"]},
    "cartagena": {"code": "51", "cities": ["cartagena"]},
    "gijon": {"code": "52", "cities": ["gijon"]},
    "vigo": {"code": "54", "cities": ["vigo"]},
    "ceuta": {"code": "55", "cities": ["ceuta"]},
    "melilla": {"code": "56", "cities": ["melilla"]},
}


def format_string(s):
    s = s.lower()
    for char, repl in REPL_DICT.items():
        s = s.replace(char, repl)
    return s


class EspCad:

    _REF = {
        "BU": {
            "url": "https://www.catastro.hacienda.gob.es/INSPIRE/buildings/ES.SDGC.bu.atom.xml",
            "pattern": re.compile(r"(?<=\d{5}-)[a-z ]+(?= buildings)"),
        },
        "AD": {
            "url": "https://www.catastro.hacienda.gob.es/INSPIRE/Addresses/ES.SDGC.AD.atom.xml",
            "pattern": re.compile(r"(?<=\d{5}-)[a-z ]+(?= addresses)"),
        },
        "CP": {
            "url": "https://www.catastro.hacienda.gob.es/INSPIRE/CadastralParcels/ES.SDGC.CP.atom.xml",
            "pattern": re.compile(r"(?<=\d{5}-)[a-z ]+(?= cadastral parcels)"),
        },
    }

    def __init__(self):
        self.provinces = self._make_province_dict()

    @staticmethod
    def _get_entries(link):
        res = requests.get(link)
        tree = etree.fromstring(res.content)
        return tree.findall("{http://www.w3.org/2005/Atom}entry")

    @staticmethod
    def _get_title(entry):
        return entry.find("{http://www.w3.org/2005/Atom}title").text

    @staticmethod
    def _get_link(entry):
        return (
            entry.find("{http://www.w3.org/2005/Atom}link")
            .attrib["href"]
            .replace(" ", "%20")
        )

    def _make_province_dict(self):
        province_links = defaultdict(dict)
        for data_type, ref in self._REF.items():
            for entry in self._get_entries(ref["url"]):
                province_name = self._get_title(entry).split()[-1]
                province_name = format_string(province_name)
                province_links[province_name][data_type] = self._get_link(entry)
        return province_links

    def get_city_link(self, province, city, data_type):
        pattern = self._REF[data_type]["pattern"]
        for entry in self._get_entries(self.provinces[province][data_type]):
            title = format_string(self._get_title(entry))
            match = re.search(pattern, title)
            if match and match.group() == city:
                return self._get_link(entry)
        return None

    def download_file(self, province, city, dest, data_type):
        if province in self.provinces:
            city_link = self.get_city_link(province, city, data_type)
            if city_link:
                urlretrieve(city_link, dest)
                print(f"Downloaded {city} data to {dest}")
            else:
                print(f"City '{city}' not found in province '{province}'.")
        else:
            print(f"Province '{province}' not found.")
