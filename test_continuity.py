import unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from vision import train,classify,features,save_templates,load_templates
from continuity import anchored_costs,adapt_templates
from tracker import Observation
from tempfile import TemporaryDirectory

class ContinuityTests(unittest.TestCase):
 def setUp(self):
  path=Path(__file__).with_name('fixtures')
  self.white=Image.open(path/'white.png').convert('RGB')
  self.black=Image.open(path/'black.png').convert('RGB')
  self.a=list('r.bqkbnr'+'pp.p.ppp'+'..n.p...'+'........'+'...QP...'+'.....N..'+'PPP..PPP'+'RNB.KB.R')
  self.b=list('R.BKQ.NR'+'PPPP.PPP'+'..N.....'+'..B.P...'+'....p...'+'.....n..'+'pppp.ppp'+'rnbkqb.r')
  self.t=train(self.white,self.a)
 def test_independent_screenshot_black(self):
  labels,cost=classify(self.black,self.t)
  self.assertEqual([labels[i] for i in cost.argmin(axis=1)],self.b)
 def test_anchor_unchanged(self):
  labels,cost,n=anchored_costs(self.black,self.t,self.black,self.b)
  self.assertEqual(n,64);self.assertEqual([labels[i] for i in cost.argmin(axis=1)],self.b)
 def test_changed_square_not_locked(self):
  # Replace a black knight with an empty tile from the same background color.
  im=self.black.copy();i=45;j=27
  box=lambda k:(k%8*40,k//8*40,k%8*40+40,k//8*40+40)
  # choose a known empty dark square
  j=35 if (35//8+35%8)%2==(i//8+i%8)%2 else 34
  # use a known empty square of same parity
  j=next(k for k,p in enumerate(self.b) if p=='.' and (k//8+k%8)%2==(i//8+i%8)%2)
  im.paste(self.black.crop(box(j)),box(i)[:2]);labels,cost,n=anchored_costs(im,self.t,self.black,self.b)
  self.assertLess(n,64);self.assertEqual(labels[cost[i].argmin()],'.')
 def test_partial_templates_roundtrip(self):
  with TemporaryDirectory() as d:
   p=Path(d)/'t.npz';t={k:self.t[k] for k in '.Kk'};save_templates(p,t,True);loaded,flip=load_templates(p);self.assertTrue(flip);self.assertEqual(set(loaded),set(t))
   labels,cost=classify(self.black,loaded);o=Observation(labels,cost);self.assertIn('Q',o.lookup);self.assertFalse(o.acceptable(o.measure(self.b)))
 def test_adaptation_keeps_original(self):
  t=adapt_templates(self.t,self.black,self.b)
  for p,v in self.t.items():
   for i in range(min(4,len(v))):np.testing.assert_array_equal(t[p][i],v[i])
