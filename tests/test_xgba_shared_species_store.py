import dataclasses,os,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from xgba_shared_species_store import build,load
from xgba_foreign_mount import APPROVED,registry,resolve,sealed_memory
from xgba_resource_sidecar import iter_resource_chunks
from xgba_foreign_ghost_rowlet_pages import extract
class SharedSpeciesStore(unittest.TestCase):
    def test_dedup_and_namespace(self):
        with tempfile.TemporaryDirectory() as d:
            p=build({'a.species.1.front':b'abc','b.species.1.front':b'abc','b.species.1.stats':b'xyz'},Path(d)/'store')
            m=load(p);a=m.resources['a.species.1.front'];b=m.resources['b.species.1.front']
            self.assertEqual(a.offset,b.offset);self.assertNotEqual(a.id,b.id)
            self.assertEqual(b''.join(iter_resource_chunks(m,b.id)),b'abc')
    def test_duplicate_abi(self):
        with self.assertRaisesRegex(ValueError,'conflicting'):registry((APPROVED[0],dataclasses.replace(APPROVED[0],canonical='another:species')))
        with self.assertRaisesRegex(ValueError,'unreviewed'):registry((dataclasses.replace(APPROVED[0],target='radical-red'),))
    def test_sealed_memory(self):
        fd=sealed_memory('fixture',b'abc')
        try:
            self.assertEqual(os.read(fd,3),b'abc')
            with self.assertRaises(OSError):os.ftruncate(fd,0)
            with self.assertRaises(OSError):os.write(fd,b'd')
        finally:os.close(fd)
    @unittest.skipUnless(os.getenv('XGBA_GHOST_GREY_DONOR') and os.getenv('XGBA_FIRERED_DONOR'),'exact owner donors unavailable')
    def test_real_store_reuse_and_refusal(self):
        ghost=Path(os.environ['XGBA_GHOST_GREY_DONOR']).read_bytes();fr=Path(os.environ['XGBA_FIRERED_DONOR']).read_bytes()
        with tempfile.TemporaryDirectory() as d:
            pages=extract(ghost);pages['other-donor.species.0001.example']=b'independent namespace'
            p=build(pages,Path(d)/'store');m=load(p);before=m.data_path.read_bytes()
            b,rom=resolve(fr,p,'ghost-grey:rowlet');self.assertEqual(b.species,252)
            self.assertEqual(resolve(fr,p,'ghost-grey:rowlet')[1],rom);self.assertEqual(m.data_path.read_bytes(),before)
            with self.assertRaisesRegex(ValueError,'unreviewed'):resolve(fr,p,'other:species')
            with self.assertRaisesRegex(ValueError,'unreviewed'):resolve(fr[:-1]+bytes([fr[-1]^1]),p,'ghost-grey:rowlet')
            key=next(k for k in pages if k.endswith('back.tiles'))
            with m.data_path.open('r+b') as f:f.seek(m.resources[key].offset);f.write(bytes([pages[key][0]^1]))
            with self.assertRaises(ValueError):resolve(fr,p,'ghost-grey:rowlet')
if __name__=='__main__':unittest.main()
