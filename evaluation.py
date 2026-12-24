import math

def evaluation_text(cp=None, mate=None):
    if mate is not None:
        if mate == 0: return 'Checkmate', 50
        color='White' if mate>0 else 'Black'
        return f'{color} mate in {abs(mate)}', 100 if mate>0 else 0
    if cp is None: return 'Evaluation unavailable',50
    # Display bar as a visual advantage indicator, NOT an actual win probability.
    pct=100/(1+math.exp(-max(-2000,min(2000,cp))/250))
    leader='Equal' if abs(cp)<25 else ('White better' if cp>0 else 'Black better')
    return f'{cp/100:+.2f}  ·  {leader}',pct
