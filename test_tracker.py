import unittest
import numpy as np
from tracker import Observation,reconcile
from evaluation import evaluation_text

# Small deterministic state graph to test search independently of python-chess.
# Full legal chess integration is in test_chess.py.
class Node:
    def __init__(self,states,edges,index=0,stack=()):
        self.states=states;self.edges=edges;self.index=index;self.move_stack=list(stack)
    def fen(self,**kwargs):return str(self.index)
    @property
    def legal_moves(self):return self.edges.get(self.index,[])
    def copy(self):return Node(self.states,self.edges,self.index,self.move_stack)
    def push(self,m):self.index=m;self.move_stack.append(m)
    def symbols(self):return self.states[self.index]

def observation(symbols, ambiguity=None):
    labels=['.','P','p','N','n','K','k']
    costs=np.full((64,len(labels)),.07)
    for i,p in enumerate(symbols):costs[i,labels.index(p)]=.001
    if ambiguity:
        i,p=ambiguity;costs[i,labels.index(p)]=.0005
    return Observation(labels,costs)

class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.states=[];self.edges={}
        # 48 unique positions, separated by two confidently changed squares.
        for i in range(48):
            symbols=['.']*64;symbols[0]='K';symbols[63]='k';symbols[1+i]='N';symbols[60]='p';self.states.append(symbols)
            if i<47:self.edges[i]=[i+1]
        self.start=Node(self.states,self.edges)
    def test_long_sequence(self):
        for flip in (False,True):
            b=self.start.copy();expected=lambda b: b.symbols()[::-1] if flip else b.symbols()
            for i in range(1,48):
                symbols=self.states[i][::-1] if flip else self.states[i]
                b,_=reconcile(b,observation(symbols),expected)
                self.assertIsNotNone(b);self.assertEqual(b.index,i)
    def test_skip_four(self):
        b,msg=reconcile(self.start,observation(self.states[4]),lambda b:b.symbols())
        self.assertEqual(b.index,4);self.assertIn('4 half-move',msg)
    def test_ambiguous_square(self):
        b,_=reconcile(self.start,observation(self.states[1],(60,'P')),lambda b:b.symbols())
        self.assertEqual(b.index,1)
    def test_reject_contradiction(self):
        s=self.states[1].copy();s[25]='p'
        b,_=reconcile(self.start,observation(s),lambda b:b.symbols())
        self.assertIsNone(b)
    def test_recover_after_bad_frame(self):
        s=self.states[1].copy();s[25]='p'
        self.assertIsNone(reconcile(self.start,observation(s),lambda b:b.symbols())[0])
        self.assertEqual(reconcile(self.start,observation(self.states[2]),lambda b:b.symbols())[0].index,2)
    def test_equal_candidates(self):
        self.states[2]=self.states[1].copy();self.edges[0]=[1,2]
        b,_=reconcile(self.start,observation(self.states[1]),lambda b:b.symbols())
        self.assertIsNone(b)
    def test_eval(self):
        self.assertEqual(evaluation_text(0)[1],50)
        self.assertIn('White better',evaluation_text(130)[0]);self.assertGreater(evaluation_text(130)[1],50)
        self.assertIn('Black better',evaluation_text(-240)[0]);self.assertLess(evaluation_text(-240)[1],50)
        self.assertEqual(evaluation_text(None,-3),('Black mate in 3',0))
        self.assertEqual(evaluation_text(None,2),('White mate in 2',100))
if __name__=='__main__':unittest.main()
