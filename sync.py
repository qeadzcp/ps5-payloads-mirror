#!/usr/bin/env python3
"""把 itsPLK 官方 PS5 Payloads 源镜像到本仓库，elf 文件存仓库内，
清单下载地址改写为 jsDelivr 加速地址，供国内 NAS/PS5 拉取。
由 GitHub Actions 每小时运行；无变化时不产生提交。
"""
import hashlib, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
ELF_DIR = os.path.join(ROOT, 'elf')
os.makedirs(ELF_DIR, exist_ok=True)
CDN = 'https://cdn.jsdelivr.net/gh/qeadzcp/ps5-payloads-mirror@main'
UPSTREAM = 'https://raw.githubusercontent.com/itsPLK/ps5-payloads-mirror/main'

def fetch(url, timeout=120):
    req = urllib.request.Request(url, headers={'User-Agent': 'ps5-payloads-mirror-sync'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def main():
    doc = json.loads(fetch(f'{UPSTREAM}/payloads_v2.json'))
    entries, referenced = [], set()
    downloaded = skipped = failed = 0
    for p in doc['payloads']:
        fn = os.path.basename(p['filename'])
        want = (p.get('checksum') or '').replace('sha256:', '').lower()
        dest = os.path.join(ELF_DIR, fn)
        have = os.path.exists(dest) and (
            not want or hashlib.sha256(open(dest, 'rb').read()).hexdigest() == want)
        if not have:
            try:
                data = fetch(p['url'])
                if want and hashlib.sha256(data).hexdigest() != want:
                    raise ValueError('SHA256 不一致')
                open(dest, 'wb').write(data)
                downloaded += 1
                print('更新', fn, p.get('version'))
                have = True
            except Exception as e:
                failed += 1
                print('失败', fn, e)
                have = os.path.exists(dest)
        else:
            skipped += 1
        if have:
            referenced.add(fn)
            entries.append({**p, 'filename': fn, 'url': f'{CDN}/elf/{fn}'})
    # 清理旧版本文件
    for f in os.listdir(ELF_DIR):
        if f not in referenced:
            os.unlink(os.path.join(ELF_DIR, f))
            print('清理', f)
    # 图标
    if doc.get('icons_url'):
        try:
            open(os.path.join(ROOT, 'icons.json'), 'wb').write(fetch(f"{UPSTREAM}/{doc['icons_url']}"))
        except Exception as e:
            print('图标失败', e)
    out_v2 = {'name': 'PS5 Payloads（itsPLK 官方源镜像）', 'icons_url': 'icons.json', 'payloads': entries}
    with open(os.path.join(ROOT, 'payloads_v2.json'), 'w', encoding='utf-8') as f:
        json.dump(out_v2, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ROOT, 'payloads.json'), 'w', encoding='utf-8') as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)
    print(f'完成：{len(entries)} 条，新下载 {downloaded}，已最新 {skipped}，失败 {failed}')
    return 0 if failed == 0 else 1

if __name__ == '__main__':
    sys.exit(main())
