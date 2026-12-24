import unittest
import chess
from vision import square_index, display_index, player_turn
class ChessTests(unittest.TestCase):
 def test_turn_sequence(self):
  for flipped in (False,True):
   b=chess.Board()
   for uci in ('e2e4','c7c5','g1f3','d7d6','d2d4','c5d4'):
    m=chess.Move.from_uci(uci);self.assertIn(m,b.legal_moves)
    self.assertTrue(player_turn(b.turn,'White' if b.turn else 'Black'))
    for sq in (m.from_square,m.to_square):self.assertEqual(square_index(display_index(sq,flipped),flipped),sq)
    b.push(m)
    self.assertTrue(player_turn(b.turn,'White' if b.turn else 'Black'))
 def test_illegal_move(self):
  b=chess.Board('r1bqkbnr/pp1p1ppp/2n1p3/8/3QP3/5N2/PPP2PPP/RNB1KB1R w KQkq - 0 1')
  self.assertNotIn(chess.Move.from_uci('d4h8'),b.legal_moves)

# Integration tests to run on the Windows machine after install.bat.
import numpy as np
import random
from tracker import Observation,reconcile

def expected(b,flip):
 return [b.piece_at(square_index(i,flip)).symbol() if b.piece_at(square_index(i,flip)) else '.' for i in range(64)]

def exact_observation(b,flip):
 labels=list('.PNBRQKpnbrqk'); costs=np.full((64,len(labels)),.07)
 for i,p in enumerate(expected(b,flip)):costs[i,labels.index(p)]=.001
 return Observation(labels,costs)

class LegalTrackingTests(unittest.TestCase):
 def test_long_legal_games(self):
  for flip in (False,True):
   rng=random.Random(44);actual=chess.Board();tracked=actual.copy()
   for _ in range(80):
    if actual.is_game_over():break
    actual.push(rng.choice(list(actual.legal_moves)))
    tracked,_=reconcile(tracked,exact_observation(actual,flip),lambda b:expected(b,flip))
    self.assertIsNotNone(tracked);self.assertEqual(tracked.fen(),actual.fen())
 def test_special_moves(self):
  for fen,move in [('r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1','e1g1'),('4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1','e5d6'),('4k3/P7/8/8/8/8/8/4K3 w - - 0 1','a7a8q')]:
   for flip in (False,True):
    b=chess.Board(fen);target=b.copy();target.push_uci(move)
    got,_=reconcile(b,exact_observation(target,flip),lambda b:expected(b,flip))
    self.assertIsNotNone(got);self.assertEqual(got.fen(),target.fen())

if __name__=='__main__':unittest.main()

# Extra full-library tests, run after installing python-chess.
from opening import opening_match, opening_candidates
from test_opening import synthetic
class OpeningIntegrationTests(unittest.TestCase):
 def test_actual_legal_openings(self):
  candidates=list(opening_candidates(chess.Board(),2))
  for flip in (False,True):
   for moves in [(),('e2e4',),('e2e4','c7c5'),('g1f3','g8f6')]:
    b=chess.Board()
    for m in moves:b.push_uci(m)
    exp=lambda p:expected(p,flip)
    match=opening_match(synthetic(exp(b)),candidates,exp)
    self.assertIsNotNone(match);self.assertEqual(match.fen(),b.fen())
