"""Assemble a Pages snapshot, retaining published full fonts and split profiles."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
from http.client import IncompleteRead
import json
import random
import re
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from build_webfonts import FAMILIES, VERSION, WEIGHTS, build_bundle, read_release, sha256
from build_subsets import build_subset_bundle
from subset_policy import PROFILE, japanese_partitions


KEEP_RELEASES = 3
RETRY_DELAYS = (2, 4, 8, 16)
RETRY_STATUS = {408, 429, 500, 502, 503, 504}
MODES = ("split", "full")
DIGEST = re.compile(r"[0-9a-f]{64}")
DOCUMENTS = {"fonts.css", "manifest.json", "OFL.txt"}
FONT_FILES = tuple(
    re.compile(fr"{stem}-{style}-[0-9a-f]{{16}}\.woff2")
    for stem, _ in FAMILIES
    for style, _ in WEIGHTS
)
SUBSET_FONT = re.compile(
    r"Seiji(?:Mincho|Gothic|MaruGothic)-(?:Regular|Bold)-(?:core|part[0-9]{3})-[0-9a-f]{16}\.woff2"
)
SPLIT_DOCUMENTS = {f"{PROFILE}.css", f"{PROFILE}.json", "slices-LICENSE.txt", "slices-NOTICE.txt"}
DATA_DIR = Path(__file__).parent / "data" / "japanese-slices"


def retry_after(headers):
    value = (headers or {}).get("Retry-After", "").strip()
    if not value:
        return 0
    if value.isascii() and value.isdigit():
        return int(value)
    try:
        return max(0, parsedate_to_datetime(value).timestamp() - time.time())
    except (ValueError, TypeError, OverflowError):
        return 0


def fetch(base_url, relative, snapshot=None):
    query = "?" + urlencode({"snapshot": snapshot}) if snapshot else ""
    url = f"{base_url.rstrip('/')}/{relative}{query}"
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            with urlopen(url, timeout=60) as response:
                return response.read()
        except (URLError, TimeoutError, ConnectionError, IncompleteRead) as exc:
            wait = 0
            if isinstance(exc, HTTPError):
                exc.close()
                wait = retry_after(exc.headers)
                if exc.code not in RETRY_STATUS or wait > 120:
                    exc.add_note(f"Failed to fetch {relative}")
                    raise
            if attempt == len(RETRY_DELAYS):
                exc.add_note(f"Failed to fetch {relative} after {attempt + 1} attempts")
                raise
            delay = max(wait, RETRY_DELAYS[attempt]) + random.random()
            print(f"{relative}: {exc}. Retry {attempt + 1}/{len(RETRY_DELAYS)} in {delay:.1f}s",
                  file=sys.stderr, flush=True)
            time.sleep(delay)


def validate_receipt(version, receipt):
    files = receipt["files"]
    full_fonts = {name for name in files if any(pattern.fullmatch(name) for pattern in FONT_FILES)}
    extras = files.keys() - DOCUMENTS - full_fonts
    split_fonts = {name for name in extras if SUBSET_FONT.fullmatch(name)}
    if (not VERSION.fullmatch(version) or not DIGEST.fullmatch(receipt["archive_sha256"])
            or not DOCUMENTS <= files.keys() or len(full_fonts) != len(FONT_FILES)
            or not all(sum(bool(pattern.fullmatch(name)) for name in full_fonts) == 1 for pattern in FONT_FILES)
            or not all(isinstance(digest, str) and DIGEST.fullmatch(digest) for digest in files.values())
            or (extras and extras - split_fonts != SPLIT_DOCUMENTS)):
        raise ValueError(f"invalid Pages bundle for {version}")


def previous_releases(base_url, snapshot):
    if base_url is None:
        return {}
    # An explicitly supplied existing site must have an index. Treating a 404
    # as an initial build could silently discard previously published URLs.
    prior = json.loads(fetch(base_url, "latest.json", snapshot))
    releases = prior["releases"]
    if (prior["schema_version"] not in (1, 2) or not 1 <= len(releases) <= KEEP_RELEASES
            or prior["version"] != next(iter(releases))
            or ("mode" in prior and prior["mode"] not in MODES)):
        raise ValueError("invalid Pages release index")
    for version, receipt in releases.items():
        validate_receipt(version, receipt)
    return releases


def restore_version(base_url, releases_dir, version, receipt):
    directory = releases_dir / version
    directory.mkdir(parents=True)

    def restore(item):
        filename, digest = item
        data = fetch(base_url, f"releases/{version}/{filename}")
        if sha256(data) != digest:
            raise ValueError(f"published file hash does not match: {version}/{filename}")
        (directory / filename).write_bytes(data)

    # Stop queued downloads if one of the required files cannot be restored.
    pool = ThreadPoolExecutor(max_workers=4)
    try:
        downloads = [pool.submit(restore, item) for item in receipt["files"].items()]
        for download in as_completed(downloads):
            download.result()
    finally:
        pool.shutdown(wait=True, cancel_futures=True)


def add_subsets(archive, version, directory):
    """Add a new profile without replacing any published versioned URL."""
    if (directory / f"{PROFILE}.css").exists():
        return
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        build_subset_bundle(archive, version, root, japanese_partitions)
        bundle = root / version
        (bundle / "slices-LICENSE.txt").write_bytes((DATA_DIR / "LICENSE").read_bytes())
        (bundle / "slices-NOTICE.txt").write_bytes((DATA_DIR / "README.md").read_bytes())
        for source in sorted(bundle.iterdir()):
            target = directory / source.name
            if target.exists() and target.read_bytes() != source.read_bytes():
                raise ValueError(f"cannot replace a published file: {version}/{source.name}")
            if not target.exists():
                target.write_bytes(source.read_bytes())


def verify_split_references(directory, version):
    """Reject snapshots whose CSS, manifest and files disagree, even if hashed."""
    manifest = json.loads((directory / f"{PROFILE}.json").read_text(encoding="utf-8"))
    expected = {f"{stem}-{style}.otf" for stem, _ in FAMILIES for style, _ in WEIGHTS}
    faces = manifest["fonts"]
    if (manifest["version"] != version or manifest["profile"] != PROFILE
            or manifest["stylesheet"] != f"{PROFILE}.css" or len(faces) != len(expected)
            or {face["source"] for face in faces} != expected):
        raise ValueError("split manifest does not describe the six release faces")
    assets = {}
    for face in faces:
        if not face["assets"]:
            raise ValueError("split face has no assets")
        for asset in face["assets"]:
            name = asset["file"]
            if not (SUBSET_FONT.fullmatch(name) or any(p.fullmatch(name) for p in FONT_FILES)):
                raise ValueError("unsafe split asset name")
            if name in assets:
                raise ValueError("duplicate split asset")
            data = (directory / name).read_bytes()
            if len(data) != asset["bytes"] or sha256(data) != asset["sha256"]:
                raise ValueError(f"split asset does not match its manifest: {name}")
            assets[name] = asset
    css = (directory / f"{PROFILE}.css").read_text(encoding="utf-8")
    urls = re.findall(r'url\("\./([^"/]+)"\)', css)
    if set(urls) != assets.keys() or len(urls) != css.count('url('):
        raise ValueError("split CSS and manifest font references disagree")
    actual = {p.name for p in directory.iterdir() if SUBSET_FONT.fullmatch(p.name)}
    if actual != {name for name in assets if SUBSET_FONT.fullmatch(name)}:
        raise ValueError("split manifest and published subset files disagree")


# The v1.100 ZIP was replaced during deployment. Only README.md and its
# checksum changed. Permit this exact transition once, never its reverse.
README_CORRECTION = (
    "v1.100",
    "07ca1cbb3dd7d7edaf269f543415c18530a8f9634b8c31f50dc110e9a0ce310e",
    "83d899037987ffa3461b09895c25937b713ff45dae1b66be676fff5263f021dd",
)


def verify_replacement_sources(archive, version, directory):
    release = read_release(archive)
    if release.pop("OFL.txt") != (directory / "OFL.txt").read_bytes():
        raise ValueError("published license differs from the replacement ZIP")
    sources = {name: sha256(data) for name, data in release.items()}
    for name in ("manifest.json", f"{PROFILE}.json"):
        manifest = json.loads((directory / name).read_text(encoding="utf-8"))
        faces = manifest["fonts"]
        if (manifest["version"] != version or len(faces) != len(sources)
                or {f["source"]: f["source_sha256"] for f in faces} != sources):
            raise ValueError(f"published sources differ from the replacement ZIP: {name}")


def prepare(archive, version, output, base_url, snapshot, mode="split"):
    if mode not in MODES:
        raise ValueError("expected delivery mode split or full")
    if not VERSION.fullmatch(version):
        raise ValueError("expected a release tag such as v0.900")
    prior = previous_releases(base_url, snapshot)
    if output.exists() and any(output.iterdir()):
        raise ValueError("use an empty output directory")
    web = output / "web"
    releases_dir = web / "releases"
    archive_hash = sha256(archive.read_bytes())
    if version in prior:
        previous_hash = prior[version]["archive_sha256"]
        if previous_hash != archive_hash and (version, previous_hash, archive_hash) != README_CORRECTION:
            raise ValueError(f"the published release archive has changed: {version}")
        restore_version(base_url, releases_dir, version, prior[version])
        if previous_hash != archive_hash:
            verify_replacement_sources(archive, version, releases_dir / version)
            print(f"{version}: verified README correction against published OTF hashes and license")
    else:
        build_bundle(archive, version, releases_dir)
    directory = releases_dir / version
    if mode == "split":
        add_subsets(archive, version, directory)
    has_split = (directory / f"{PROFILE}.css").exists()
    if has_split:
        verify_split_references(directory, version)
    selected = {
        "archive_sha256": archive_hash,
        "files": {path.name: sha256(path.read_bytes()) for path in sorted(directory.iterdir())},
    }
    validate_receipt(version, selected)
    releases = {version: selected}
    for older, receipt in prior.items():
        if older == version or len(releases) == KEEP_RELEASES:
            continue
        restore_version(base_url, releases_dir, older, receipt)
        releases[older] = receipt

    stylesheet = f"{PROFILE}.css" if mode == "split" else "fonts.css"
    css = (directory / stylesheet).read_text(encoding="utf-8")
    css = css.replace('url("./', f'url("./releases/{version}/')
    css = css.replace("see OFL.txt", f"see releases/{version}/OFL.txt")
    css = css.replace("see slices-LICENSE.txt", f"see releases/{version}/slices-LICENSE.txt")
    (web / "latest.css").write_text(css, encoding="utf-8")
    index = {"schema_version": 2, "version": version, "mode": mode, "releases": releases}
    (web / "latest.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    release_url = f"https://github.com/metasta/seiji-fonts/releases/tag/{version}"
    mode_text = ("分割版（split）。ブラウザーはページで必要な部分だけを読み込みます。"
                 if mode == "split" else "全収録版（full）。使用する書体・字重の全収録ファイルを読み込みます。")
    split_links = (f'<li><a href="releases/{version}/{PROFILE}.css">版を固定する分割CSS</a></li>\n'
                   f'<li><a href="releases/{version}/slices-LICENSE.txt">文字の分割データのライセンス</a></li>\n'
                   if has_split else "")
    (output / "index.html").write_text("""<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>青磁のWebフォント</title>
