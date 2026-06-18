from string import punctuation

import numpy as np


CITIES = [
    'avignon', 'beziers', 'bordeaux', 'le havre', 'lyon',
    'marseille', 'perpignan', 'poitiers', 'strasbourg', 'toulouse',
    'almeria', 'badajoz', 'murcia', 'oviedo', 'sevilla',
    'terrassa', 'valencia', 'valladolid', 'vigo', 'zaragoza'
]
LABELS = ['1900_1940', '1941_1960', '1961_1980', '1981_2000', '2001_2025']
Y_TRUE = np.ravel([np.zeros(60), np.ones(60), np.repeat(2, 60), np.repeat(3, 60), np.repeat(4, 60)])

repl_dict = {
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
spec_chars = punctuation + "«°º»¿’"
repl_dict.update({rf"\{char}": " " for char in spec_chars})


def format_strings(series):
    return series.str.lower().replace(repl_dict, regex=True)


def get_bound_slice(geometry):
    xmin, ymin, xmax, ymax = geometry.bounds
    return slice(xmin, xmax), slice(ymin, ymax)
