import os
import pandas as pd


def read_data(path):
    return pd.read_csv(f'{path}/countries.csv')


def get_continents(df):
    """Normalize country-to-continent CSV from either Datahub or fallback mirror."""
    if 'Continent_Name' in df.columns:
        to_drop = ['Continent_Code', 'Two_Letter_Country_Code', 'Country_Number']
        df = df.drop([c for c in to_drop if c in df.columns], axis=1)
        df['Country'] = df['Country_Name'].apply(lambda x: str(x).split(', ')[0])
        df = df.rename(columns={
            'Continent_Name': 'Continent',
            'Three_Letter_Country_Code': 'Country Code',
        })
        df = df.drop(['Country_Name'], axis=1)
        df = df.drop_duplicates(subset=['Country'])
    else:
        df = df[['Continent', 'Country']].copy()
        df['Country'] = df['Country'].astype(str).str.strip()
        df['Continent'] = df['Continent'].astype(str).str.strip()
        df = df.drop_duplicates(subset=['Country'])
    return df


def switch_country_names(df):
    """Align country names with JHU CSSE COVID-19 dataset conventions."""
    to_swap = [
        ('Russian Federation', 'Russia'),
        ('Slovakia (Slovak Republic)', 'Slovakia'),
        ('Kyrgyz Republic', 'Kyrgyzstan'),
        ('Syrian Arab Republic', 'Syria'),
        ('Libyan Arab Jamahiriya', 'Libya'),
        ('Korea, South', 'Korea'),
        ('South Korea', 'Korea'),
        ('Korea, North', 'Korea, North'),
        ('Brunei Darussalam', 'Brunei'),
        ('Cabo Verde', 'Cape Verde'),
        ('Holy See (Vatican City State)', 'Holy See'),
        ('United States of America', 'US'),
        ('United States', 'US'),
        ('United Kingdom of Great Britain & Northern Ireland', 'United Kingdom'),
        ("Lao People's Democratic Republic", 'Laos'),
        ('Myanmar', 'Burma'),
        ('Czech Republic', 'Czechia'),
        ('Swaziland', 'Eswatini'),
        ('Burkina', 'Burkina Faso'),
        ('Ivory Coast', "Cote d'Ivoire"),
        ('CZ', 'Czechia'),
        ('East Timor', 'Timor-Leste'),
        ('Macedonia', 'Macedonia'),
        ('Congo, Democratic Republic of', 'Congo'),
    ]
    for old, new in to_swap:
        df.loc[df['Country'] == old, 'Country'] = new
    df = df.drop_duplicates(subset=['Country']).reset_index(drop=True)
    return df


def attach_country_codes(df, codes_path):
    """Attach ISO-3 Country Code from World Bank country mapping when missing."""
    if 'Country Code' in df.columns and df['Country Code'].notna().all():
        return df

    if not os.path.exists(codes_path):
        return df

    wb_codes = pd.read_csv(codes_path)
    code_map = dict(zip(wb_codes['Country Name'], wb_codes['Country Code']))

    # Explicit aliases from JHU CSSE names to World Bank names
    aliases = {
        'US': 'United States',
        'Russia': 'Russian Federation',
        'Korea': 'Korea, Rep.',
        'Korea, North': "Korea, Dem. People's Rep.",
        'Iran': 'Iran, Islamic Rep.',
        'Egypt': 'Egypt, Arab Rep.',
        'Turkey': 'Turkiye',
        'Venezuela': 'Venezuela, RB',
        'Slovakia': 'Slovak Republic',
        'Congo': 'Congo, Dem. Rep.',
        'Burma': 'Myanmar',
        'Syria': 'Syrian Arab Republic',
        'Yemen': 'Yemen, Rep.',
        'Laos': 'Lao PDR',
        'Cape Verde': 'Cabo Verde',
        'Brunei': 'Brunei Darussalam',
        'Kyrgyzstan': 'Kyrgyz Republic',
        'Macedonia': 'North Macedonia',
        'Bahamas': 'Bahamas, The',
        'Gambia': 'Gambia, The',
        'Vietnam': 'Viet Nam',
        'Saint Kitts and Nevis': 'St. Kitts and Nevis',
        'Saint Lucia': 'St. Lucia',
        'Saint Vincent and the Grenadines': 'St. Vincent and the Grenadines',
        'Czechia': 'Czechia',
    }

    def lookup(name):
        if name in code_map:
            return code_map[name]
        wb_name = aliases.get(name)
        if wb_name and wb_name in code_map:
            return code_map[wb_name]
        return None

    df['Country Code'] = df['Country'].apply(lookup)
    return df


def make_continents(in_path, out_path):
    df = read_data(in_path)
    df = get_continents(df=df)
    df = switch_country_names(df=df)
    df = attach_country_codes(df, os.path.join(out_path, 'world_bank_codes.csv'))
    df = df[df['Continent'] != 'Antarctica'].reset_index(drop=True)
    df.to_csv(f'{out_path}/continents.csv', index=False)


if __name__ == '__main__':
    in_path = './data/raw/datahub'
    out_path = './data/processed'
    make_continents(in_path=in_path, out_path=out_path)
