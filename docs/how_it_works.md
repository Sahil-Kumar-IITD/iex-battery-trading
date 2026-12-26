# How it works, step by step

## Step 1: load and check past prices

**Goal:** get a price history we can trust, before calculating any profit from it.

### Words you need
- **Day-ahead market:** each day, buyers and sellers bid for power to be delivered the next day.
- **Time block:** a 15-minute slot. A day has 96, and each one gets its own price.
- **Market clearing price (MCP):** the price for one block. IEX shows it in Rs per MWh. We divide by 1,000 to get Rs per kWh, the "unit" on an electricity bill.
- **Purchase bid / sell bid:** the total power buyers asked for / sellers offered, in MW.
- **Cleared volume (MCV):** the power actually sold in that block.
- **Price ceiling:** the highest price the regulator, CERC, allows. At the ceiling, buyers usually want more power than sellers offer, so many bids go unfilled.

### Where the data comes from
Another researcher downloaded it from the IEX website and shared it on GitHub:
[IEX-CapAware](https://github.com/harshalmohite0903-collab/IEX-CapAware), version `eb1c31b`, MIT licence.
It covers 1 April 2022 to 6 November 2026: 1,681 days x 96 blocks = 161,376 rows.

### What the code does
1. `src/load_prices.py` reads the raw file, changes the units, adds the price ceiling, runs the checks and saves `data/clean/prices.csv`.
2. `src/compare_iex.py` compares our prices with Excel files you export from IEX yourself.

### What the checks found
- No missing days, no missing blocks, no empty cells, and no price above the ceiling.
- **My own check:** I exported three months from the IEX website (April 2022, July 2024, October 2026) and compared them with `src/compare_iex.py`. All 8,832 blocks matched on price, purchase bid, sell bid and cleared volume.
- Seven full days compared with the IEX website (1 Apr 2022, 15 Mar 2023, 10 Feb and 10 Jul 2024, 20 May 2025, 19 Oct and 6 Nov 2026): every price and volume was identical.
- **One oddity:** in 32 blocks, on 4 days, more power was sold than was offered, which should not be possible. We looked up two of those days (10 Feb 2024 and 19 Oct 2026) and IEX's own website shows the same numbers, so it is not a copying error. We don't know the cause. The blocks stay in and are marked `volume_odd`.

### Price ceilings used
| From delivery day | Ceiling (Rs/kWh) | Basis |
|---|---|---|
| 1 Apr 2022 | 20 | Highest price seen in the data |
| 4 Apr 2022 | 12 | Start date taken from the IEX-CapAware settings, which cite CERC order 05/SM/2022 |
| 4 Apr 2023 | 10 | [CERC order 04/SM/2023](https://cercind.gov.in/2023/orders/04-SM-2023.pdf) |

The exact start of the Rs 12 ceiling is uncertain by a day or so. Prices reached Rs 15 on 2 April 2022 but only Rs 6.42 on 3 April, so this doesn't change which blocks count as "at the ceiling".

### Average prices (Rs/kWh)
| Year | Days | Midday, 11:00-14:00 | Evening, 18:00-23:00 | Blocks at the ceiling |
|---|---|---|---|---|
| 2022 (from April) | 275 | 4.11 | 8.15 | 15.0% |
| 2023 | 365 | 3.83 | 7.37 | 19.9% |
| 2024 | 366 | 2.70 | 6.68 | 15.7% |
| 2025 | 365 | 1.92 | 6.55 | 12.3% |
| 2026 (to 6 Nov) | 310 | 1.62 | 7.75 | 28.4% |

These are simple averages of block prices. They are **not** battery profit: they ignore energy lost in charging, fees and battery wear. 2022 and 2026 are part-years, so don't compare them directly with full years.

## Step 2: find when prices are low, high or at the ceiling

`src/build_database.py` puts the prices in a database, a single file called `data/clean/iex.db`, and runs the four questions in the `sql/` folder.

| Question | File | Answer |
|---|---|---|
| Which hours are cheap or expensive? | `1_price_by_hour.sql` | Cheapest hour is 1-2 pm (Rs 2.59 on average). Dearest is 7-8 pm (Rs 8.05). |
| Which months hit the ceiling most? | `2_ceiling_by_month.sql` | September 2026 (61.3% of blocks), then April 2022 (58.9%) and October 2026 (50.9%). |
| Do buyers get their power at the ceiling? | `3_bids_filled.sql` | In 2026, only 9.9% of the power asked for was filled at the ceiling, against 56.9% below it. |
| How big is the gap within a day? | `4_daily_gap.sql` | See below. |

Gap between the cheapest two hours and the dearest two hours of each day (Rs/kWh):

| Year | Cheapest 2 hours | Dearest 2 hours | Average gap | Days with a gap under 3 |
|---|---|---|---|---|
| 2022 (from April) | 3.42 | 9.99 | 6.57 | 17 of 275 |
| 2023 | 3.17 | 9.30 | 6.12 | 35 of 365 |
| 2024 | 2.24 | 8.85 | 6.61 | 36 of 366 |
| 2025 | 1.71 | 8.86 | 7.15 | 11 of 365 |
| 2026 (to 6 Nov) | 1.51 | 9.20 | 7.69 | 7 of 310 |

This gap uses prices after they are known, and it does not require charging to come before selling. It shows the opportunity. It is not a trading result.

Some unfilled bids may have offered less than the ceiling price, so the share filled is a guide to shortage, not an exact measure.

## Step 3: plan one day for a battery

`src/battery_model.py` picks when to charge and when to sell. `src/plot_day.py` draws the plan.

**The battery:** 1 MW and 2 MWh, so it can sell at full power for 2 hours. We assume 85% efficiency: buy 1 unit, get 0.85 back.

**The method** is a linear programme. We write the profit and the battery's limits as equations, and a solver finds the most profitable choice.
- **Choices:** how much to buy and how much to sell in each of the 96 blocks.
- **Goal:** money from selling minus money spent buying.
- **Limits:** never above 1 MW, never below empty or above full, start the day empty, and at most one full round a day.

**Result for 6 November 2026** (`results/plan_2026-11-06.png`): charge between 11:15 and 14:00, sell from 16:45 to 18:45. Spend Rs 3,349, earn Rs 20,000, left over Rs 16,651.

**Checks**
- By hand in Excel (not published, because the file holds a day of IEX prices): buy the cheapest 9.41 blocks, sell the dearest 8. Same answer, Rs 16,651.
- A separate method that steps through every possible battery level gave the same profit on 25 random days. That test used 100% efficiency, to keep the steps whole.

**What this result is not:** it uses the day's real prices, which the owner would not know in advance. It also leaves out fees and battery wear.

## Step 4: test the model on past years

`src/backtest.py` replays 1,674 days, 8 April 2022 to 6 November 2026. (The first 7 days are needed to make the first forecast.) A replay like this is called a **backtest**.

**No peeking:** bids for tomorrow close at noon today, and today's prices were published yesterday. So for day D the model sees only the 7 days before D. Its plan is then paid at day D's real prices.

**What we compared**
- **Noon and evening rule:** every day, charge from 12:00 until full (about 2:21 pm), sell from 7 to 9 pm.
- **Our model:** assume tomorrow's price in each block equals its average over the last 7 days, then find the best plan.
- **Yesterday's prices:** the same model, but copying only yesterday.
- **Best possible:** the model with the day's real prices. Nobody can do this in real life. It shows the upper limit.

Average profit per day in Rs, for 1 MW / 2 MWh, **before fees and battery wear**:

| Year | Noon and evening rule | Model, yesterday's prices | Model, 7-day average | Best possible | Our model vs rule | Our model as % of best |
|---|---|---|---|---|---|---|
| 2022 (from 8 Apr) | 7,623 | 10,754 | 11,098 | 11,921 | +46% | 93.1% |
| 2023 | 6,885 | 9,842 | 10,427 | 11,057 | +51% | 94.3% |
| 2024 | 8,036 | 11,422 | 11,901 | 12,287 | +48% | 96.9% |
| 2025 | 9,644 | 12,928 | 13,262 | 13,607 | +38% | 97.5% |
| 2026 (to 6 Nov) | 12,401 | 13,834 | 14,246 | 14,632 | +15% | 97.4% |
| All days | 8,878 | 11,746 | 12,182 | 12,682 | +37% | 96.1% |

**What it means**
- Our model earned Rs 3,304 a day more than the rule. Re-drawing whole weeks at random 5,000 times gives a 95% range of Rs 2,888 to 3,725, so this is unlikely to be luck.
- It beat the rule on 1,397 days, lost to it on 230 and tied on 47.
- We also tried 154 different fixed timings and picked the best one afterwards (charge from 12:00, sell from 6:30 pm). It earned Rs 9,089 a day, still well below our model.
- The model's lead shrank to 15% in 2026.
- A smarter price forecast could add at most about 4%, because we already reach 96% of the best possible. That is why there is no machine learning here.
- Our model lost money on 13 days. The worst cost Rs 4,235: it bought power to charge, but the price was at the ceiling all day, so it could not sell for more.

**Limits:** we assume every bid is filled and that the battery is too small to move the market price.

## Step 5: trade or sign a contract?

`src/costs.py` lists every outside number with its link. `src/trade_or_contract.py` subtracts the costs and makes the comparison. The example is a 1 MW, 2-hour battery in Gujarat, and all results are in Rs lakh per MW per year.

**The two choices**
- **Trade:** the owner buys and sells on the exchange, and pays the fees and network charges.
- **Contract:** a utility pays a fixed amount and uses the battery as it likes. The utility supplies the charging power. We use the August 2026 Gujarat (GUVNL) contract: Rs 2.32 lakh per MW per month for 12 years, plus a one-time government grant of Rs 18 lakh per MWh. The utility may use two full rounds a day.

**Where each number comes from**

| Item | Value | Source |
|---|---|---|
| Exchange fee | 2 paise per kWh, on buying and on selling | [CERC order](https://cercind.gov.in/2023/orders/143-MP-2022-others.pdf) (this is the maximum) |
| Grid operator fee | 0.1 paise per kWh, on buying and on selling | [NLDC procedure](https://noar.in/assets/files/tgna/procedures/Procedure%20for%20Grant%20of%20T-GNA%20through%20NOAR%20-%20submitted%20to%20CERC%20for%20kind%20information.pdf) |
| Network charge | Rs 0.38 per kWh bought | [Gujarat rate, July 2026](https://srpc.gov.in/wp-content/uploads/2026/06/rta_rtda_bp_may26_bm_july26.pdf) (Rs 94.74 per MW per block, divided by 250 kWh) |
| Power lost on the network | 4.4% of power bought | [Power Line](https://powerline.net.in/2026/06/15/transmission-losses-small-percentages-large-realities-2/); the buyer bears it under [CERC regulation 10](http://www.cercind.gov.in/2020/regulation/158-Reg.pdf) |
| Battery efficiency | 85% | Required by the [contract](https://bessnews.com/markets/2026/11/03/gerc-adopts-tariffs-450-mw-900-mwh-bess-guvnl-phase-ix-nlc-sun-drops) |
| Battery wear | Rs 1.06 per kWh sold | **Our calculation:** [project cost of Rs 10,608 per kWh](https://ieefa.org/resources/economics-indias-standalone-battery-storage-projects) x [60% for the batteries](https://ieefa.org/sites/default/files/2026-05/Viability%20of%20standalone%20battery%20energy%20storage%20tariffs%20discovered%20in%202025.pdf) / 6,000 rounds |
| Battery life | 6,000 rounds | **Assumption**, the top of a [typical 4,000-6,000 range](https://ornatesolar.com/blog/lfp-battery-technology-a-complete-guide-to-why-its-powering-indias-energy-storage-grid) |
| Contract payment and grant | Rs 2,31,989 per MW per month; Rs 18 lakh per MWh | [Contract terms](https://bessnews.com/markets/2026/11/03/gerc-adopts-tariffs-450-mw-900-mwh-bess-guvnl-phase-ix-nlc-sun-drops) |
| Spreading the grant over 12 years | 10% a year | **Assumption** |

**Trading, after costs.** The model may do up to two rounds a day, but only when the extra round pays for its own costs.

| 12 months | Earned | Power bought | Fees and network | Wear | Left over |
|---|---|---|---|---|---|
| Nov 2022 to Nov 2023 | 82.4 | 38.9 | 4.6 | 9.6 | **29.2** |
| Nov 2023 to Nov 2024 | 76.8 | 28.2 | 4.5 | 9.3 | **34.8** |
| Nov 2024 to Nov 2025 | 80.2 | 24.4 | 4.9 | 10.1 | **40.9** |
| Nov 2025 to Nov 2026 | 83.0 | 24.7 | 5.1 | 10.5 | **42.8** |

**Contract, after wear**

| | Payment | Grant, per year | Wear | Left over |
|---|---|---|---|---|
| Utility uses two rounds a day | 27.8 | 5.3 | 15.5 | **17.6** |
| Utility uses one round a day | 27.8 | 5.3 | 7.7 | **25.4** |

**What would change the answer** (last 12 months, against a contract that uses two rounds a day)

| What if | Trading | Contract |
|---|---|---|
| Main case | 42.8 | 17.6 |
| Extra Rs 1 per kWh of state network charges | 31.4 | 17.6 |
| Battery lasts only 4,000 rounds | 37.7 | 9.9 |
| Daily price gap shrinks by 20% | 29.2 | 17.6 |
| Price gap shrinks by 20%, and Rs 1 extra charges | 18.6 | 17.6 |
| Daily price gap shrinks by 30% | 22.5 | 17.6 |
| Daily price gap shrinks by 40% | 16.0 | 17.6 |

**What it means**
- On past prices, trading beat the contract in all four years.
- Trading income is uneven: after costs, the worst full month made Rs 0.32 lakh and the best Rs 5.33 lakh. The contract pays the same every month.
- The contract lasts 12 years, and we only have 4 years of prices. If many new batteries are built, they will buy at noon and sell in the evening too, which would shrink the gap. Once the gap is 40% smaller, the contract wins.

**Not included**
- The price of the battery itself and yearly running costs. We assume they are the same for both choices. So this step shows which choice is better, not whether either one pays back the investment.
- State-level network charges, GST, and any trader's commission.
- Any discount on the network charge for batteries.
- Penalties for missing the contract's 95% availability target.
- The assumption that every bid is filled still applies.

## Step 6: the web page

`docs/index.html` puts the model on one page. There is nothing to install: the browser does the work.

**What it does**
- **Plans a day.** Type in the battery's power, hours, efficiency and rounds a day. The page takes the average price of each 15-minute block over 7 days, then finds the plan with the highest profit after costs.
- **Gives a price limit for each trade.** This is the break-even price. Paying more than the limit to charge, or accepting less than the limit to sell, would lose money if the other side of the trade goes as expected. These limits were not part of the test on past years.
- **Compares trading with a contract.** It uses the past results from step 5, worked out again for batteries of 1, 2 and 4 hours.

**Why it needs a price file.** The exchange's prices are not mine to republish, and my own data ends on 6 November 2026. So the page opens on an example for 7 November 2026. To plan the real tomorrow, export "Last 8 Days" from the exchange's site and open that file in the page. The file never leaves your device.

**How I checked it**
- The page has its own small solver, written in JavaScript. On 41 test cases, its profit was within Rs 0.001 of the Python model's, and no plan broke the battery's limits.
- With the exchange's October 2026 file, the page plans 1 November 2026 with a profit of Rs 16,731, the same as Python.
- It opens without errors or sideways scrolling at laptop and phone widths. A wrong file gets a clear message.

## Step 7: how much power should a utility book in advance?

A utility must supply its customers in every hour. It can sign a long contract, or buy on the exchange day by day. This step finds how much to sign for.

### Words you need
- **Fixed charge**: paid for every hour the plant is kept ready, even if no power is taken.
- **Fuel charge**: paid only for the power taken.
- **Fill rate**: the part of all buyers' bids that was filled. When the price is at the ceiling, more buyers want power than there is, so each gets only part of what they asked for.
- **Unserved energy**: demand that gets no power.

### The example utility
- It has Gujarat's real hourly demand pattern, April 2024 to March 2025, scaled so that the highest hour is 1,000 MW.
- The demand file comes from an open research project that does not confirm its original source. So I checked it against the official figures for Gujarat, April 2024 to February 2025. Total energy is 1.8% higher and the highest hour is 1.8% higher.
- Solar gives 8.0% of its power and wind 6.2%, the same as for Gujarat's state utility in 2023-24. They are used first. What is left is at most 916 MW.

### What the model does
For each 15-minute block, the utility uses its contract first, unless the exchange is cheaper than the contract's fuel. It bids for the rest on the exchange. Below the ceiling the whole bid arrives. At the ceiling, only the fill rate arrives.

The model finds the contract size with the lowest yearly cost, with one rule: at most 0.05% of the year's energy may go unserved. That is the target in the Ministry of Power's guidelines.

### Results, April 2024 to March 2025

| Contract | Cost, Rs crore | Cost per unit supplied | Energy unserved |
|---|---|---|---|
| Nothing booked | 2,109 | Rs 4.62 | 9.08% |
| 500 MW | 3,000 | Rs 6.02 | 2.07% |
| **728 MW (the answer)** | **3,635** | **Rs 7.12** | **0.05%** |
| 916 MW (the highest need) | 4,314 | Rs 8.45 | 0.00% |

Costs cover contract and exchange power only, not solar and wind.

**What it means**
- **If every bid were filled, the cheapest choice would be to book nothing.** The exchange is cheaper on average than a new coal contract.
- **But the exchange fails when it is needed most.** The price was at the ceiling in 14.7% of blocks that year, and on average only 35% of bids were filled then.
- So the contract is a kind of insurance. It costs Rs 1,525 crore more a year, or about Rs 28 for each unit of shortage it prevents.
- The last few MW are the most expensive. If the utility accepted 1% unserved, 586 MW would do, and the cost would fall to Rs 3,192 crore.

### Testing the 728 MW

The size was chosen with 2024-25 prices. I then replayed it with other years' prices, keeping the same demand.

| Test | Energy unserved | Size that would have been just enough |
|---|---|---|
| Apr 2022 to Mar 2023 | 0.04% | 720 MW |
| Apr 2023 to Mar 2024 | 0.03% | 716 MW |
| Apr 2025 to Mar 2026 | 0.02% | 707 MW |
| Nov 2025 to Nov 2026 | 0.05% (slightly over the limit) | 731 MW |
| Heatwave: 10% more demand, April to June | **0.22%** | 785 MW |

Demand matters more than prices. In the heatwave, 728 MW misses the target by more than four times, and the utility would need about 57 MW more.

### What would change the answer

| What if | Book |
|---|---|
| Half of the unfilled bids can be bought in another market | 708 MW |
| Fixed charge 10% lower or higher | 728 MW (only the cost changes) |
| A missing unit is valued at Rs 140, with no 0.05% rule | 696 MW |

Rs 140 is the example value in the same guidelines.

### How I checked it
- On made-up data, the solver gave the same size as trying every size from 0 to 900 MW.
- One block worked out by hand gives the same cost and shortage.

### Assumptions and limits
- The contract price is the 2025 winning bid for a new coal plant in Bihar: Rs 4.165 fixed and Rs 1.91 fuel. I assume the same price in Gujarat, a plant that never breaks down, can run at any level, and adds no network cost.
- The utility's bid is filled at the same rate as all other bids. Some unfilled bids offered less than the ceiling price, so the real fill rate for a bid at the ceiling is probably higher. That would lower the contract size a little.
- Prices and demand are from the same year in the main case, but the solar and wind pattern is from 2023.
- Demand is the same in every year of the test, because I have one year of it.
- Contract power that is not needed is not sold. Selling it on the exchange could bring in up to Rs 246 crore a year. The size stays about the same.
- Only one kind of contract is compared. The contract is used 79% of the time, so a mix with batteries or seasonal contracts could be cheaper.

## Step 8: does buying a battery earn back its cost?

Step 5 compared trading with a contract, but left out the price of the battery. This step adds it. The answer is in an Excel file with live formulas: [results/battery_finance.xlsx](../results/battery_finance.xlsx). Change a blue number on the Inputs sheet and everything updates.

### Words you need
- **IRR (return a year)**: the yearly interest rate the project earns on the money put in.
- **NPV (value today)**: what all the future cash is worth now, after earning the return you want (10% here). Below zero means: do not build.
- **Grant**: money the government gives once to projects with this kind of contract.

### Results, for 1 MW that can sell for 2 hours, over 12 years

| | Trading | Fixed contract |
|---|---|---|
| Cost after the grant, Rs lakh | 264.4 | 228.4 |
| Year the cost is earned back | 10 | 11 |
| Return a year | 4.5% | 2.8% |
| Value today, Rs lakh | -65.6 | -76.1 |
| With a 75% loan at 9.05% | the owner loses money | the owner loses money |

The main case assumes that the daily price gap is 20% smaller than in the last 12 months. That is an assumption, not a forecast.

**What it means**
- Both choices earn back the cost, but late, and both miss a 10% return.
- The loan costs 9.05% a year and the project earns less than that. So borrowing makes the result worse.

### How this fits with step 5
Step 5 asks how to use a battery you already own. Trading won in all four past years. This step asks whether to buy one, and the price of the battery pulls both returns below 10%. Trading still comes out ahead here.

The point where the contract overtakes trading also moves. In step 5 it was a price gap about 37% smaller. Here it is about 24%, because the contract is not charged for wearing out the battery sooner. If the contract needs a new battery in year 9, it is about 37% again.

### What changes the answer

| Case | Return a year |
|---|---|
| Trading, price gap stays as it is today | 11.8% |
| Trading, project costs 20% less | 9.5% |
| Trading, with the same grant as the contract | 7.2% |
| Trading, price gap 40% smaller | -4.0% |
| Contract, project costs 20% less | 8.2% |
| Contract pays Rs 3.14 lakh per MW per month | 9.2% |
| Contract, new battery needed in year 9 | -2.5% |

For a 10% return, the price gap may shrink by only 5%, or the contract must pay Rs 3.25 lakh per MW per month. The Gujarat contract pays Rs 2.32 lakh.

### How the sheet works
1. **Trading income** comes from the battery model, run again with the price gap 0% to 50% smaller. These six rows are the only results typed in, because Excel cannot run the model.
2. **Battery wear is not subtracted.** The sheet already pays for the battery in year 0, so taking off wear too would count it twice. Instead, the battery holds less each year, and trading income falls with it.
3. **Costs, loan and tax** come from IEEFA's December 2026 report on Indian battery projects. The link is on the Inputs sheet.

### How I checked it
- The Check sheet puts IEEFA's own example through the same kind of loan and tax formulas. It gives an owner's return of -13.91% and a lowest loan cover of 0.80, the same as the report.
- I worked out the cash flows separately in Python for six sets of inputs. Every result matched.

### Limits
- The project cost here (Rs 132 lakh per MWh, with 11% spare size) is newer and higher than the Rs 106 lakh used for wear in step 5.
- The main case has no replacement battery. The contract allows two rounds a day, which passes 6,000 rounds in year 9, so this may be too kind to the contract.
- Trading income repeats one year for 12 years, apart from fading.
- Land, GST on trading, state network charges, and income from other markets are left out.
