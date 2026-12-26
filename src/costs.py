"""Step 5: every cost and contract number we took from outside the price data.

Each one has its source, or says ASSUMPTION. The example site is Gujarat,
because the fixed contract we compare with is from Gujarat.
"""

# --- Costs of trading on the exchange (Rs per kWh) ---
# Fee the exchange may charge each side: at most 2 paise per kWh. We use the maximum.
# https://cercind.gov.in/2023/orders/143-MP-2022-others.pdf  (paragraph 55)
EXCHANGE_FEE = 0.02

# National grid operator's charge to each buyer and seller: Rs 1 per MWh, at most Rs 200 a day.
# https://noar.in/assets/files/tgna/procedures/Procedure%20for%20Grant%20of%20T-GNA%20through%20NOAR%20-%20submitted%20to%20CERC%20for%20kind%20information.pdf
GRID_OPERATOR_FEE = 0.001

# Charge for drawing power through the inter-state network: Gujarat, July 2026,
# Rs 94.74 per MW per block. One MW for one block is 250 kWh. Paid only when charging.
# https://srpc.gov.in/wp-content/uploads/2026/06/rta_rtda_bp_may26_bm_july26.pdf  (Annexure V)
NETWORK_CHARGE = 94.74 / 250

# Share of power lost on the inter-state network. The buyer bears it; sellers bear none.
# Size: https://powerline.net.in/2026/06/15/transmission-losses-small-percentages-large-realities-2/
# Who pays: http://www.cercind.gov.in/2020/regulation/158-Reg.pdf  (regulation 10)
NETWORK_LOSS = 0.044

# --- The battery ---
EFFICIENCY = 0.85            # what the Gujarat contract requires (same link as the contract)
# Project cost of Rs 10,608 per kWh, from IEEFA:
# https://ieefa.org/resources/economics-indias-standalone-battery-storage-projects
PROJECT_COST = 10_608
# Batteries are about 60% of that cost:
# https://ieefa.org/sites/default/files/2026-05/Viability%20of%20standalone%20battery%20energy%20storage%20tariffs%20discovered%20in%202025.pdf
BATTERY_SHARE = 0.60
# ASSUMPTION: 6,000 full rounds before the battery part is worn out. This is the top of
# the typical 4,000-6,000 range; some makers claim up to 10,000.
# https://ornatesolar.com/blog/lfp-battery-technology-a-complete-guide-to-why-its-powering-indias-energy-storage-grid
LIFE_CYCLES = 6_000
WEAR = PROJECT_COST * BATTERY_SHARE / LIFE_CYCLES        # Rs per kWh sold

# --- The fixed contract: GUVNL Phase IX, Gujarat, August 2026, 2-hour battery, 12 years ---
# https://bessnews.com/markets/2026/11/03/gerc-adopts-tariffs-450-mw-900-mwh-bess-guvnl-phase-ix-nlc-sun-drops
CONTRACT_RS_PER_MW_MONTH = 231_989
CONTRACT_CYCLES = 2          # the buyer may use two full rounds a day
CONTRACT_YEARS = 12
# One-time government grant that comes with the contract (viability gap funding), Rs per MWh.
GRANT_PER_MWH = 1_800_000
# ASSUMPTION: 10% a year, used to spread the one-time grant over the 12 years.
DISCOUNT_RATE = 0.10

# --- Power for a utility (step 7) ---
# A 25-year coal contract has two prices. The fixed charge is paid for every hour the plant is
# ready, used or not. The fuel charge is paid only for power taken. Rs 6.075 in total is the
# winning bid for Bihar's 2,400 MW Bhagalpur project, 2025:
# https://www.outlookbusiness.com/news/adani-power-quoted-tariffs-lower-than-torrent-jsw-to-win-bihars-2400-mw-bhagalpur-project-tender
COAL_FIXED = 4.165
COAL_FUEL = 1.91
# The most demand that may go unserved in a year: 0.05% of the energy. Target in the Ministry of
# Power's 2023 guidelines, which also say that day-ahead purchases must not be counted on:
# https://static.pib.gov.in/WriteReadData/specificdocs/documents/2023/jun/doc2023628218801.pdf  (Annexure A, 3.6)
UNSERVED_LIMIT = 0.0005
# Share of the power bought by Gujarat's state utility GUVNL that came from solar and wind in
# FY 2023-24: 9,950 and 7,690 out of 124,924 million units.
# https://gercin.org/wp-content/uploads/2025/11/Determination-of-Average-Pooled-Power-Purchase-Cost-APPC-for-FY-2024-25.pdf
SOLAR_SHARE = 9_950.38 / 124_923.52
WIND_SHARE = 7_689.57 / 124_923.52
