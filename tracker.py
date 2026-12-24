"""Bounded legal-position search. Never infer turn from board orientation."""
import numpy as np
import time

class Observation:
    def __init__(self, labels, costs):
        self.labels=list(labels); self.lookup={p:i for i,p in enumerate(labels)}
        self.costs=np.asarray(costs,dtype=float); self.rows=np.arange(64)
        # Mid-game calibration may not contain captured piece types.
        for p in '.PNBRQKpnbrqk':
            if p not in self.lookup:
                self.lookup[p]=len(self.labels); self.labels.append(p)
                self.costs=np.column_stack((self.costs,np.full(64,1.0)))
        self.floor=self.costs.min(axis=1); self.regret=self.costs-self.floor[:,None]
        self.observed=self.costs.argmin(axis=1)
        c=np.sort(self.costs,axis=1); self.margin=c[:,1]-c[:,0]
    def measure(self,symbols):
        ids=np.fromiter((self.lookup[p] for p in symbols),dtype=np.intp,count=64)
        r=self.regret[self.rows,ids]; cost=self.costs[self.rows,ids]
        return float(r.sum()),int(np.count_nonzero(r>.008)),float(cost.mean()),float(cost.max())
    def acceptable(self,metric):
        regret,hard,mean,peak=metric
        return hard==0 and regret<=.024 and mean<=.045 and peak<=.15
    def confidence_gap(self,a,b):return b[0]-a[0]
    def symbols(self):return [self.labels[i] for i in self.observed]

def reconcile(board,observation,expected,max_depth=6,beam_width=48,time_budget=1.5):
    """Search increasingly deep legal continuations, retaining history.
    Equivalent move orders with the same rule-relevant FEN are still ambiguous
    if counters differ. Never silently choose a different turn or castling right.
    """
    deadline=time.monotonic()+time_budget
    def item(b):return observation.measure(expected(b)),b
    def state(b):return b.fen(en_passant='fen')
    def ranked(items):
        unique={}
        for metric,b in items:
            k=state(b)
            if k not in unique or metric<unique[k][0]:unique[k]=(metric,b)
        return sorted(unique.values(),key=lambda x:x[0])
    initial=item(board)
    # Exactly matching the current placement is not evidence that a move happened.
    if observation.acceptable(initial[0]) and initial[0][0]<1e-8:
        return board,'Confirmed'
    frontier=[initial];seen=[initial]
    for depth in range(1,max_depth+1):
        next_items=[]
        for _,parent in frontier:
            for move in parent.legal_moves:
                if time.monotonic()>deadline:return None,'Recovery search timed out — retrying'
                child=parent.copy();child.push(move);next_items.append(item(child))
        if not next_items:break
        ordered=ranked(seen+next_items); metric,b=ordered[0]
        if observation.acceptable(metric) and (len(ordered)==1 or observation.confidence_gap(metric,ordered[1][0])>=.006):
            count=len(b.move_stack)-len(board.move_stack)
            return b,'Confirmed' if count==0 else f'Recovered {count} half-move(s)'
        frontier=ranked(next_items)[:beam_width];seen=ordered[:beam_width*2]
    return None,'Uncertain recognition — board not confirmed'
