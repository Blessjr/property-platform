from functools import lru_cache

import phonenumbers
import pycountry

SPECIAL_COUNTRY_NAMES = {
    "AC": "Ascension Island",
    "TA": "Tristan da Cunha",
    "XK": "Kosovo",
}


def country_name(region):
    if region.upper() in SPECIAL_COUNTRY_NAMES:
        return SPECIAL_COUNTRY_NAMES[region.upper()]
    country = pycountry.countries.get(alpha_2=region.upper())
    return country.name if country else region.upper()


@lru_cache(maxsize=1)
def country_choices():
    regions = sorted(phonenumbers.SUPPORTED_REGIONS)
    return tuple((region, country_name(region)) for region in regions if len(region) == 2)


@lru_cache(maxsize=1)
def phone_country_choices():
    choices = []
    for region, name in country_choices():
        calling_code = phonenumbers.country_code_for_region(region)
        if calling_code:
            choices.append((region, f"{name} (+{calling_code})"))
    return tuple(choices)
