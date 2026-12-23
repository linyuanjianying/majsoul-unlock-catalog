"""Additive catalog sync. Never write decrypted metadata to the checkout."""
import base64, hashlib, json, os, sys
from datetime import date
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import yaml

KEY_ID = 'lyjy-catalog-v1'
SECTIONS = {'character','skin','title','item','loading_image','emoji','endings'}

def require(ok):
    if not ok:
        raise ValueError('Invalid catalog or incompatible manifest')

def validate(obj):
    require(type(obj) is dict and set(obj) == SECTIONS)
    emoji = obj['emoji']
    require(type(emoji) is dict and 0 < len(emoji) <= 2000)
    for k in emoji:
        require(type(k) is str and k.isascii() and k.isdigit() and not k.startswith('0') and int(k) <= 0xffffffff)
    count = 0
    for values in [obj[k] for k in SECTIONS - {'emoji'}] + list(emoji.values()):
        require(type(values) is list and values and all(type(i) is int and 0 < i <= 0xffffffff for i in values))
        require(len(set(values)) == len(values))
        count += len(values)
    require(count <= 50000)
    return obj

def dump(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False)+'\n').encode()

def aad(v):
    return f'MajsoulMax/unlock-catalog/v2\n{v}\n{KEY_ID}'.encode()

def merge(old, new):
    def extend(dst, src):
        seen = set(dst)
        dst.extend(i for i in src if i not in seen)
    for section in SECTIONS - {'emoji'}:
        extend(old[section], new[section])
    for k, ids in new['emoji'].items():
        extend(old['emoji'].setdefault(k, []), ids)
    return validate(old)

def sync(source, root=Path('catalog')):
    mp, dp = root/'manifest.json', root/'unlock-data.json'
    manifest, raw = json.loads(mp.read_bytes()), dp.read_bytes()
    require(len(raw) == manifest['size'] and hashlib.sha256(raw).hexdigest() == manifest['sha256'])
    require(manifest['schemaVersion'] == 2 and manifest['keyId'] == KEY_ID and manifest['encryption'] == 'AES-256-GCM')
    envelope = json.loads(raw)
    require(envelope['keyId'] == KEY_ID and envelope['format'] == 1)
    aes = AESGCM(bytes.fromhex(os.environ['MAJMAX_CATALOG_KEY_HEX']))
    v = manifest['version']
    plain = aes.decrypt(base64.b64decode(envelope['nonce'],validate=True),base64.b64decode(envelope['ciphertext'],validate=True),aad(v))
    old = validate(json.loads(plain))
    upstream = validate(json.loads(json.dumps(yaml.safe_load(source.read_bytes()))))
    merged = dump(merge(old,upstream))
    if merged == dump(json.loads(plain)):
        print('No new IDs; preserving existing ciphertext.')
        return
    require(len(merged) <= 524288)
    nonce = os.urandom(12)
    v += 1
    encrypted = aes.encrypt(nonce,merged,aad(v))
    require(aes.decrypt(nonce,encrypted,aad(v)) == merged)
    payload = dump(dict(format=1,keyId=KEY_ID,nonce=base64.b64encode(nonce).decode(),ciphertext=base64.b64encode(encrypted).decode()))
    require(len(payload) <= 704*1024)
    today = date.today()
    manifest.update(version=v,versionName=f'{today:%Y.%m.%d}.{v}',updatedAt=today.isoformat(),size=len(payload),sha256=hashlib.sha256(payload).hexdigest())
    dp.write_bytes(payload)
    mp.write_bytes(dump(manifest))
    print('Updated version',v,'skins',len(old['skin']))

if __name__ == '__main__':
    sync(Path(sys.argv[1]))