<meta http-equiv="refresh" content="0; url=./web/">
<p><a href="./web/">青磁のWebフォント配信ページへ</a></p>
</html>
""", encoding="utf-8")
    (web / "index.html").write_text(f"""<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>青磁のWebフォント</title>
<h1>青磁のWebフォント</h1>
<p>現在の配信版は <a href="{release_url}">{version}</a> です。</p>
<p>現在の配信方式は{mode_text}</p>
<ul>
<li><a href="latest.css">最新版を参照するCSS</a></li>
{split_links}<li><a href="releases/{version}/fonts.css">版を固定する全収録CSS</a></li>
<li><a href="releases/{version}/OFL.txt">SIL Open Font License 1.1</a></li>
<li><a href="https://github.com/metasta/seiji-fonts/blob/main/docs/webfonts.md">利用方法</a></li>
</ul>
</html>
""", encoding="utf-8")
    print(f"Pages snapshot: {version}, {mode} ({', '.join(releases)})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--previous-pages", help="public URL of the existing web directory")
    parser.add_argument("--snapshot", help="cache key for fetching the current release index")
    parser.add_argument("--mode", choices=MODES, default="split", help="font delivery mode (default: split)")
    args = parser.parse_args()
    prepare(args.zip, args.version, args.output_dir, args.previous_pages, args.snapshot, mode=args.mode)


if __name__ == "__main__":
    main()
