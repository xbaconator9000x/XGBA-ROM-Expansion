import tempfile,unittest
from pathlib import Path
from PIL import Image
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from xgba_tardis_hns_source import supplied_art

class CustomTardisArt(unittest.TestCase):
    def test_exact_pixels_and_reserved_transparent_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'art.png'
            im=Image.new('RGBA',(32,32));im.putpixel((7,5),(0,0,0,255));im.putpixel((9,7),(90,140,156,255));im.save(path)
            actual,pal=supplied_art(path)
            self.assertEqual(actual.size,(32,32))
            self.assertEqual(actual.getpixel((0,0)),0)
            self.assertNotEqual(actual.getpixel((7,5)),0)
            self.assertEqual(list(actual.convert('RGBA').getdata()),list(im.getdata()))
            self.assertEqual(len(pal),16)
    def test_refuse_wrong_dimensions_partial_alpha_or_excess_colours(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'art.png'
            for size,reason in [((16,32),'32x32'),((64,64),'32x32')]:
                Image.new('RGBA',size).save(path)
                with self.assertRaisesRegex(ValueError,reason):supplied_art(path)
            im=Image.new('RGBA',(32,32));im.putpixel((0,0),(80,100,120,128));im.save(path)
            with self.assertRaisesRegex(ValueError,'fully transparent'):supplied_art(path)
            im=Image.new('RGBA',(32,32))
            for i in range(16):im.putpixel((i,0),(i*8+8,80,100,255))
            im.save(path)
            with self.assertRaisesRegex(ValueError,'15 visible'):supplied_art(path)
if __name__=='__main__':unittest.main()
