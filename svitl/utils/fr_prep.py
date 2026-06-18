# Commune codes for queries to EPC APIs
INSEE_CODES = {
    'cannes': '06029',
    'nice': '06088',
    'troyes': '10387',
    'marseille': '13055',
    'marignane': '13054',
    'aix en provence': '13001',
    'angouleme': '16015',
    'bourges': '18033',
    'dijon': '21231',
    'saint brieuc': '22278',
    'valence': '26362',
    'chartres': '28085',
    'brest': '29019',
    'nimes': '30189',
    'toulouse': '31555',
    'bordeaux': '33063',
    'montpellier': '34172',
    'beziers': '34032',
    'rennes': '35238',
    'grenoble': '38185',
    'saint etienne': '42218',
    'nantes': '44109',
    'orleans': '45234',
    'cherbourg en cotentin': '50129',
    'reims': '51454',
    'lorient': '56121',
    'metz': '57463',
    'douai': '59178',
    'dunkerque': '59183',
    'valenciennes': '59606',
    'lille': '59350',
    'creil': '60175',
    'calais': '62193',
    'boulogne sur mer': '62160',
    'lens': '62498',
    'arras': '62041',
    'clermont ferrand': '63113',
    'bayonne': '64102',
    'pau': '64445',
    'perpignan': '66136',
    'strasbourg': '67482',
    'colmar': '68066',
    'mulhouse': '68224',
    'lyon': '69123',
    'le mans': '72181',
    'chambery': '73065',
    'annemasse': '74012',
    'annecy': '74010',
    'paris': '75056',
    'rouen': '76540',
    'le havre': '76351',
    'montevrain': '77307',
    'le mee sur seine': '77285',
    'meaux': '77284',
    'mantes la ville': '78362',
    'maurepas': '78383',
    'amiens': '80021',
    'toulon': '83137',
    'avignon': '84007',
    'poitiers': '86194',
    'limoges': '87085',
    'belfort': '90010'
}
# API key for ADEME EPC APIs
ADEME_KEY = '...'
EPC_URL = 'https://data.ademe.fr/data-fair/api/v1/datasets'
EPC_CONFIG = {
    'depuis21': {
        "ENDPOINT": {
            'existing': '/dpe03existant/lines',
            'new': '/dpe02neuf/lines'
        },
        'REQ_FIELDS' : [
            "numero_dpe",
            "date_etablissement_dpe",
            "id_rnb",
            "annee_construction",
            "type_batiment",
            "adresse_ban",
            "nom_commune_ban",
            "code_insee_ban",
            "code_departement_ban",
            "identifiant_ban",
            "_geopoint"
        ],
        'Q_FIELD': 'code_insee_ban'
    },
    'avant21': {
        "ENDPOINT": {'existing': '/dpe-france/lines'},
        "REQ_FIELDS": [
            "numero_dpe",
            "annee_construction",
            "tv016_departement_code",
            "code_insee_commune_actualise",
            "_geopoint",
            "geo_adresse",
            "date_etablissement_dpe",
            "tr002_type_batiment_description",
        ],
        "Q_FIELD": "code_insee_commune_actualise"
    }
}
DEPARTMENTS = {
    "alpes_maritimes": {"code": "06", "cities": ["cannes", "nice"]},
    "aube": {"code": "10", "cities": ["troyes"]},
    "bouches_du_rhone": {
        "code": "13",
        "cities": ["marseille", "aix en provence", "marignane"],
    },
    "charente": {"code": "16", "cities": ["angouleme"]},
    "cher": {"code": "18", "cities": ["bourges"]},
    "cote_dor": {"code": "21", "cities": ["dijon"]},
    "cotes_darmor": {"code": "22", "cities": ["saint brieuc"]},
    "doubs": {"code": "25", "cities": ["besancon", "montbeliard"]},
    "drome": {"code": "26", "cities": ["valence"]},
    "eure_et_loire": {"code": "28", "cities": ["chartres"]},
    "finistere": {"code": "29", "cities": ["brest"]},
    "gard": {"code": "30", "cities": ["nimes"]},
    "haute_garonne": {"code": "31", "cities": ["toulouse"]},
    "gironde": {"code": "33", "cities": ["bordeaux"]},
    "herault": {"code": "34", "cities": ["montpellier", "beziers"]},
    "ille_et_vilaine": {"code": "35", "cities": ["rennes"]},
    "isere": {"code": "38", "cities": ["grenoble"]},
    "loire": {"code": "42", "cities": ["saint etienne"]},
    "loire_atlantique": {"code": "44", "cities": ["nantes", "saint_nazaire"]},
    "loiret": {"code": "45", "cities": ["orleans"]},
    "maine_et_loire": {"code": "49", "cities": ["angers"]},
    "manche": {"code": "50", "cities": ["cherbourg en cotentin"]},
    "marne": {"code": "51", "cities": ["reims"]},
    "morbihan": {"code": "56", "cities": ["lorient"]},
    "moselle": {"code": "57", "cities": ["metz"]},
    "nord": {"code": "59", "cities": ["lille", "dunkerque", "douai", "valenciennes"]},
    "oise": {"code": "60", "cities": ["creil"]},
    "pas_de_calais": {
        "code": "62",
        "cities": ["calais", "boulogne sur mer", "lens", "arras"],
    },
    "puy_de_dome": {"code": "63", "cities": ["clermont ferrand"]},
    "pyrenees_atlantiques": {"code": "64", "cities": ["pau", "bayonne"]},
    "pyrenees_orientales": {"code": "66", "cities": ["perpignan"]},
    "bas_rhin": {"code": "67", "cities": ["strasbourg"]},
    "haut_rhin": {"code": "68", "cities": ["mulhouse", "colmar"]},
    "rhone": {"code": "69", "cities": ["lyon"]},
    "sarthe": {"code": "72", "cities": ["le mans"]},
    "savoie": {"code": "73", "cities": ["chambery"]},
    "haute_savoie": {"code": "74", "cities": ["annecy", "annemasse"]},
    "paris": {"code": "75", "cities": ["paris"]},
    "seine_maritime": {"code": "76", "cities": ["rouen", "le havre"]},
    "seine_et_marne": {
        "code": "77",
        "cities": ["le mee sur seine", "montevrain", "meaux"],
    },
    "yvelines": {"code": "78", "cities": ["mantes la ville", "maurepas"]},
    "somme": {"code": "80", "cities": ["amiens"]},
    "var": {"code": "83", "cities": ["toulon"]},
    "vaucluse": {"code": "84", "cities": ["avignon"]},
    "vienne": {"code": "86", "cities": ["poitiers"]},
    "haute_vienne": {"code": "87", "cities": ["limoges"]},
    "territoire_de_belfort": {"code": "90", "cities": ["belfort"]},
}


