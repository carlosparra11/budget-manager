# Interpretation of `data/analysis_sample.csv`

These figures come from `python -m budget_manager analyse data/analysis_sample.csv` (25 valid transactions, January–March 2026).

**Finding 1: housing dominates spending.** Housing totals **2,550.00 EUR** (3 × 850.00), which is **75.38 %** of all EUR expenses.
The denominator is 3,382.80 EUR, the sum of every valid EUR expense.
The next category, food, is only 317.15 EUR (9.38 %), even though it has the most transactions (5).
So the most frequent category is not the most expensive one.

**Finding 2: the EUR balance is positive every month but fell after January.** The monthly EUR balance was
**1,263.95 EUR** in 2026-01, **798.75 EUR** in 2026-02 and **854.50 EUR** in 2026-03.
January includes 300.00 EUR of freelance income. February has the highest expenses (1,201.25 EUR) because of utilities (95.75 EUR) and entertainment (64.00 EUR).
The overall EUR balance for the three months is 2,917.20 EUR.

**Limitation.** The dataset is small and invented: three months and only three USD transactions.
The USD figures (for example, `other` = 92 % of USD expenses) rest on just 250.00 USD of spending, so they say very little.
Also, because currencies are not converted, there is no single "total savings" figure across EUR and USD.
