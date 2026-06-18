# Generalization of SVI-Based Building-Age Classifiers

## Setup

Install requirements
```bash
pip install -r requirements.txt
```

### Downloading Building Data

#### France

Building-level data for France is sourced from BDTOPO, downloaded as departement-level .gpkg files from 
https://www.data.gouv.fr/datasets/bd-topo-r

EPC data is downloaded from the ADEME APIs for existing buildings since 2021, new buildings since 2021, and all 
existing buildings before 2021. Information can be found here: https://data.ademe.fr/

#### Spain

Building-level data for Spain can be downloaded for a given city/province the electronic cadaster using the 
`EspCad` class in `svitl.utils.cad`.

```python
from svitl.utils.cad import EspCad

province, city = 'foo', 'bar'
bldg_zip = f'{province}/{city}_bu.zip'
adr_zip = f'{province}/{city}_ad.zip'

esp_cad = EspCad()
esp_cad.download_file(province, city, bldg_zip, 'BU')
esp_cad.download_file(province, city, adr_zip, 'AD')
```

## Project Structure

```
svitl/                       # Core package
├── __init__.py              
├── geo.py                   # Geospatial functions
├── gsv.py                   # Client for queries to Google Street View API
├── classifier/              
│   ├── config.py            # Class for storing model configuration parameters
│   ├── data.py              # Data loading and preprocessing classes/functions
│   ├── classifier.py        # Class for managing model training
│   └── kf_classifier.py     # Class for managing model training with k-fold cross-validation
└── utils/
│   ├── cad.py               # Client for downloading data from Spanish electronic cadaster
│   ├── common.py            # Utility functions and constants used across the project
│   ├── ensemble.py          # Functions for ensembling predictions from multiple models
│   ├── fr_prep.py           # Functions for preprocessing building data for France
│   └── sp_prep.py           # Functions for preprocessing building data for Spain
```