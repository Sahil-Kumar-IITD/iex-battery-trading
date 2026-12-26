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
