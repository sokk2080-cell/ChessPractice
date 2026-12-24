"""Opening calibration from a fresh board or the first one/two half-moves."""
import numpy as np
from vision import features

def occupancy(im):
    return features(im).reshape(64,-1,3)[:,:,0].mean(axis=1)

def opening_match(im, candidates, expected):
    """Find an unambiguous occupancy pattern; candidates carry real legal state.
    Starting positions and the first two plies have 32 pieces and no captures.
    Reject if the distinction between empty and occupied squares is too weak.
    """
    v=occupancy(im); order=np.argsort(v)
    empty,occupied=v[order[31]],v[order[32]]
    if occupied-empty < .009 or np.median(v[order[32:]]) < .035:
        return None
    present=np.zeros(64,dtype=bool);present[order[32:]]=True
    matches=[b for b in candidates if np.array_equal(present,[s!='.' for s in expected(b)])]
    return matches[0] if len(matches)==1 else None

def opening_candidates(board, depth=2):
    yield board
    if depth:
        for move in board.legal_moves:
            child=board.copy();child.push(move)
            yield from opening_candidates(child,depth-1)
