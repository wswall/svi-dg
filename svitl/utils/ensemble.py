from collections import defaultdict
from itertools import permutations

import numpy as np
import pandas as pd
from scipy.stats import entropy
from sklearn.preprocessing import MinMaxScaler

from svitl.utils.common import CITIES, Y_TRUE


def city_mats():
    return {city: np.zeros((300, 5)) for city in CITIES}


def init_res_dict():
    return {
        'pooled': {cat: city_mats() for cat in ['all', 'same', 'cross']},
        'weighted': {cat: city_mats() for cat in ['all', 'same', 'cross']}
    }


def get_probs(fold_dict):
    return np.array([fold_dict[str(i)]['prob'] for i in range(5)]).mean(axis=0)


def get_transfer_row(transfer_table, src_city, tgt_city):
    mask = (transfer_table.Source == src_city.title()) & (transfer_table.Target == tgt_city.title())
    return transfer_table[mask].squeeze()


def calc_similarity(row, fe_dict, src_re_dict):
    fe_dict = fe_dict.copy()
    intercept = fe_dict.pop('Intercept')
    fe = [row[covariate] * coefficient for covariate, coefficient in fe_dict.items()]
    effects = [*fe, intercept, src_re_dict[row.Source.title()]]
    return np.exp(np.sum(effects))


def make_source_dicts(raw_predictions, transfer_table, fe_dict, src_re_dict):
    target_sources = {city: defaultdict(dict) for city in CITIES}
    for tgt_city, src_city in permutations(CITIES, 2):
        eval_dict = raw_predictions[src_city][tgt_city]
        row = get_transfer_row(transfer_table, src_city, tgt_city)
        target_sources[tgt_city][src_city] = {
            'probs': get_probs(eval_dict),
            'exp_e': calc_similarity(row, fe_dict, src_re_dict),
            'same_country': row.SameCountry
        }
    return target_sources


def ensemble_sources(target_sources):
    ensembles = init_res_dict()
    for target_city, sources in target_sources.items():
        effect_arr = np.array([source['exp_e'] for source in sources.values()])
        scaler = MinMaxScaler().fit(effect_arr.reshape(-1,1))
        for source, info in sources.items():
            uncertainty = entropy(info['probs'], axis=1).repeat(5).reshape(300, 5)
            probs = info['probs'] / uncertainty
            weight = scaler.transform(np.array(info['exp_e']).reshape(1,-1))
            weighted = weight * probs
            if info['same_country'] == 0:
                ensembles['pooled']['cross'][target_city] += probs
                ensembles['weighted']['cross'][target_city] += weighted
            else:
                ensembles['pooled']['same'][target_city] += probs
                ensembles['weighted']['same'][target_city] += weighted
            ensembles['pooled']['all'][target_city] += probs
            ensembles['weighted']['all'][target_city] += weighted
    return ensembles


def make_ensemble_table(ensemble_dict, transfer_table, accuracy_means):
    best_all = [accuracy_means.xs(city, level=1).drop(city).sort_values(ascending=False).iloc[0] for city in CITIES]
    best_same = transfer_table[transfer_table.SameCountry == 1].groupby(['Target']).tl_acc.max()
    best_cross = transfer_table[transfer_table.SameCountry == 0].groupby(['Target']).tl_acc.max()
    best_same.index, best_cross.index = best_same.index.str.lower(), best_cross.index.str.lower()
    strategy_acc = [
        pd.Series(best_all, index=CITIES, name='best_city_all'),
        pd.Series(best_same.reindex(CITIES).values, index=CITIES, name='best_city_same'),
        pd.Series(best_cross.reindex(CITIES).values, index=CITIES, name='best_city_cross')
    ]
    for cat in ['pooled', 'weighted']:
        for subcat in ['all', 'same', 'cross']:
            city_preds = ensemble_dict[cat][subcat]
            city_acc = [np.sum(city_preds[city].argmax(1) == Y_TRUE) / 300 for city in CITIES]
            strategy_acc.append(pd.Series(city_acc, index=CITIES, name=f'{cat}_{subcat}'))
    return pd.concat(strategy_acc, axis=1)
