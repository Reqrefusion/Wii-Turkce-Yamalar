"""Regression tests for extraction failures and custom Riivolution overlays."""
import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import wii_cek as wc
import riivolution_xml as rx


class ProtectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.target = self.base / "custom"
        self.target.mkdir()
        (self.target / "old").write_bytes(b"original")

    def invoke(self, *args):
        record = {"baslik":"Test", "wbfs_dosyalari":[str(self.base / "disc/game/test.wbfs")]}
        with patch.object(wc, "oyun_bul", return_value=record), \
                patch.object(wc, "GECICI", self.base / "tmp"), \
                patch("sys.argv", ["test", "--id", "TEST01", *args]), \
                contextlib.redirect_stderr(io.StringIO()):
            return wc.main()

    def test_cleanup_rejects_custom(self):
        with self.assertRaises(SystemExit):
            self.invoke("--temizle", "--hedef", str(self.target))
        self.assertEqual((self.target / "old").read_bytes(), b"original")

    def test_cleanup_rejects_unmarked_default(self):
        d = self.base / "tmp/TEST01/kaynak"
        d.mkdir(parents=True)
        with self.assertRaises(SystemExit):
            self.invoke("--temizle")
        self.assertTrue(d.exists())

    def test_failed_extract_preserves_data(self):
        def partial(cmd, **kwargs):
            dest = Path(cmd[cmd.index("--dest") + 1])
            dest.mkdir()
            (dest / "old").write_bytes(b"incomplete")
            return subprocess.CompletedProcess(cmd, 1, stderr=b"failed")
        with patch.object(wc.subprocess, "run", partial):
            self.assertEqual(self.invoke("--kural", "+/files/*", "--hedef",
                                         str(self.target), "--yeniden"), 1)
        self.assertEqual((self.target / "old").read_bytes(), b"original")

    def test_empty_success_is_failure(self):
        with patch.object(wc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, stderr=b"")):
            self.assertEqual(self.invoke("--kural", "+/files/*"), 1)

    def test_preserve_custom_nodes(self):
        d = self.target / "riivolution/TEST01/files"
        d.mkdir(parents=True)
        (d / "a").write_bytes(b"x")
        with patch.object(rx, "disk_envanteri", return_value={"/a":"/a"}):
            xml = rx.uret("TEST01", self.target, 'Test "A"')
            rx.uret("TEST01", self.target, 'Test "A"')
            clean = xml.read_bytes()
            for node in (b'<memory />', b'<file offset="4" />', b'<folder />'):
                custom = clean.replace(b"</patch>", node + b"</patch>")
                xml.write_bytes(custom)
                with self.assertRaises(ValueError):
                    rx.uret("TEST01", self.target, 'Test "A"')
                self.assertEqual(xml.read_bytes(), custom)


    def test_default_extract_cleanup(self):
        def success(cmd, **kwargs):
            dest = Path(cmd[cmd.index("--dest") + 1])
            dest.mkdir()
            (dest / "sample").write_bytes(b"OK")
            return subprocess.CompletedProcess(cmd, 0, stderr=b"")
        with patch.object(wc.subprocess, "run", success), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(self.invoke("--kural", "+/files/*"), 0)
            out = self.base / "tmp/TEST01/kaynak"
            self.assertEqual(wc.boyut(out), (1, 2))
            self.assertEqual(self.invoke("--temizle"), 0)
            self.assertFalse(out.exists())

    def test_packing_filters_and_alignment(self):
        from riivolution_paketle import filtered
        from xml.etree import ElementTree as ET
        payload = self.target / "TEST01/sample"
        payload.parent.mkdir()
        payload.write_bytes(b"ABCD")
        xml = self.target / "TEST01.xml"
        for off in range(4):
            xml.write_text(f'<wiidisc version="1"><id game="TEST"/><patch id="tr">'
                           f'<file disc="/sample" external="TEST01/sample" offset="{off}" '
                           'length="4" resize="false"/></patch></wiidisc>', encoding="utf8")
            if off:
                with self.assertRaises(ValueError):
                    filtered(xml, 2)
            else:
                data, files = filtered(xml, 2)
                self.assertEqual(ET.fromstring(data).find("id").attrib,
                                 {"game":"TEST", "developer":"01", "version":"2"})
                self.assertEqual(len(files), 1)

