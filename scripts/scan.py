"""
扫描PDF做题本，识别标记，输出 markers_<tag>.json + source_pages_<tag>.json。
支持多册多版本（数一/数二/数三各有独立PDF）。

用法：python scan.py
"""
import pdfplumber, re, json, os, sys, argparse
from collections import defaultdict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# PDF配置：(文件名关键字, 标签)
PDF_CONFIG = [
    ("留白版】880数一高数篇",       "数一_高数"),
    ("留白版】880数一线概篇",       "数一_线概"),
    ("留白版】李林880数二高数篇",   "数二_高数"),
    ("留白版】李林880数二线代篇",   "数二_线代"),
    ("留白】李林880数三高数篇",     "数三_高数"),
    ("留白】李林880数三线概篇",     "数三_线概"),
]

q_pat     = re.compile(r'^\((\d+)\)')
sub_pat   = re.compile(r'^([一二三])、(选择题|填空题|解答题)')
major_pat = re.compile(r'^(基础题|综合题|拓展题)$')
chap_pat  = re.compile(r'^第([一二三四五六七八九十]+)章')
page_pat  = re.compile(r'第\s*(\d+)\s*页')


def cluster_x0(x0_values, threshold=60):
    if not x0_values: return {}, False
    unique = sorted(set(x0_values))
    if len(unique) < 2: return {v: 0 for v in x0_values}, False
    gaps = [(unique[i+1]-unique[i], i) for i in range(len(unique)-1)]
    if not gaps: return {v: 0 for v in x0_values}, False
    max_gap, split_idx = max(gaps, key=lambda x: x[0])
    if max_gap > threshold:
        labels = {}
        for v in x0_values:
            labels[v] = 0 if v <= unique[split_idx] else 1
        return labels, True
    return {v: 0 for v in x0_values}, False


def extract_source_pages(pdf_path):
    source_pages = {}
    with pdfplumber.open(pdf_path) as pdf:
        for pidx, page in enumerate(pdf.pages):
            words = page.extract_words(use_text_flow=False, keep_blank_chars=False,
                                        x_tolerance=3, y_tolerance=3)
            footer_words = [w for w in words if w['top'] > 720]
            if not footer_words: continue
            lines = {}
            for w in footer_words:
                y_key = round(w['top'])
                found = None
                for k in lines:
                    if abs(k - y_key) <= 3: found = k; break
                if found is not None: lines[found].append(w)
                else: lines[y_key] = [w]
            for y, lw in sorted(lines.items()):
                lw.sort(key=lambda w: w['x0'])
                line_text = ''.join(w['text'] for w in lw)
                m = page_pat.search(line_text)
                if m: source_pages[pidx] = int(m.group(1)); break
    return source_pages


def scan_pdf(pdf_path, tag):
    print(f"\n[扫描] {tag} : {os.path.basename(pdf_path)}")
    source_pages = extract_source_pages(pdf_path)
    print(f"  印刷页码: {len(source_pages)}页")

    raw_markers = []
    with pdfplumber.open(pdf_path) as pdf:
        print(f"  页数: {len(pdf.pages)}")
        for pidx, page in enumerate(pdf.pages):
            words = page.extract_words(use_text_flow=False, keep_blank_chars=False)
            page_markers = []
            for w in words:
                txt = w['text']
                m = q_pat.match(txt)
                if m:
                    page_markers.append({'page': pidx, 'top': w['top'], 'x0': w['x0'],
                                         'kind': 'q', 'num': int(m.group(1)), 'raw': txt})
                    continue
                if w['x0'] > 80: continue
                m = sub_pat.match(txt)
                if m:
                    page_markers.append({'page': pidx, 'top': w['top'], 'x0': w['x0'],
                                         'kind': 'sub', 'label': m.group(2), 'raw': txt})
                    continue
                m = major_pat.match(txt)
                if m:
                    page_markers.append({'page': pidx, 'top': w['top'], 'x0': w['x0'],
                                         'kind': 'major', 'label': m.group(1), 'raw': txt})
                    continue
                m = chap_pat.match(txt)
                if m:
                    page_markers.append({'page': pidx, 'top': w['top'], 'x0': w['x0'],
                                         'kind': 'chap', 'raw': txt})
                    continue
            page_markers = _reorder_page(page_markers)
            raw_markers.extend(page_markers)

    markers = []
    for m in raw_markers:
        entry = {'page': m['page'], 'top': m['top'], 'kind': m['kind'],
                 'tag': tag}
        if m['kind'] == 'q': entry['num'] = m['num']
        elif m['kind'] in ('sub', 'major'): entry['label'] = m['label']
        entry['raw'] = m.get('raw', '')
        markers.append(entry)

    kinds = {}
    for m in markers: kinds[m['kind']] = kinds.get(m['kind'], 0) + 1
    print(f"  标记: {kinds}")
    for c in [m for m in markers if m['kind'] == 'chap']:
        print(f"    章: {c['raw']} (PDF第{c['page']+1}页, 印刷第{source_pages.get(c['page'],'?')}页)")
    return markers, source_pages


def _reorder_page(page_markers):
    qs = [m for m in page_markers if m['kind'] == 'q']
    other = [m for m in page_markers if m['kind'] != 'q']
    if len(qs) < 2: return sorted(page_markers, key=lambda m: m['top'])
    q_x0s = [m['x0'] for m in qs]
    labels, is_double = cluster_x0(q_x0s)
    if not is_double: return sorted(page_markers, key=lambda m: m['top'])
    left_q = sorted([m for m in qs if labels.get(m['x0'],0) == 0], key=lambda m: m['top'])
    right_q = sorted([m for m in qs if labels.get(m['x0'],0) == 1], key=lambda m: m['top'])
    return sorted(other, key=lambda m: m['top']) + left_q + right_q


def main():
    for keyword, tag in PDF_CONFIG:
        found = None
        for f in os.listdir(BASE_DIR):
            if keyword in f and f.endswith('.pdf'):
                found = os.path.join(BASE_DIR, f); break
        if not found:
            print(f"[跳过] {tag}"); continue
        markers, sp = scan_pdf(found, tag)
        with open(os.path.join(BASE_DIR, f"markers_{tag}.json"), 'w', encoding='utf-8') as f:
            json.dump(markers, f, ensure_ascii=False, indent=1)
        with open(os.path.join(BASE_DIR, f"source_pages_{tag}.json"), 'w', encoding='utf-8') as f:
            json.dump(sp, f, ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
