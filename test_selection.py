import unittest
from PIL import Image, ImageChops
from selection import Selection, crop_screen

class SelectionTests(unittest.TestCase):
 def test_scaled_selection(self):
  for w,h in [(1920,1080),(2560,1440),(3840,2160)]:
   for factor in (1,2,4):
    m=Selection(w,h,w//factor,h//factor)
    self.assertEqual(m.box((100//factor,120//factor),(900//factor,920//factor)),(100,120,900,920))
 def test_negative_monitor_origin_and_reverse_drag(self):
  m=Selection(3840,1080,1920,540,-1920,0)
  self.assertEqual(m.box((450,460),(50,60)),(-1820,120,-1020,920))
 def test_clamping(self):
  m=Selection(800,800,400,400)
  self.assertEqual(m.box((-4,-5),(402,405)),(0,0,800,800))
 def test_reject_invalid(self):
  m=Selection(1920,1080,960,540)
  for a,b in [((10,20),(11,21)),((0,0),(400,200))]:
   with self.assertRaises(ValueError):m.box(a,b)
 def test_crop_with_origin(self):
  im=Image.new('RGB',(800,600),'red');im.paste('blue',(100,150,500,550))
  box=Selection(800,600,400,300,-800,-200).box((50,75),(250,275))
  out=crop_screen(im,(-800,-200),box)
  self.assertEqual(out.size,(400,400));self.assertEqual(out.getextrema(),((0,0),(0,0),(255,255)))
  with self.assertRaises(ValueError):crop_screen(im,(-800,-200),(-801,0,-300,400))
 def test_real_screenshot(self):
  # Optional fixture from previous user screenshot; not shipped in ZIP.
  import os
  p=os.getenv('CHESS_SCREENSHOT')
  if not p:self.skipTest('No external screenshot fixture')
  im=Image.open(p).convert('RGB'); m=Selection(im.width,im.height,im.width,im.height,-200,40)
  crop=crop_screen(im,(-200,40),m.box((78,57),(854,833)))
  self.assertEqual(crop.size,(776,776));self.assertIsNone(ImageChops.difference(crop,im.crop((78,57,854,833))).getbbox())
if __name__=='__main__':unittest.main()
