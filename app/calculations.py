from decimal import Decimal, ROUND_HALF_UP
TOTAL = 50_063_860

def calculate(participants, minimum, maximum, price):
    budgets = {'minimo': participants * minimum, 'medio': participants * (minimum + maximum) / 2, 'maximo': participants * maximum}
    results=[]
    for band, budget in budgets.items():
        for strategy in ('simples','sete','oito','mista'):
            available = strategy != 'mista' or budget >= 36 * price
            a=b=c=0
            if available:
                units = int(budget // price)
                if strategy == 'simples': a=units
                elif strategy == 'sete': b, a = divmod(units, 7)
                elif strategy == 'oito':
                    c, rem = divmod(units, 28); b, a = divmod(rem, 7)
                else:
                    c, rem = divmod(units - 36, 28); b, a = divmod(rem, 7)
                    a += 1; b += 1; c += 1
            combinations = a + 7*b + 28*c
            # Distinct outcomes cannot exceed the sample space.
            covered = min(combinations, TOTAL)
            probability = Decimal(covered) / Decimal(TOTAL)
            denominator = int((Decimal(TOTAL) / covered).quantize(Decimal('1'), rounding=ROUND_HALF_UP)) if covered else None
            used = price * combinations
            results.append(dict(budget_type=band, strategy=strategy, budget=budget, bets_6=a, bets_7=b, bets_8=c, combinations=combinations, used=used, balance=budget-used, probability=probability, denominator=denominator, available=available))
    return results
