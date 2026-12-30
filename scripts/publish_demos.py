"""Build the public HTML pages with no network requests or raw customer files."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "studio"
WEB = ROOT / "web"


def publish(offer_repo):
    offer = (offer_repo / "offerlab" / "OfferLab.html").read_text(encoding="utf-8")
    stamp = '<div class="stamp">Saumyadeep Gain &nbsp; / &nbsp; Product analytics</div>'
    if offer.count(stamp) != 1:
        raise ValueError("Check the OfferLab header before publishing")
    offer = offer.replace(stamp, '<a href="./" style="color:white">← Portfolio</a>')
    subprocess.run([sys.executable, "build.py", "--public"], cwd=STUDIO, check=True)
    public = STUDIO / "Studio_Public.html"
    subprocess.run([sys.executable, "verify_public.py", public], cwd=STUDIO, check=True)
    (WEB / "studio.html").write_bytes(public.read_bytes())
    (WEB / "offerlab.html").write_text(offer, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Pass the local rfm-customer-segmentation repository path")
    publish(Path(sys.argv[1]).resolve())
