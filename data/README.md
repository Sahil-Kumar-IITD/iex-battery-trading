# Price data (not included)

The price files are not in this repository because the
[IEX terms](https://www.iexindia.com/terms-of-uses) restrict copying and sharing its content.

To run the code:

1. Download `IEX_DAM_15min_ALL.csv` from [IEX-CapAware](https://github.com/harshalmohite0903-collab/IEX-CapAware). I used version `eb1c31b`.
2. Save it as `data/raw/IEX_DAM_15min_ALL.csv`.

To check it against the exchange yourself, open the
[IEX market snapshot](https://www.iexindia.com/market-data/day-ahead-market/market-snapshot),
choose "15-Min-Block" and a range of up to 31 days, and export it to Excel. Save the file in
`data/iex_downloads/`, then run `python src/compare_iex.py`.

## Demand, solar and wind (for the utility model)

These are not included either, because their licences are unconfirmed. From
[pypsa_india_data](https://github.com/vikasjyani/pypsa_india_data), folder `bundles/india-real-fy2024-25-v1`,
save these two files in `data/raw/utility/`:

- `load_state_hourly_fy2024_25.parquet`
- `generator_profiles_weather2023.parquet`
