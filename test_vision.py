import unittest
import numpy as np
from PIL import Image,ImageDraw
from vision import *

class Tests(unittest.TestCase):
 def test_mapping(self):
  for flipped in (False,True):
   self.assertEqual(len({square_index(i,flipped) for i in range(64)}),64)
   for i in range(64):self.assertEqual(display_index(square_index(i,flipped),flipped),i)
  self.assertEqual(square_index(0,False),56)
  self.assertEqual(square_index(0,True),7)
  self.assertEqual(display_index(12,False),52)
  self.assertEqual(display_index(12,True),11)
 def test_turn(self):
  for player in ('White','Black'):
   for turn in (True,False):self.assertEqual(player_turn(turn,player),turn==(player=='White'))
 def test_synthetic_start(self):
  for flipped in (False,True):
   im=Image.new('RGB',(384,384));d=ImageDraw.Draw(im);labels=[]
   ranks=['RNBQKBNR','PPPPPPPP','........','........','........','........','pppppppp','rnbqkbnr']; symbols='PNBRQK'
   for i in range(64):
    sq=square_index(i,flipped);p=ranks[sq//8][sq%8];labels.append(p);x=i%8*48;y=i//8*48
    d.rectangle((x,y,x+47,y+47),fill='#779556' if (i//8+i%8)%2 else '#eeeed2')
    if p!='.':
     n=symbols.index(p.upper());d.rectangle((x+10,y+12,x+16+n*3,y+35),fill='#eeeeee' if p.isupper() else '#333333',outline='#111111')
   self.assertEqual(white_at_bottom(im),not flipped)
   names,cost=classify(im,train(im,labels));self.assertEqual([names[j] for j in cost.argmin(axis=1)],labels)

def screenshot_test(path):
 im=Image.open(path).convert('RGB').crop((78,57,854,833)); labels=list('r.bqkbnr'+'pp.p.ppp'+'..n.p...'+'........'+'...QP...'+'.....N..'+'PPP..PPP'+'RNB.KB.R')
 # Each piece remains upright when the board is flipped.
 flipped=Image.new('RGB',im.size);n=97
 for i in range(64):
  x=i%8*n;y=i//8*n;j=63-i;flipped.paste(im.crop((x,y,x+n,y+n)),(j%8*n,j//8*n))
 templates=train(im,labels)
 for img,expected in [(im,labels),(flipped,labels[::-1])]:
  names,cost=classify(img,templates);observed=[names[j] for j in cost.argmin(axis=1)]; assert observed==expected,(observed,expected)
 f=features(im); tested=0
 for i,p in enumerate(labels):
  if labels.count(p)<2:continue
  others={}
  for j,l in enumerate(labels):
   if j!=i:others.setdefault(l,[]).append(f[j])
  scores={l:min(np.mean((f[i]-a)**2) for a in v) for l,v in others.items()}
  assert min(scores,key=scores.get)==p,(i,p,scores);tested+=1
 assert white_at_bottom(im) and not white_at_bottom(flipped)
 print('Screenshot regression: 64/64 original and flipped with same-image templates; '+str(tested)+' held-out squares correct.')
if __name__=='__main__':
 import sys
 if len(sys.argv)>1:screenshot_test(sys.argv.pop(1))
 unittest.main()
