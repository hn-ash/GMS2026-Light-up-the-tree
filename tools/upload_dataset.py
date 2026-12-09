"""Upload explicitly captured photos to Edge Impulse, preserving test sessions."""
import argparse
import getpass
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'python'))
from dataset import Dataset

def multipart(path, boundary):
    return (f'--{boundary}\r\nContent-Disposition: form-data; name="data"; filename="{path.name}"\r\n'
            'Content-Type: image/jpeg\r\n\r\n').encode() + path.read_bytes() + f'\r\n--{boundary}--\r\n'.encode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=Path(__file__).resolve().parents[1]/'data/dataset')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if not (args.dataset/'sessions').is_dir():
        parser.error('No capture sessions found at this path.')
    dataset = Dataset(args.dataset)
    images = dataset.images()
    print(json.dumps(dataset.counts(), indent=2))
    if args.dry_run:
        print(f'{len(images)} images; no upload performed.')
        return
    if not images:
        parser.error('Capture images before uploading.')
    key = os.environ.get('EI_INGESTION_KEY') or getpass.getpass('Edge Impulse project API key (hidden, never saved): ')
    if not key.strip():
        parser.error('An API key from your target Edge Impulse project is required.')
    history = args.dataset/'upload-history.json'
    records = json.loads(history.read_text()) if history.exists() else {}
    scope = hashlib.sha256(key.encode()).hexdigest()[:16]
    uploaded = set(records.get(scope, []))
    sent = skipped = 0
    for path, label, split, _ in images:
        digest = hashlib.sha256(label.encode()+split.encode()+path.read_bytes()).hexdigest()
        if digest in uploaded:
            skipped += 1
            continue
        boundary = 'tree-'+uuid.uuid4().hex
        request = urllib.request.Request(f'https://ingestion.edgeimpulse.com/api/{split}/files',
                  data=multipart(path,boundary), headers={'x-api-key':key, 'x-label':label,
                  'Content-Type':'multipart/form-data; boundary='+boundary}, method='POST')
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                if not 200 <= response.status < 300:
                    raise RuntimeError('Upload did not succeed.')
                body = json.loads(response.read())
                if body.get('success') is False:
                    raise RuntimeError('Edge Impulse rejected an image. Check the project dashboard.')
        except urllib.error.HTTPError as exc:
            raise SystemExit(f'Upload stopped: HTTP {exc.code}. Verify the key and project in Studio. Completed uploads are remembered.') from None
        except (OSError, ValueError) as exc:
            raise SystemExit(f'Upload stopped ({type(exc).__name__}). Inspect Studio before retrying; the last request may have arrived.') from None
        uploaded.add(digest)
        records[scope] = sorted(uploaded)
        temporary = history.with_suffix('.tmp')
        temporary.write_text(json.dumps(records))
        temporary.replace(history)
        sent += 1
        print(f'{sent}: {split}/{label}/{path.name}')
    print(f'Uploaded {sent}; skipped {skipped} previously uploaded/identical images.')

if __name__ == '__main__':
    main()
