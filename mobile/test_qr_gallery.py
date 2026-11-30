"""Gallery file handling tests, independent of the camera and UI."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from mobile import qr_decode
from mobile.payment_data import parse_identifier


class GalleryTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def image(self, filename, size=(24, 20)):
        path = self.directory / filename
        Image.new("RGB", size).save(path)
        return path

    def test_png_and_jpeg_use_shared_decoder(self):
        identifier = "arth-demo:00000000-0000-0000-0000-000000000000"
        for filename in ("qr.png", "qr.jpeg"):
            with self.subTest(filename=filename):
                path = self.image(filename)
                with patch.object(qr_decode, "decode_image", return_value=identifier) as decode:
                    self.assertEqual(qr_decode.decode_gallery_file(path), identifier)
                    self.assertEqual(decode.call_args.args[0].shape, (20, 24))

    def test_invalid_file_and_format(self):
        broken = self.directory / "broken.png"
        broken.write_bytes(b"not an image")
        for path in (broken, self.image("qr.gif")):
            with self.subTest(path=path):
                with self.assertRaisesRegex(ValueError, "readable PNG or JPEG"):
                    qr_decode.decode_gallery_file(path)

    def test_image_limits(self):
        oversized = self.directory / "large.png"
        with oversized.open("wb") as stream:
            stream.truncate(qr_decode.MAX_GALLERY_BYTES + 1)
        with self.assertRaisesRegex(ValueError, "under 8 MiB"):
            qr_decode.decode_gallery_file(oversized)
        with self.assertRaisesRegex(ValueError, "4 megapixels"):
            qr_decode.decode_gallery_file(self.image("wide.png", (2001, 2000)))

    def test_missing_or_non_arth_qr(self):
        path = self.image("qr.png")
        with patch.object(qr_decode, "decode_image", return_value=None):
            with self.assertRaisesRegex(ValueError, "No QR code"):
                qr_decode.decode_gallery_file(path)
        with patch.object(qr_decode, "decode_image", side_effect=lambda _: parse_identifier("upi://pay")):
            with self.assertRaisesRegex(ValueError, "ARTH demo identifier"):
                qr_decode.decode_gallery_file(path)
