import struct, unittest
from unittest.mock import patch,Mock
from types import SimpleNamespace
from xgba_rr_shared_pc_request import Receiver
from xgba_rr_shared_pc_menu import PAGES,TOKEN_BASE,MAGIC,TOKEN_RAM
from xgba_paged_pc_live_rr import FIELD_CB,FIELD_COORDS

class RequestTests(unittest.TestCase):
    def setUp(self):
        self.s=Mock();self.s.key_id=0;self.s.buf=SimpleNamespace(raw=b'cart')
        self.s.flash.return_value=b'flash';self.s.image.return_value.crop.return_value.tobytes.return_value=b'panel'
        self.token=bytes(4)
        self.s.ram.side_effect=lambda a,n:{TOKEN_RAM:self.token,0x030030f0:FIELD_CB,0x03005008:struct.pack('<I',0x02000100),0x02000100:FIELD_COORDS}[a]
        self.receiver=Receiver()
        self.patches=[patch('xgba_rr_shared_pc_request.MENU_CART',__import__('hashlib').sha256(b'cart').hexdigest()),
            patch('xgba_rr_shared_pc_request.SELECTOR_LCD',__import__('hashlib').sha256(b'panel').hexdigest()),
            patch('xgba_rr_shared_pc_request.state_hash',return_value='owner'),
            patch('xgba_rr_shared_pc_request.gate'),patch('xgba_rr_shared_pc_request.issue'),patch('xgba_rr_shared_pc_request.execute')]
        self.mocks=[p.start() for p in self.patches]
        self.addCleanup(lambda:[p.stop() for p in self.patches])
    def arm(self):self.receiver.arm('owner',(),'cart'.encode(),self.s)
    def consume(self):return self.receiver.consume('owner',(),b'original',b'cart',self.s,Mock())
    def test_unarmed_and_cancel_then_replay(self):
        with self.assertRaisesRegex(ValueError,'no live'):self.consume()
        self.arm();self.assertEqual(self.consume(),('owner',None))
        with self.assertRaisesRegex(ValueError,'no live'):self.consume()
        self.mocks[-1].assert_not_called()
    def test_actual_token_not_host_page_and_menu_open(self):
        self.arm();self.token=struct.pack('<HH',TOKEN_BASE+110,MAGIC)
        self.mocks[-3].side_effect=ValueError('open')
        with self.assertRaisesRegex(ValueError,'open'):self.consume()
        self.mocks[-1].assert_not_called()
        self.mocks[-3].side_effect=None
        self.consume();self.mocks[-2].assert_called_once_with('owner',(),110)
        with self.assertRaisesRegex(ValueError,'no live'):self.consume()
    def test_stale_bad_magic_and_unsupported(self):
        for token,magic in [(TOKEN_BASE+1,MAGIC),(TOKEN_BASE,MAGIC+1)]:
            self.token=bytes(4);self.arm();self.token=struct.pack('<HH',token,magic)
            with self.assertRaisesRegex(ValueError,'invalid'):self.consume()
        self.token=bytes(4);self.arm();self.s.flash.return_value=b'changed'
        with self.assertRaisesRegex(ValueError,'stale'):self.consume()
        self.mocks[-1].assert_not_called()
    def test_arm_needs_real_panel_idle_zero_token(self):
        self.s.key_id=1
        with self.assertRaisesRegex(ValueError,'not observed'):self.arm()
        self.s.key_id=0;self.token=struct.pack('<HH',TOKEN_BASE,MAGIC)
        with self.assertRaisesRegex(ValueError,'not observed'):self.arm()
        self.token=bytes(4);self.s.image.return_value.crop.return_value.tobytes.return_value=b'wrong'
        with self.assertRaisesRegex(ValueError,'not observed'):self.arm()
