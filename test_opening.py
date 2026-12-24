import unittest
import tempfile
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from opening import opening_match,opening_candidates
from vision import train,save_templates,load_templates,classify,white_at_bottom
from tracker import Observation,reconcile
from test_tracker import Node,observation

START=list('rnbqkbnr'+'pppppppp'+'.'*32+'PPPPPPPP'+'RNBQKBNR')
def moved(labels,a,b):
    p=labels.copy();p[b]=p[a];p[a]='.';return p
E4=moved(START,52,36); C5=moved(E4,10,26)

def synthetic(labels):
    im=Image.new('RGB',(384,384));d=ImageDraw.Draw(im)
    for i,p in enumerate(labels):
        x,y=i%8*48,i//8*48
        d.rectangle((x,y,x+47,y+47),fill=['#eeeed2','#779556'][(i//8+i%8)%2])
        if p!='.':
            n='pnbrqk'.index(p.lower())
            d.rectangle((x+10,y+9,x+19+n*3,y+38),fill='#fafafa' if p.isupper() else '#333333',outline='#111111')
    return im

class OpeningTests(unittest.TestCase):
    def test_opening_after_first_and_second_move_both_orientations(self):
        for flip in (False,True):
            candidates=[p[::-1] if flip else p for p in (START,E4,C5)]
            for labels in candidates:
                im=synthetic(labels)
                self.assertEqual(opening_match(im,candidates,lambda x:x),labels)
                self.assertEqual(white_at_bottom(im),not flip)
                self.assertEqual(len(train(im,labels)),13)
    def test_ambiguity_rejected(self):
        self.assertIsNone(opening_match(synthetic(E4),[E4,E4],lambda x:x))
    def test_incomplete_board_rejected(self):
        p=START.copy();p[0]='.'
        self.assertIsNone(opening_match(synthetic(p),[START,E4,C5],lambda x:x))
    def test_cached_templates(self):
        for flip in (False,True):
            labels=START[::-1] if flip else START;im=synthetic(labels);t=train(im,labels)
            with tempfile.TemporaryDirectory() as td:
                path=Path(td)/'cache.npz';save_templates(path,t,flip);got,orientation=load_templates(path)
                self.assertEqual(orientation,flip)
                names,c=classify(im,got);self.assertEqual([names[j] for j in c.argmin(axis=1)],labels)
    def test_recover_six_and_after_bad_frame(self):
        states=[];edges={}
        for i in range(13):
            p=['.']*64;p[0]='K';p[-1]='k';p[i+1]='N';states.append(p)
            if i<12:edges[i]=[i+1]
        b=Node(states,edges);expected=lambda x:x.symbols()
        bad=states[5].copy();bad[30]='p'
        self.assertIsNone(reconcile(b,observation(bad),expected)[0])
        b,_=reconcile(b,observation(states[6]),expected);self.assertEqual(b.index,6)
        b,_=reconcile(b,observation(states[12]),expected);self.assertEqual(b.index,12)
    def test_timeout_returns_without_position(self):
        b=Node([START,E4],{0:[1]})
        # Force the search path instead of relying on the opening data's labels.
        p=['.']*64;p[0]='K';p[63]='k';q=p.copy();q[1]='N';b=Node([p,q],{0:[1]})
        self.assertIsNone(reconcile(b,observation(q),lambda x:x.symbols(),time_budget=-1)[0])

if __name__=='__main__':unittest.main()
