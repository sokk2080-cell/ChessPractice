import unittest
from PIL import Image,ImageDraw
from gridfit import fit_grid
from vision import calibration_ok,white_at_bottom,train,classify
from pathlib import Path
import numpy as np

class GridTests(unittest.TestCase):
    def test_exact(self):
        im=Image.new('RGB',(320,320));d=ImageDraw.Draw(im)
        for r in range(8):
            for c in range(8): d.rectangle((c*40,r*40,c*40+39,r*40+39),fill=['#eeeeca','#70a460'][(r+c)%2])
        self.assertEqual(fit_grid(im),(0,0,320,320))
    def test_asymmetric_frame(self):
        im=Image.new('RGB',(352,350),'#63432a');d=ImageDraw.Draw(im)
        for r in range(8):
            for c in range(8): d.rectangle((12+c*40,16+r*40,51+c*40,55+r*40),fill=['#eeeeca','#70a460'][(r+c)%2])
        self.assertEqual(fit_grid(im),(12,16,332,336))
    def test_no_grid(self):
        im=Image.new('RGB',(320,320),'#aaaaaa');self.assertEqual(fit_grid(im),(0,0,320,320));self.assertFalse(calibration_ok(im))

def screenshot(path):
    im=Image.open(path).convert('RGB').crop((42,35,362,355)); labels=list('rnbqkbnr'+'pppppppp'+'.'*32+'PPPPPPPP'+'RNBQKBNR')
    box=fit_grid(im); assert all(abs(a-b)<=3 for a,b in zip(box,(5,5,316,316))),box
    crop=im.crop(box); assert calibration_ok(crop); assert white_at_bottom(crop)
    t=train(crop,labels); names,cost=classify(crop,t);assert [names[j] for j in cost.argmin(axis=1)]==labels
    print('Realistic framed screenshot: crop',box,'calibration passed, 64/64 same-image classifications.')
    for size in (240,480,640):
        resized=im.resize((size,size),Image.Resampling.BILINEAR); b=fit_grid(resized); c=resized.crop(b); assert calibration_ok(c),(size,b);assert white_at_bottom(c)
    # Flip upright piece cells rather than rotating the image upside down.
    a=crop.resize((320,320)); f=Image.new('RGB',a.size)
    for i in range(64):
        x,y=i%8*40,i//8*40;j=63-i;f.paste(a.crop((x,y,x+40,y+40)),(j%8*40,j//8*40))
    assert calibration_ok(f);assert not white_at_bottom(f)
    names,cost=classify(f,train(f,labels[::-1]));assert [names[j] for j in cost.argmin(axis=1)]==labels[::-1]
    print('Three resized screenshot calibrations and flipped realistic-piece calibration passed.')
if __name__=='__main__':
    import sys
    if len(sys.argv)>1:screenshot(sys.argv.pop(1))
    unittest.main()
