import unittest
import struct
from yama_uret import (command_end, read_message, control_sequence,
                       bytes_to_disp, disp_to_bytes, bmg_yaz,
                       source_messages, validate_translation)

class TestBmg(unittest.TestCase):
    tag = bytes.fromhex("1A06FF000001")
    def fixture(self):
        raw = b"Hi " + self.tag + b"friend"
        payload = b"\0" + raw + b"\0"
        payload += b"\0" * (-(8 + len(payload)) & 31)
        entries = b"".join(struct.pack(">I", o) + bytes([i]) * 16 for i,o in enumerate((0,1,1)))
        inf = b"INF1" + struct.pack(">IHHI", 16 + len(entries), 3, 20, 0) + entries
        dat = b"DAT1" + struct.pack(">I", 8 + len(payload)) + payload
        mid = b"MID1" + struct.pack(">I", 32) + b"\0" * 24
        core = 32 + len(inf) + len(dat) + len(mid)
        hdr = b"MESGbmg1" + struct.pack(">II", core, 5) + b"\0"*16
        return raw, hdr + inf + dat + mid + b"FLW1_TEST_FLI1"

    def test_embedded_null(self):
        self.assertEqual(read_message(b"\0A"+self.tag+b"B\0",1), b"A"+self.tag+b"B")
        self.assertEqual(control_sequence(self.tag), [self.tag])

    def test_complete_display(self):
        raw=b"A"+self.tag+b"B"
        self.assertEqual(disp_to_bytes(bytes_to_disp(raw),False),raw)

    def test_rebuild_preserves_empty_alias_and_tail(self):
        raw,orig=self.fixture()
        tr=b"Selam "+self.tag+b"dost"
        packed=bmg_yaz(orig,{raw:tr})
        self.assertEqual(list(source_messages(packed)),[(0,b""),(1,tr),(1,tr)])
        self.assertTrue(packed.endswith(b"FLW1_TEST_FLI1"))
        self.assertEqual(struct.unpack_from(">I",packed,8)[0]-32-76,64)
        self.assertEqual(packed[struct.unpack_from(">I",packed,8)[0]-32:struct.unpack_from(">I",packed,8)[0]],orig[struct.unpack_from(">I",orig,8)[0]-32:struct.unpack_from(">I",orig,8)[0]])
        self.assertEqual(orig[0x34:0x44],packed[0x34:0x44])

    def test_reject_partial_command(self):
        with self.assertRaises(ValueError):
            read_message(b"\0A\x1a\x06\0",1)

    def test_reject_reordered_or_removed(self):
        with self.assertRaises(ValueError):
            validate_translation(self.tag+b"A", b"A")

    def test_reject_invalid_null(self):
        with self.assertRaises(ValueError):
            validate_translation(b"A", b"A\0B")

    def test_reject_blank(self):
        with self.assertRaises(ValueError):
            validate_translation(b"A", b"")

    def test_unsupported_glyph(self):
        with self.assertRaises(ValueError):
            disp_to_bytes("🙂",True)

if __name__ == "__main__":
    unittest.main()
