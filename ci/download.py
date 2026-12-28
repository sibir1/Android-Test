"""Download only on the clean runner. Never print URL or credentials."""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlsplit
import os, re, hashlib, sys, zipfile
url = os.environ.get("APK_URL","")
sha = os.environ.get("APK_SHA256","").strip().lower()
if os.environ.get("SUITE") == "pdf" and not sha:
    sha = "2c18d127c4fa1da17f769b6e09351d6e4acf545a90c9031b9ba17105e06a5314"
if not url.startswith("https://") or not re.fullmatch("[0-9a-f]{64}",sha):
    sys.exit("Set APK_URL (direct HTTPS) and APK_SHA256 in Actions secrets.")
out=Path("app.apk")
try:
    digest=hashlib.sha256()
    with urlopen(url,timeout=60) as src, out.open("xb") as dst:
        if urlsplit(src.url).scheme != "https": raise ValueError()
        while chunk:=src.read(1024*1024):
            dst.write(chunk)
            digest.update(chunk)
            if dst.tell()>512*1024*1024: raise ValueError()
except Exception:
    sys.exit("APK download failed. Verify the private direct link.")
if digest.hexdigest()!=sha:
    sys.exit("Unexpected APK hash. Check for expired links or login pages.")
with zipfile.ZipFile(out) as z:
    if "AndroidManifest.xml" not in z.namelist(): sys.exit("APK required")