def map_bldg_adr(bldg_table, adr_table):
    # Map ids from BDCARTO BATIMENTS table to BDCARTO ADRESSE table
    bati_to_adr = {}
    for idx, row in bldg_table.iterrows():
        xmin, ymin, xmax, ymax = row.buffered.bounds
        near_adr = adr_table.cx[xmin:xmax, ymin:ymax]
        if not near_adr.empty:
            bati_to_adr[idx] = near_adr.geometry.distance(
                row.footprint.centroid
            ).idxmin()
    return bati_to_adr


def get_bound_slice(geometry):
    xmin, ymin, xmax, ymax = geometry.bounds
    return slice(xmin, xmax), slice(ymin, ymax)


def map_bldg_adr(bldg_table, adr_table):
    # Map ids from BDCARTO BATIMENTS table to BDCARTO ADRESSE table
    bati_to_adr = {}
    for idx, row in bldg_table.iterrows():
        near_adr = adr_table.cx[get_bound_slice(row.buffered)]
        if near_adr.shape[0] == 1:
            bati_to_adr[idx] = near_adr.index[0]
        elif near_adr.shape[0] > 1:
            bati_to_adr[idx] = near_adr.geometry.distance(row.boundary_seg).idxmin()
    return bati_to_adr


def epc_bldg_year(bldg_table, epc_table):
    id_rnb_year = id_ban_year = {}
    if 'id_rnb' in epc_table.columns:
        by_rnb = epc_table.dropna(subset='id_rnb').set_index('id_rnb')
        id_rnb_year = by_rnb.annee_construction.to_dict()
    if 'identifiant_ban' in epc_table.columns:
        by_ban = epc_table.dropna(subset='identifiant_ban').set_index('identifiant_ban')
        id_ban_year = by_ban.annee_construction.to_dict()
    rnb_year = bldg_table.identifiants_rnb.map(id_rnb_year)
    ban_year = bldg_table.cle_d_interoperabilite.map(id_ban_year)
    return rnb_year.where(rnb_year.notna(), ban_year)
