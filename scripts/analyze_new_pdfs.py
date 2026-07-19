"""分析所有新PDF的结构"""
import pdfplumber, re, os, json

BASE = r"C:\Users\Windows11\Desktop\小螃蟹爱工作"

PDFS = [
    ("【A4留白版】880数一高数篇做题本.pdf", "数一_高数"),
    ("【A4留白版】880数一线概篇做题本.pdf", "数一_线概"),
    ("【A4留白版】李林880数二高数篇做题本.pdf", "数二_高数"),
    ("【A4留白版】李林880数二线代篇做题本.pdf", "数二_线代"),
    ("【A4留白】李林880数三高数篇做题本.pdf", "数三_高数"),
    ("【A4留白】李林880数三线概篇做题本.pdf", "数三_线概"),
]

q_pat     = re.compile(r'^\((\d+)\)')
sub_pat   = re.compile(r'^([一二三])、(选择题|填空题|解答题)')
major_pat = re.compile(r'^(基础题|综合题|拓展题)$')
chap_pat  = re.compile(r'^第([一二三四五六七八九十]+)章')

for fname, tag in PDFS:
    path = os.path.join(BASE, fname)
    if not os.path.exists(path):
        print(f"[跳过] {fname}")
        continue

    print(f"\n{'='*60}")
    print(f"{tag}: {fname}")
    print(f"  文件大小: {os.path.getsize(path)/1024:.0f}KB")

    markers = []
    with pdfplumber.open(path) as pdf:
        print(f"  页数: {len(pdf.pages)}")
        for pidx, page in enumerate(pdf.pages):
            words = page.extract_words(use_text_flow=False, keep_blank_chars=False)
            for w in words:
                if w['x0'] > 80:
                    continue
                txt = w['text']
                m = q_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'kind': 'q', 'num': int(m.group(1))})
                    continue
                m = sub_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'kind': 'sub', 'label': m.group(2)})
                    continue
                m = major_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'kind': 'major', 'label': m.group(1)})
                    continue
                m = chap_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'kind': 'chap', 'raw': txt})
                    continue

    kinds = {}
    for m in markers:
        kinds[m['kind']] = kinds.get(m['kind'], 0) + 1
    print(f"  标记: {kinds}")
    chaps = [m for m in markers if m['kind'] == 'chap']
    for c in chaps:
        print(f"    章: {c['raw']} (第{c['page']+1}页)")

# 保存汇总
summary = {}
for fname, tag in PDFS:
    path = os.path.join(BASE, fname)
    if os.path.exists(path):
        with pdfplumber.open(path) as pdf:
            summary[tag] = {"file": fname, "pages": len(pdf.pages)}

print(f"\n\n汇总:")
for tag, info in sorted(summary.items()):
    print(f"  {tag}: {info['pages']}页")

print("\n完成!")
