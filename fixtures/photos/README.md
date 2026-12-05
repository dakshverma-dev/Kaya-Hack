# Photo boundary development inputs

The PNGs are flat, computer-generated OCR cards, labelled on the image. They are
not camera photos, physical evidence or blind-evaluation cases. They test the
software path, including the real local OCR process. `make_test_images.py`
regenerates them using Arial Bold on Windows or DejaVu Sans Bold on Linux;
font differences change the bytes. Committed bytes are the reproducible input.

Choose **Synthetic test image** when uploading one. The server also recognises
the committed test-card hashes and labels them automatically. No physical-photo
result may be inferred from these tests. Use `/labels` for printable physical
labels, then take genuine object-only captures through the phone page.

`unknown-j42-r2.png` is an unseen physical ID for the sample tally. Even a
readable label must remain contents-unverified without its own accepted tally.
It is a development test, not a completed new-camera-photo challenge.
