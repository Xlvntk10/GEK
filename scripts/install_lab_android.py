"""Install required official Android archives when Gradle's downloader stalls."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import shutil
import urllib.request
import xml.etree.ElementTree as ET
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sdk', required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    metadata = ET.fromstring(urllib.request.urlopen(
        'https://dl.google.com/android/repository/repository2-3.xml', timeout=30).read())
    for package, relative in [('ndk;28.2.13676358', 'ndk/28.2.13676358'),
                              ('platforms;android-36', 'platforms/android-36'),
                              ('platforms;android-35', 'platforms/android-35')]:
        item = next(p for p in metadata.findall('remotePackage') if p.attrib['path'] == package)
        archive = next(a for a in item.findall('archives/archive') if a.findtext('host-os') in (None, 'windows'))
        url = archive.findtext('complete/url')
        checksum = archive.findtext('complete/checksum')
        algorithm = archive.find('complete/checksum').get('type', 'sha1')
        local = root / '.tools' / url
        if not local.exists():
            with urllib.request.urlopen('https://dl.google.com/android/repository/' + url, timeout=90) as src:
                with local.open('wb') as out: shutil.copyfileobj(src, out)
        digest = hashlib.new(algorithm)
        with local.open('rb') as src:
            for block in iter(lambda: src.read(1024*1024), b''): digest.update(block)
        if digest.hexdigest() != checksum:
            raise RuntimeError('Official archive checksum mismatch: ' + url)
        target = (args.sdk / relative).resolve()
        if (target / 'source.properties').exists():
            print('Already installed:', package, flush=True)
            continue
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(local) as z:
            for entry in z.infolist():
                parts = PurePosixPath(entry.filename).parts[1:]
                if not parts: continue
                output = target.joinpath(*parts).resolve()
                if not output.is_relative_to(target): raise RuntimeError('Invalid archive path')
                if entry.is_dir(): output.mkdir(parents=True, exist_ok=True)
                else:
                    output.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(entry) as src, output.open('wb') as dst: shutil.copyfileobj(src, dst)
        print('Verified and installed:', package, flush=True)


if __name__ == '__main__': main()
