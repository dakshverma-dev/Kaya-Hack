import base64
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, PngImagePlugin

from kitproof.photos import PhotoFlow, classify, prepare_image
from kitproof.seed import seed
from kitproof.store import ProjectError, Store

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures/photos"


def words(*values):
    return [{"text": text, "score": score, "box": [0, 0, 80, 40]} for text, score in values]


class PhotoSafetyTests(unittest.TestCase):
    def test_strips_text_and_exif_and_orients_pixels_before_cropping(self):
        image = Image.new("RGB", (120, 80), "red")
        exif = Image.Exif()
        exif[274], exif[270] = 6, "private camera description"
        data = io.BytesIO()
        image.save(data, "JPEG", exif=exif)
        original, crop, box, dimensions = prepare_image(data.getvalue(), [0, 0, 40, 60])
        self.assertEqual(dimensions, [80, 120])
        self.assertEqual(box, [0, 0, 40, 60])
        for content in (original, crop):
            cleaned = Image.open(io.BytesIO(content))
            self.assertEqual(dict(cleaned.getexif()), {})
            # A JPEG always carries a structural JFIF header (version, pixel density);
            # nothing else may survive: no EXIF, GPS, ICC, XMP or comments.
            self.assertLessEqual(set(cleaned.info), {"jfif", "jfif_version", "jfif_unit", "jfif_density"})
            self.assertNotIn(b"private", content)
            self.assertNotIn(b"Exif", content)
        self.assertEqual(Image.open(io.BytesIO(crop)).size, (40, 60))

    def test_removes_png_text_metadata(self):
        data = io.BytesIO()
        info = PngImagePlugin.PngInfo()
        info.add_text("Location", "private GPS data")
        Image.new("RGB", (80, 80)).save(data, "PNG", pnginfo=info)
        self.assertEqual(Image.open(io.BytesIO(prepare_image(data.getvalue())[0])).info, {})

    def test_rejects_invalid_bytes_escaped_crop_and_pixel_bomb(self):
        with self.assertRaises(ProjectError):
            prepare_image(b"not an image")
        content = (FIXTURES / "j18-r2.png").read_bytes()
        for crop in ([-1, 0, 60, 60], [0, 0, 99999, 80], [0, 0, True, 60], [0, 0, 20, 20]):
            with self.subTest(crop=crop), self.assertRaises(ProjectError):
                prepare_image(content, crop)
        with patch("kitproof.photos.MAX_PIXELS", 100), self.assertRaises(ProjectError):
            prepare_image(content)

    def test_no_digit_repair_or_low_score_match(self):
        for label, score in (("J1?", 99), ("J1O", 99), ("J18", 84)):
            result = classify(words((label, score), ("R2", 98)))
            self.assertIsNone(result["unit_id"])
            self.assertEqual(result["evidence_quality"], "unreadable")

    def test_multiple_labels_are_ambiguous(self):
        result = classify(words(("J17", 98), ("J18", 98), ("R2", 98)))
        self.assertIsNone(result["unit_id"])
        self.assertEqual(result["evidence_quality"], "ambiguous")

    def test_station_conflict_cannot_be_overridden_by_operator(self):
        for values in ((('J18', 99), ('R1', 99)), (('J18', 99), ('R1', 99), ('R2', 99))):
            result = classify(words(*values), "R2")
            self.assertIsNone(result["station"])
            self.assertIsNone(result["unit_id"])

    def test_operator_station_is_explicit_and_missing_station_blocks(self):
        result = classify(words(("J18", 99)))
        self.assertIsNone(result["station"])
        checked = classify(words(("J18", 99)), "R2")
        self.assertEqual(checked["station_origin"], "operator_checked")
        self.assertEqual(checked["unit_id"], "J18")


class PhotoStorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / "project.sqlite3"
        self.ids = seed(self.database)["snapshots"]
        self.store = Store(self.database)
        self.flow = PhotoFlow(self.store)

    def tearDown(self):
        self.store.close()
        self.temp.cleanup()

    def capture(self, label="J18", station="R2", *, tick=4, snapshot=None, **kwargs):
        with patch("kitproof.photos.read_words", return_value=(words((label, 99), (station, 99)), {"engine": "test stub"})):
            return self.flow.capture("two-halls", snapshot or self.ids["b_only"],
                                     (FIXTURES / "j18-r2.png").read_bytes(), tick=tick, **kwargs)

    def test_preview_does_not_change_stock_and_archives_photo_crop_provenance(self):
        capture = self.capture(crop=[50, 150, 1100, 650])
        self.assertEqual(self.store.assess("two-halls", self.ids["b_only"])["proposal"]["promised_halls"], ["B"])
        source = self.store.resolve("two-halls", capture["reading"]["source"])
        self.assertEqual(source["provenance"]["crop_box"], [50, 150, 1100, 650])
        self.assertEqual(source["provenance"]["input_kind"], "synthetic_test_image")
        for ref in (source["asset_ref"], source["provenance"]["photo_ref"]):
            asset = self.store.resolve("two-halls", ref)
            self.assertTrue(base64.b64decode(asset["content_base64"]).startswith(b"\x89PNG"))

    def test_apply_replay_and_old_snapshot_remain_explainable(self):
        capture = self.capture()
        applied = self.flow.apply("two-halls", self.ids["b_only"], capture["capture_id"])
        self.assertEqual(applied["assessment"]["proposal"]["promised_halls"], ["A"])
        self.assertEqual(applied["mode"], "fresh_ocr")
        replay = self.flow.apply("two-halls", applied["snapshot"], capture["capture_id"])
        self.assertEqual(applied["snapshot"], replay["snapshot"])
        self.assertEqual(replay["mode"], "cached_replay")
        self.assertEqual(applied["change"]["before_proposal"], ["B"])
        self.assertEqual(applied["change"]["after_proposal"], ["A"])
        self.assertEqual(self.store.assess("two-halls", self.ids["b_only"])["proposal"]["promised_halls"], ["B"])

    def test_existing_reservation_survives_photo(self):
        capture = self.capture(snapshot=self.ids["reserved_b"])
        result = self.flow.apply("two-halls", self.ids["reserved_b"], capture["capture_id"])
        self.assertEqual(result["assessment"]["proposal"]["promised_halls"], ["B"])
        self.assertEqual(self.store.load("two-halls", result["snapshot"])["reservations"],
                         self.store.load("two-halls", self.ids["reserved_b"])["reservations"])

    def test_unknown_and_unreadable_never_create_stock(self):
        for label in ("J42", "J1?"):
            with self.subTest(label=label):
                capture = self.capture(label)
                result = self.flow.apply("two-halls", self.ids["b_only"], capture["capture_id"])
                self.assertEqual(result["assessment"]["proposal"]["promised_halls"], ["B"])
                self.assertNotIn("J42", result["assessment"]["eligible_units"])
                self.assertTrue(result["assessment"]["human_review_required"])

    def test_stale_replay_cannot_move_current_unit_back_to_gate(self):
        capture = self.capture("J17", "G1", tick=1)
        result = self.flow.apply("two-halls", self.ids["b_only"], capture["capture_id"])
        unit = next(f for f in result["assessment"]["findings"] if f["unit_id"] == "J17")
        self.assertEqual(unit["location"], "R1")
        self.assertEqual(result["assessment"]["eligible_units"].count("J17"), 1)

    def test_capture_does_not_cross_projects_or_accept_bad_time(self):
        capture = self.capture()
        with self.assertRaises(ProjectError):
            self.flow.get("another-project", capture["capture_id"])
        for tick in (True, -1, 1.5):
            with self.subTest(tick=tick), self.assertRaises(ProjectError):
                self.capture(tick=tick)

    def test_no_station_keeps_capture_unapplied(self):
        with patch("kitproof.photos.read_words", return_value=(words(("J18", 99)), {"engine": "test stub"})):
            capture = self.flow.capture("two-halls", self.ids["b_only"], (FIXTURES / "j18-r2.png").read_bytes())
        self.assertIsNone(capture["reading"])
        with self.assertRaises(ProjectError):
            self.flow.apply("two-halls", self.ids["b_only"], capture["capture_id"])


if __name__ == "__main__":
    unittest.main()


class LibraryReaderParity(unittest.TestCase):
    """Serverless hosts use libtesseract in-process; it must read the cards exactly like the CLI."""

    def test_library_reader_matches_the_command_line(self):
        from kitproof import photos
        library = photos.library_reader()
        if not (library and photos.tesseract_command()):
            self.skipTest("needs both the tesseract CLI and tesserocr")
        for card in sorted((Path(__file__).parents[1] / "fixtures/photos").glob("*.png")):
            _, crop, _, _ = photos.prepare_image(card.read_bytes())
            cli = photos.classify(photos.read_words_single(crop)[0])
            lib = photos.classify(photos.read_words_library(library, crop)[0])
            keys = ("unit_id", "station", "evidence_quality")
            self.assertEqual([cli[k] for k in keys], [lib[k] for k in keys], card.name)
