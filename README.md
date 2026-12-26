# Battery trading on the Indian Energy Exchange

**Should the owner of a grid battery in India trade on the power exchange, or sign a fixed contract?**

I built a model that plans when a battery should charge and sell, then tested it on 1,674 past days of 15-minute prices (April 2022 to November 2026).

![Trading compared with the contract](results/trade_or_contract.png)

## What I found

1. **Trading would have beaten the contract in all four years I tested.** After fees, network charges and battery wear, trading left Rs 29 to 43 lakh per MW per year. A real August 2026 contract in Gujarat leaves Rs 18 to 25 lakh.
2. **The contract wins if the daily price gap shrinks by about 40%.** That could happen as more batteries are built, because they would also buy at noon and sell in the evening.
3. **The model earned 37% more than a fixed rule** of charging at noon and selling from 7 to 9 pm (before costs).
4. **Machine learning is not worth adding.** Assuming that tomorrow looks like the average of the last 7 days already earns 96% of the best possible profit.

![Model compared with the simple rule](results/backtest_by_year.png)

## The web page

`docs/index.html` is a small planner that runs in the browser. Type in a battery size and it shows when to charge, when to sell, the expected prices and the profit after costs. It also compares trading with a contract. Download the file and open it.

It starts with an example for 7 November 2026. To plan the real tomorrow, open a recent price export from the exchange in it. The file is read on your own device.

## How the model works

It is a linear programme. For each of the 96 time blocks in a day, it chooses how much to buy and how much to sell, to earn the most money without breaking the battery's limits: its power, its size, its energy losses, and the number of full charge-and-sell rounds a day.

It never sees the future. Each day is planned using only the 7 days before it, then paid at the day's real prices.

![One day's plan](results/plan_2026-11-06.png)

The full explanation is in [docs/how_it_works.md](docs/how_it_works.md). Every outside number, with its source, is in [src/costs.py](src/costs.py).

## Run it

You need Python 3.11 or newer.

```
pip install -r requirements.txt
```

Get the price file by following [data/README.md](data/README.md). Then:

| Command | What it does |
|---|---|
| `python src/load_prices.py` | Loads and checks the prices |
| `python src/build_database.py` | Builds a SQLite database and runs the queries in `sql/` |
| `python src/battery_model.py 2026-11-06` | Plans one day |
| `python src/backtest.py` | Replays every past day (about a minute) |
| `python src/trade_or_contract.py` | Subtracts costs and compares with the contract |
| `python src/plot_day.py`, `plot_backtest.py`, `plot_contract.py` | Draw the charts (all in `src/`) |
| `python src/build_page_data.py` | Updates the past results inside the web page (about 2 minutes) |
| `python -m pytest` | Checks the battery model on made-up prices (no price file needed) |

## Limits

- It assumes every bid is accepted and that the battery is too small to change the market price.
- Battery life (6,000 full rounds) and the 10% rate used to spread the contract's grant are assumptions.
- State network charges and GST are not in the main result. An extra Rs 1 per kWh of charges cuts trading in the last 12 months from Rs 42.8 to 31.4 lakh.
- It compares the two choices. It does not show whether either one pays back the price of the battery.
- It covers the day-ahead market only.

## Data

Prices are from the [Indian Energy Exchange](https://www.iexindia.com), through [IEX-CapAware](https://github.com/harshalmohite0903-collab/IEX-CapAware). I checked three full months against files I exported from the exchange, and all 8,832 time blocks matched. The price files are not included here.
