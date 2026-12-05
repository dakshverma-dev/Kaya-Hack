"""Install the pinned Windows OCR build locally, or check an existing Tesseract.

Windows: python -m kitproof.setup_ocr --install-windows
Linux: install tesseract-ocr and tesseract-ocr-eng with the system package manager.
macOS: brew install tesseract
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import urllib.request

from .photos import registered_installations, tesseract_command

URL = "https://github.com/tesseract-ocr/tesseract/releases/download/5.5.3/tesseract-ocr-w64-setup-5.5.3.20260724.exe"
SHA256 = "bee9e3434bd94fd65387d9be28cd467a41f61b1275383b55b0f59a1331270ae4"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install-windows", action="store_true")
    args = parser.parse_args(argv)
    command = tesseract_command()
    if not command and args.install_windows:
        if os.name != "nt":
            parser.error("Use your system package manager on Linux or macOS")
        if registered_installations():
            parser.error("Tesseract is registered but its executable is unavailable. Repair that installation or set TESSERACT_CMD; no replacement was attempted")
        target = Path(__file__).resolve().parent.parent / ".tools/tesseract"
        if target.exists():
            parser.error(f"Refusing to install into an existing directory: {target}")
        target.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="kitproof-ocr-install-") as folder:
            installer = Path(folder) / "tesseract-setup.exe"
            print("Downloading the pinned OCR build from the official release…", flush=True)
            with urllib.request.urlopen(URL, timeout=60) as response, installer.open("wb") as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
            if hashlib.sha256(installer.read_bytes()).hexdigest() != SHA256:
                raise RuntimeError("OCR installer SHA-256 does not match the official pinned release")
            try:
                subprocess.run([str(installer), "/S", "/CURRENTUSER", f"/D={target}"],
                               check=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
            except OSError as exc:
                if exc.winerror != 740:
                    raise
                # Windows must handle the installer's elevation manifest itself.
                # Paths travel through environment variables, not shell interpolation.
                print("Windows may request permission for the OCR installation.", flush=True)
                install_env = dict(os.environ, KITPROOF_INSTALLER=str(installer), KITPROOF_OCR_TARGET=str(target))
                script = ("$p = Start-Process -FilePath $env:KITPROOF_INSTALLER "
                          "-ArgumentList @('/S','/CURRENTUSER',('/D=' + $env:KITPROOF_OCR_TARGET)) "
                          "-Verb RunAs -WindowStyle Hidden -Wait -PassThru; exit $p.ExitCode")
                subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                               env=install_env, check=True, timeout=180, creationflags=subprocess.CREATE_NO_WINDOW)
        command = str(target / "tesseract.exe")
    if not command:
        parser.error("Tesseract is unavailable. Use --install-windows, your system package manager, or TESSERACT_CMD")
    version = subprocess.run([command, "--version"], check=True, capture_output=True, text=True, timeout=10).stdout.splitlines()[0]
    languages = subprocess.run([command, "--list-langs"], check=True, capture_output=True, text=True, timeout=10).stdout
    if "eng" not in languages.splitlines():
        raise RuntimeError("Install the Tesseract English language data")
    print(json.dumps({"command": command, "version": version, "language": "eng", "inference": "local CPU", "api_cost_usd": 0}, indent=2))


if __name__ == "__main__":
    main()
