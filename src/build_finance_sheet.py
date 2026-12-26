"""Step 8b: build the Excel finance sheet, with live formulas.

Run:   python src/build_finance_sheet.py      (after trading_income.py)
Open the file in Excel and save it once, so that every formula shows its value.
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from load_prices import ROOT

OUT = ROOT / "results/battery_finance.xlsx"
IEEFA = ("https://ieefa.org/sites/default/files/2026-12/The%20economics%20of%20India%E2%80%99s"
         "%20standalone%20battery%20storage%20projects_1.pdf")
GUVNL = "https://bessnews.com/markets/2026/11/03/gerc-adopts-tariffs-450-mw-900-mwh-bess-guvnl-phase-ix-nlc-sun-drops"

BLUE, BLACK, GREEN = "0000FF", "000000", "008000"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD = PatternFill("solid", fgColor="DCE6F1")
LINE = Border(top=Side(style="thin", color="808080"))
MONEY, PCT = '#,##0.0;(#,##0.0);"-"', '0.0%;(0.0%);0.0%'
YEARS = range(13)

book = Workbook()
summary = book.active
summary.title = "Summary"
inputs, cash, what_if, trading, check = (book.create_sheet(n) for n in
                                         ("Inputs", "Cash flow", "What if", "Trading income", "Check"))


def put(sheet, cell, value, fmt=None, color=BLACK, bold=False, fill=None, wrap=False, size=10):
    c = sheet[cell]
    c.value = value
    c.font = Font(name="Arial", size=size, bold=bold, color=color)
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    if wrap:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    return c


def header(sheet, row, labels, first=1):
    for i, label in enumerate(labels):
        c = put(sheet, f"{L(first + i)}{row}", label, bold=True, fill=HEAD)
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="left" if i == 0 else "center")


# ---------------------------------------------------------------- Trading income
income = pd.read_csv(ROOT / "results/trading_income.csv")
put(trading, "A1", "What trading earns, if the daily price gap shrinks", bold=True, size=14)
put(trading, "A2", "Results of my battery model (src/trading_income.py): 1 MW, 2 hours, prices of 7 Nov 2025 to 6 Nov 2026. "
    "After power, fees, network charge and losses. Excel cannot rerun the model, so these six rows are fixed.")
header(trading, 4, ["Gap is smaller by", "Cash, Rs lakh per MW per year", "Full rounds a year"])
for i, r in enumerate(income.itertuples(), 5):
    put(trading, f"A{i}", r.gap_shrinks_pct / 100, "0%", BLUE)
    put(trading, f"B{i}", r.cash_lakh_per_mw, "0.00", BLUE)
    put(trading, f"C{i}", r.rounds_a_year, "0", BLUE)
GAP, INCOME = "'Trading income'!$A$5:$A$10", "'Trading income'!$B$5:$B$10"


def income_at(gap):
    """Excel formula: read the table, with a straight line between two rows."""
    k = f"MIN(MATCH({gap},{GAP},1),5)"
    return (f"INDEX({INCOME},{k})+({gap}-INDEX({GAP},{k}))*(INDEX({INCOME},{k}+1)-INDEX({INCOME},{k}))"
            f"/(INDEX({GAP},{k}+1)-INDEX({GAP},{k}))")


# ---------------------------------------------------------------- Inputs
put(inputs, "A1", "Inputs", bold=True, size=14)
put(inputs, "A2", "Change any blue number. The other sheets update. Yellow marks the ones that matter most. "
    "All money is for 1 MW that can sell for 2 hours. 1 lakh = 100,000 rupees.")
header(inputs, 4, ["Input", "Value", "Unit", "Where it comes from"])
REF = {}
ROWS = [
    ("Battery", None),
    ("hours", "Hours it can sell at full power", 2, "0", "hours", "Fixed: the trading results are for a 2-hour battery. Do not change.", 0),
    ("capex", "Cost of the whole project", 132.21, "0.00", "Rs lakh per MWh", f"IEEFA, December 2026: Rs 661.05 crore for 500 MWh, with 11% spare size. {IEEFA}", 1),
    ("spare", "Spare battery size, to make up for fading", 0.11, "0%", "", "IEEFA, same report", 0),
    ("fade", "Battery fades each year by", 0.025, "0.0%", "of new size", "IEEFA, same report", 0),
    ("om", "Yearly running cost", 0.02, "0.0%", "of project cost", "IEEFA, same report", 0),
    ("esc", "Running cost rises each year by", 0.0525, "0.00%", "", "IEEFA, same report", 0),
    ("salvage", "Value left after the last year", 0.10, "0%", "of project cost", "IEEFA, same report", 0),
    ("Trading on the exchange", None),
    ("gap", "Daily price gap is smaller by", 0.20, "0%", "0% to 50%", "ASSUMPTION. 0% repeats the last 12 months for 12 years. More batteries should shrink the gap.", 1),
    ("avail", "Share of the year the battery works", 0.95, "0%", "", "IEEFA, same report. The contract also asks for 95%.", 0),
    ("t_grant", "Government grant when trading", 0, "0.0", "Rs lakh per MWh", "ASSUMPTION: no grant, because the grant comes with the contract", 0),
    ("t_new", "Year a new battery is bought", 0, "0", "0 = never", "At about 460 rounds a year, 12 years is about 5,500 rounds", 0),
    ("Fixed contract", None),
    ("price", "Contract pays", 2.31989, "0.00", "Rs lakh per MW per month", f"GUVNL Phase IX, Gujarat, August 2026. {GUVNL}", 1),
    ("c_grant", "Government grant with the contract", 18, "0.0", "Rs lakh per MWh", "Same contract", 0),
    ("c_new", "Year a new battery is bought", 0, "0", "0 = never", "IEEFA's main case has none. Two rounds a day passes 6,000 rounds in year 9: see the What if sheet.", 0),
    ("Both", None),
    ("new_cost", "Cost of a new battery part-way", 40, "0.0", "Rs lakh per MWh", "IEEFA: more than Rs 200 crore for 500 MWh, so this may be low", 0),
    ("rate", "Return wanted, used for value today", 0.10, "0.0%", "a year", "ASSUMPTION", 1),
    ("Loan and tax", None),
    ("debt", "Part of the cost paid by a loan", 0.75, "0%", "", "IEEFA, same report", 0),
    ("interest", "Loan interest", 0.0905, "0.00%", "a year", "IEEFA, same report", 0),
    ("tax", "Tax on profit", 0.2517, "0.00%", "", "IEEFA, same report (Section 115BAA)", 0),
    ("dep", "Part of the cost written off over 12 years", 0.90, "0%", "", "IEEFA, same report", 0),
]
row = 5
for item in ROWS:
    if item[1] is None:
        put(inputs, f"A{row}", item[0], bold=True)
    else:
        key, label, value, fmt, unit, source, main = item
        put(inputs, f"A{row}", label)
        put(inputs, f"B{row}", value, fmt, BLUE, fill=YELLOW if main else None)
        put(inputs, f"C{row}", unit)
        put(inputs, f"D{row}", source, wrap=True)
        REF[key] = f"Inputs!$B${row}"
    row += 1

limits = DataValidation(type="decimal", operator="between", formula1="0", formula2="0.5", showErrorMessage=True,
                        errorTitle="Gap", error="The trading results cover 0% to 50% only.")
inputs.add_data_validation(limits)
limits.add(REF["gap"].split("!")[1].replace("$", ""))

# ---------------------------------------------------------------- Cash flow
put(cash, "A1", "Cash flow, Rs lakh for 1 MW and 2 hours", bold=True, size=14)
put(cash, "A2", "Year 0 is when the battery is built. Money out is in brackets.")
C = {y: L(y + 2) for y in YEARS}                     # year 0 is column B, year 12 is column N
KEY = {}                                             # where each result sits


def line(r, label, start, yearly, bold=False, fmt=MONEY):
    """One row: 'start' is the year 0 formula, 'yearly' makes the formula for years 1 to 12."""
    put(cash, f"A{r}", label, bold=bold)
    for y in YEARS:
        formula = start if y == 0 else yearly(y, C[y], C[y - 1])
        if formula is not None:
            c = put(cash, f"{C[y]}{r}", formula, fmt, bold=bold)
            if bold:
                c.border = LINE


def block(top, title, name, grant, new, first_rows):
    header(cash, top, [title] + [f"Year {y}" for y in YEARS])
    r = top + 1
    put(cash, f"A{r}", "Year number")
    for y in YEARS:
        put(cash, f"{C[y]}{r}", y, "0")
    yr = r
    build = f"{REF['capex']}*{REF['hours']}"
    r = first_rows(r + 1, yr)                        # rows that lead to the income, which is row r - 1
    earn = r - 1
    line(r, "Running cost", None, lambda y, c, p: f"=-{REF['om']}*{build}*(1+{REF['esc']})^({c}${yr}-1)")
    line(r + 1, "New battery", None, lambda y, c, p: f"=IF({c}${yr}={new},-{REF['new_cost']}*{REF['hours']},0)")
    line(r + 2, "Project cost", f"=-{build}", lambda y, c, p: None)
    line(r + 3, "Grant", f"={grant}*{REF['hours']}", lambda y, c, p: None)
    line(r + 4, "Value left at the end", None,
         lambda y, c, p: f"=IF({c}${yr}=12,{REF['salvage']}*{build},0)")
    net = r + 5
    line(net, "Cash each year, no loan or tax", f"=SUM(B{earn}:B{r + 4})",
         lambda y, c, p: f"=SUM({c}{earn}:{c}{r + 4})", bold=True)
    line(net + 1, "Cash so far", f"=B{net}", lambda y, c, p: f"={p}{net + 1}+{c}{net}")
    n = net + 2
    cost0 = f"-($B${r + 2}+$B${r + 3})"               # cost after the grant
    line(n, "Loan left at the end of the year", f"={REF['debt']}*({cost0})",
         lambda y, c, p: f"={p}{n}+{c}{n + 1}+{c}{n + 2}")
    line(n + 1, "Interest added", None, lambda y, c, p: f"={p}{n}*{REF['interest']}")
    line(n + 2, "Loan payment", None, lambda y, c, p: f"=PMT({REF['interest']},12,$B${n})")
    line(n + 3, "Written off for tax", None, lambda y, c, p: f"={REF['dep']}*({cost0})/12")
    line(n + 4, "Tax", None, lambda y, c, p:
         f"=-{REF['tax']}*MAX(0,{c}{earn}+{c}{r}+{c}{r + 1}-{c}{n + 1}-{c}{n + 3})")
    line(n + 5, "Owner's cash, after loan and tax", f"=B{net}+B{n}",
         lambda y, c, p: f"={c}{net}+{c}{n + 2}+{c}{n + 4}", bold=True)
    line(n + 6, "Cash available / loan payment", None,
         lambda y, c, p: f"=({c}{earn}+{c}{r}+{c}{r + 1})/-{c}{n + 2}", fmt="0.00")
    KEY[name] = {"net": net, "so_far": net + 1, "owner": n + 5, "cover": n + 6, "earn": earn,
                 "costs": (r, r + 4), "year": yr}
    return n + 8


def trading_rows(r, yr):
    line(r, "Battery size, part of the 2 hours sold", None, lambda y, c, p:
         f"=MIN(1,(1+{REF['spare']})*(1-{REF['fade']}*({c}${yr}-IF(AND({REF['t_new']}>0,{c}${yr}>{REF['t_new']}),{REF['t_new']},0))))",
         fmt="0.0%")
    line(r + 1, "Trading income", None, lambda y, c, p: f"=({income_at(REF['gap'])})*{REF['avail']}*{c}{r}")
    return r + 2


def contract_rows(r, yr):
    line(r, "Contract income", None, lambda y, c, p: f"={REF['price']}*12")
    return r + 1


top2 = block(4, "TRADING", "trade", REF["t_grant"], REF["t_new"], trading_rows)
block(top2 + 1, "FIXED CONTRACT", "deal", REF["c_grant"], REF["c_new"], contract_rows)

# ---------------------------------------------------------------- What if
put(what_if, "A1", "What changes the answer?", bold=True, size=14)
put(what_if, "A2", "Each row is a full 12-year cash flow, no loan or tax. Green cells follow the Inputs sheet. "
    "Blue cells are the one thing changed. You can type over any of them.")
COLS = ["Case", "Return a year", "Value today, Rs lakh", "Trade or contract", "Project cost, lakh/MWh", "Grant, lakh/MWh",
        "Gap smaller by", "Contract, lakh/MW/month", "New battery in year", "Income in a full year"]
header(what_if, 4, COLS + [f"Year {y}" for y in YEARS])
CASES = [
    ("Trade: main case", "Trade", {}),
    ("Trade: price gap stays as it is today", "Trade", {"G": 0}),
    ("Trade: price gap 40% smaller", "Trade", {"G": 0.4}),
    ("Trade: battery project costs 20% less", "Trade", {"E": f"={REF['capex']}*0.8"}),
    ("Trade: with the same grant as the contract", "Trade", {"F": f"={REF['c_grant']}"}),
    ("Trade: gap as today, and cost 20% less", "Trade", {"G": 0, "E": f"={REF['capex']}*0.8"}),
    ("Contract: main case", "Contract", {}),
    ("Contract: battery project costs 20% less", "Contract", {"E": f"={REF['capex']}*0.8"}),
    ("Contract: pays 3.14 (IEEFA's price for a 12% owner's return)", "Contract", {"H": 3.14}),
    ("Contract: no grant", "Contract", {"F": 0}),
    ("Contract: new battery in year 9", "Contract", {"I": 9}),
]
for r, (label, kind, change) in enumerate(CASES, 5):
    trade_row = kind == "Trade"
    put(what_if, f"A{r}", label, bold="main case" in label)
    put(what_if, f"D{r}", kind)
    defaults = {"E": REF["capex"], "F": REF["t_grant" if trade_row else "c_grant"], "G": REF["gap"],
                "H": REF["price"], "I": REF["t_new" if trade_row else "c_new"]}
    for col, fmt in zip("EFGHI", ("0.0", "0.0", "0%", "0.00", "0")):
        if (col == "G" and not trade_row) or (col == "H" and trade_row):
            continue                                 # does not apply to this choice
        put(what_if, f"{col}{r}", change.get(col, f"={defaults[col]}"), fmt, BLUE if col in change else GREEN)
    put(what_if, f"J{r}", f"=({income_at(f'$G{r}')})*{REF['avail']}" if trade_row else f"=$H{r}*12", "0.0")
    for y in YEARS:
        col = L(11 + y)
        size = f"$E{r}*{REF['hours']}"
        if y == 0:
            f = f"=-{size}+$F{r}*{REF['hours']}"
        else:
            fade = (f"*MIN(1,(1+{REF['spare']})*(1-{REF['fade']}*({y}-IF(AND($I{r}>0,{y}>$I{r}),$I{r},0))))"
                    if trade_row else "")
            f = (f"=$J{r}{fade}-{REF['om']}*{size}*(1+{REF['esc']})^({y}-1)"
                 f"-IF($I{r}={y},{REF['new_cost']}*{REF['hours']},0)")
            if y == 12:
                f += f"+{REF['salvage']}*{size}"
        put(what_if, f"{col}{r}", f, MONEY)
    put(what_if, f"B{r}", f'=IFERROR(IRR(K{r}:W{r},0.02),"none")', PCT, bold=True)
    put(what_if, f"C{r}", f"=K{r}+NPV({REF['rate']},L{r}:W{r})", MONEY, bold=True)

# ---------------------------------------------------------------- Check against IEEFA
put(check, "A1", "Check: do my loan and tax formulas match a published study?", bold=True, size=14)
put(check, "A2", f"IEEFA's example: 250 MW, 500 MWh, Rajasthan, Rs crore. Inputs from {IEEFA}")
for i, (label, value, fmt) in enumerate([
        ("Project cost", 661.05, "0.00"), ("Grant", 135, "0.00"), ("Contract, Rs lakh per MW per month", 2.24, "0.00"),
        ("MW", 250, "0"), ("Yearly running cost", 0.02, "0.0%"), ("Running cost rises by", 0.0525, "0.00%"),
        ("Value left at the end", 0.10, "0%"), ("Loan share", 0.75, "0%"), ("Loan interest", 0.0905, "0.00%"),
        ("Tax", 0.2517, "0.00%"), ("Part written off", 0.90, "0%")], 4):
    put(check, f"A{i}", label)
    put(check, f"B{i}", value, fmt, BLUE)
header(check, 17, ["Rs crore"] + [f"Year {y}" for y in YEARS])
LABELS = ["Year number", "Contract income", "Running cost", "Loan left", "Interest added", "Loan payment", "Tax",
          "Value left at the end", "Owner's cash"]
for r, label in enumerate(LABELS, 18):
    put(check, f"A{r}", label, bold=r == 26)
for y in YEARS:
    c, p = C[y], C.get(y - 1)
    put(check, f"{c}18", y, "0")
    if y == 0:
        put(check, "B21", "=B11*(B4-B5)", MONEY)
        put(check, "B26", "=-(B4-B5)+B21", MONEY, bold=True)
        continue
    for r, f in {19: "=$B$6*12*$B$7/100", 20: f"=-$B$8*$B$4*(1+$B$9)^({c}18-1)", 21: f"={p}21+{c}22+{c}23",
                 22: f"={p}21*$B$12", 23: "=PMT($B$12,12,$B$21)",
                 24: f"=-$B$13*MAX(0,{c}19+{c}20-{c}22-$B$14*($B$4-$B$5)/12)",
                 25: f"=IF({c}18=12,$B$10*$B$4,0)", 26: f"={c}19+{c}20+{c}23+{c}24+{c}25"}.items():
        put(check, f"{c}{r}", f, MONEY, bold=r == 26)
header(check, 28, ["Result", "This sheet", "IEEFA"])
put(check, "A29", "Owner's return a year")
put(check, "B29", "=IRR(B26:N26,-0.1)", "0.00%", bold=True)
put(check, "C29", -0.1391, "0.00%", BLUE)
put(check, "A30", "Lowest cash available / loan payment")
put(check, "B30", "=(N19+N20)/-N23", "0.00", bold=True)
put(check, "C30", 0.80, "0.00", BLUE)

# ---------------------------------------------------------------- Summary
S = "'Cash flow'!"
k_t, k_c = KEY["trade"], KEY["deal"]
put(summary, "A1", "Does buying a battery earn back its cost?", bold=True, size=16)
put(summary, "A2", "1 MW battery that can sell for 2 hours, over 12 years. Change the blue numbers on the Inputs sheet and this page updates.")
put(summary, "A4", f'="Trading, with a price gap "&TEXT({REF["gap"]},"0%")&" smaller than today, "&IF(B9>=0,"earns back its cost","does not earn back its cost")'
    f'&IF(B11>=0," and beats",IF(B9>=0," but"," and")&" falls short of")&" the "&TEXT({REF["rate"]},"0%")&" return wanted."', bold=True, size=12)
put(summary, "A5", f'="The fixed contract, at Rs "&TEXT({REF["price"]},"0.00")&" lakh per MW per month, "&IF(C9>=0,"earns back its cost","does not earn back its cost")'
    f'&IF(C11>=0," and beats",IF(C9>=0," but"," and")&" falls short of")&" the "&TEXT({REF["rate"]},"0%")&" return wanted."', bold=True, size=12)
header(summary, 7, ["Rs lakh", "Trading", "Fixed contract", "What it means"])


def cells(key, row_name, a="B", b="N"):
    return f"{S}${a}${key[row_name]}:${b}${key[row_name]}"


def pv(rng):
    return f"NPV({REF['rate']},{rng})"


rows = [
    ("Cost after the grant", lambda k: f"=-{S}B{k['net']}", MONEY, "Paid in year 0"),
    ("Cash left after 12 years", lambda k: f"={S}N{k['so_far']}", MONEY, "All money in, minus all money out"),
    ("Return a year (IRR)", lambda k: f'=IFERROR(IRR({cells(k, "net")},0.02),"none")', PCT,
     "The yearly interest rate the project earns on its cost. No loan or tax."),
    ("Value today (NPV)", lambda k: f"={S}B{k['net']}+{pv(cells(k, 'net', 'C'))}", MONEY,
     "What the project is worth now, after earning the return wanted. Below zero: do not build."),
    ("Year the cost is earned back", lambda k: f'=IF(COUNTIF({cells(k, "so_far")},">=0")=0,"never",COUNTIF({cells(k, "so_far")},"<0"))', "0",
     "First year when the cash so far is above zero"),
    ("Owner's return, with loan and tax", lambda k: f'=IF(SUM({cells(k, "owner")})<=0,"loses money",IRR({cells(k, "owner")},0.05))', PCT,
     "Return on the part the owner pays (25%), after loan payments and tax"),
    ("Lowest cash available / loan payment", lambda k: f"=MIN({cells(k, 'cover', 'C')})", "0.00",
     "Below 1.00, the battery's cash cannot pay the loan that year"),
]
for r, (label, f, fmt, meaning) in enumerate(rows, 8):
    put(summary, f"A{r}", label)
    put(summary, f"B{r}", f(k_t), fmt, GREEN, bold=True)
    put(summary, f"C{r}", f(k_c), fmt, GREEN, bold=True)
    put(summary, f"D{r}", meaning)
    for col in "BC":
        summary[f"{col}{r}"].alignment = Alignment(horizontal="right")

header(summary, 16, ["What would be needed", "To earn back the cost", "To earn the return wanted", "Compare with"])
a, b = k_t["costs"]
trade_out = f"SUM({S}$B${a}:$N${b})"
trade_out_pv = f"(SUM({S}$B${a}:$B${b})+" + "+".join(pv(f"{S}$C${r}:$N${r}") for r in (a, a + 1, b)) + ")"
size = f"{S}$C${k_t['earn'] - 1}:$N${k_t['earn'] - 1}"
a, b = k_c["costs"]
deal_out = f"SUM({S}$B${a}:$N${b})"
deal_out_pv = f"(SUM({S}$B${a}:$B${b})+" + "+".join(pv(f"{S}$C${r}:$N${r}") for r in (a, a + 1, b)) + ")"
put(summary, "A17", "Trading cash a year, new battery, Rs lakh per MW")
put(summary, "B17", f"=-{trade_out}/(SUM({size})*{REF['avail']})", "0.0", bold=True)
put(summary, "C17", f"=-{trade_out_pv}/({pv(size)}*{REF['avail']})", "0.0", bold=True)
put(summary, "D17", "=\"The last 12 months gave \"&TEXT('Trading income'!B5,\"0.0\")&\", before stops for repair\"")
put(summary, "A18", "So the daily price gap can shrink by at most")
for col in "BC":
    k = f"MIN(5,MATCH({col}17,{INCOME},-1))"
    put(summary, f"{col}18", f"=IF({col}17>INDEX({INCOME},1),\"must grow\",IF({col}17<INDEX({INCOME},6),\"over 50%\","
        f"INDEX({GAP},{k})+(INDEX({INCOME},{k})-{col}17)/(INDEX({INCOME},{k})-INDEX({INCOME},{k}+1))*0.1))", "0%", bold=True)
put(summary, "D18", f'="The main case assumes "&TEXT({REF["gap"]},"0%")')
put(summary, "A19", "Contract price, Rs lakh per MW per month")
put(summary, "B19", f"=-{deal_out}/144", "0.00", bold=True)
put(summary, "C19", f"=-{deal_out_pv}/(12*-PV({REF['rate']},12,1))", "0.00", bold=True)
put(summary, "D19", f'="The Gujarat contract pays "&TEXT({REF["price"]},"0.00")')
for r in (17, 18, 19):
    for col in "BC":
        summary[f"{col}{r}"].alignment = Alignment(horizontal="right")

put(summary, "A21", "Not included: land, GST on trading, state network charges, falling battery prices later on, and income from other markets.")
put(summary, "A22", "Colours: blue = a number you can change, black = a formula, green = a formula that reads another sheet.")

chart = LineChart()
chart.title = "Cash so far, Rs lakh (no loan or tax)"
for key, name, color in ((k_t, "Trading", "257DE0"), (k_c, "Fixed contract", "F47230")):
    chart.add_data(Reference(cash, min_col=1, max_col=14, min_row=key["so_far"]), from_rows=True, titles_from_data=True)
    s = chart.series[-1]
    s.tx.strRef = None
    s.tx.v = name
    s.graphicalProperties.line.solidFill = color
    s.graphicalProperties.line.width = 28000
    s.smooth = False
chart.set_categories(Reference(cash, min_col=2, max_col=14, min_row=k_t["year"]))
chart.x_axis.title, chart.y_axis.title = "Year", None
chart.x_axis.delete = chart.y_axis.delete = False
chart.x_axis.tickLblPos = "low"
chart.y_axis.number_format = "#,##0"
chart.legend.position = "b"
chart.legend.overlay = chart.title.overlay = chart.x_axis.title.overlay = False
chart.roundedCorners = False
chart.height, chart.width = 8.5, 20
summary.add_chart(chart, "A24")

# ---------------------------------------------------------------- Widths and views
for sheet, widths in ((summary, {"A": 46, "B": 22, "C": 24, "D": 72}), (inputs, {"A": 42, "B": 11, "C": 25, "D": 95}),
                      (cash, {"A": 40, **{C[y]: 10 for y in YEARS}}), (check, {"A": 40, **{C[y]: 10 for y in YEARS}}),
                      (trading, {"A": 20, "B": 30, "C": 20}),
                      (what_if, {"A": 56, **{L(i): 13 for i in range(2, 11)}, **{L(11 + y): 9 for y in YEARS}})):
    for col, w in widths.items():
        sheet.column_dimensions[col].width = w
    sheet.sheet_view.showGridLines = False
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth, sheet.page_setup.fitToHeight = 1, 0
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
for sheet, col, rows_used in ((summary, "D", range(8, 20)), (inputs, "C", range(5, 40)), (what_if, "D", range(5, 20))):
    for r in rows_used:                              # a little space between a number and the text after it
        if sheet[f"{col}{r}"].value and not sheet[f"{col}{r}"].fill.fgColor.rgb == "00DCE6F1":
            sheet[f"{col}{r}"].alignment = Alignment(indent=1, vertical="top")
what_if.row_dimensions[4].height = 42
cash.freeze_panes, what_if.freeze_panes, inputs.freeze_panes = "B4", "B5", "A5"
book.save(OUT)
print("Saved", OUT)
