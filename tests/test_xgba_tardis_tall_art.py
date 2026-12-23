import sys,tempfile,unittest
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_tardis_tall_art import tall_art
class TestTall(unittest.TestCase):
 def test_no_resample_and_bottom_anchor(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'art.png';a=Image.new('RGBA',(32,48));a.putpixel((8,4),(12,34,56,255));a.putpixel((24,39),(123,123,132,255));a.save(p)
   out,pal,offset=tall_art(p);b=out.convert('RGBA')
   self.assertEqual(out.size,(64,64));self.assertEqual(offset,(16,24));self.assertEqual(b.getpixel((24,28)),(12,34,56,255));self.assertEqual(b.getpixel((40,63)),(123,123,132,255));self.assertEqual(sum(x[3]>0 for x in b.getdata()),2)
 def test_refuse_semitransparent_and_excess(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'art.png';a=Image.new('RGBA',(32,48));a.putpixel((1,1),(1,2,3,128));a.save(p)
   with self.assertRaises(ValueError):tall_art(p)
   a=Image.new('RGBA',(32,48));[a.putpixel((i,1),(i,32,64,255)) for i in range(16)];a.save(p)
   with self.assertRaises(ValueError):tall_art(p)
