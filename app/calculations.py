from decimal import Decimal, ROUND_HALF_UP
from math import comb
TOTAL = 50_063_860

def calculate(participants, minimum, maximum, prices, sizes):
    prices={int(k):Decimal(str(v)) for k,v in prices.items()}
    sizes=sorted(sizes)
    budgets={'minimo':participants*minimum,'medio':participants*(minimum+maximum)/2,'maximo':participants*maximum}
    results=[]
    for band,budget in budgets.items():
        variants=[('tamanho_'+str(n),[x for x in sizes if x<=n]) for n in sizes]
        if len(sizes)>1:variants.append(('mista',sizes))
        for strategy,allowed in variants:
            counts={n:0 for n in range(6,10)}
            required=sum((prices[n] for n in allowed),Decimal(0)) if strategy=='mista' else Decimal(0)
            available=budget>=required
            remaining=budget
            if available:
                if strategy=='mista':
                    for n in allowed:counts[n]=1;remaining-=prices[n]
                for n in reversed(allowed):
                    count=int(remaining//prices[n]);counts[n]+=count;remaining-=count*prices[n]
            combinations=sum(counts[n]*comb(n,6) for n in range(6,10))
            covered=min(combinations,TOTAL)
            probability=Decimal(covered)/Decimal(TOTAL)
            denominator=int((Decimal(TOTAL)/covered).quantize(Decimal('1'),rounding=ROUND_HALF_UP)) if covered else None
            results.append(dict(budget_type=band,strategy=strategy,budget=budget,**{f'bets_{n}':counts[n] for n in counts},combinations=combinations,used=budget-remaining,balance=remaining,probability=probability,denominator=denominator,available=available,required=required,allowed=allowed))
    return results
