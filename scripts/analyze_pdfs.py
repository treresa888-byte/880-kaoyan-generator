"""分析两本PDF的结构：页数、页眉页脚位置、标记识别情况"""
import pdfplumber, re, json, os, sys
sys.stdout.reconfigure(encoding='utf-8')

PDF_DIR = r"C:\Users\Windows11\Desktop\小螃蟹爱工作"
PDFS = {
    "高数": os.path.join(PDF_DIR, "【A4紧凑版】880数一高数篇做题本(1).pdf"),
    "线概": os.path.join(PDF_DIR, "【A4紧凑版】880数一线概篇做题本(1).pdf"),
}

q_pat = re.compile(r'^\((\d+)\)')
sub_pat = re.compile(r'^([一二三])、(选择题|填空题|解答题)')
major_pat = re.compile(r'^(基础题|综合题|拓展题)$')
chap_pat = re.compile(r'^第([一二三四五六七八九十]+)章')

for subject, pdf_path in PDFS.items():
    print(f"\n{'='*60}")
    print(f"分析: {subject}")
    print(f"{'='*60}")

    with pdfplumber.open(pdf_path) as pdf:
        print(f"总页数: {len(pdf.pages)}")

        # 测量每页的顶部/底部文字位置
        all_top_mins = []
        all_bot_maxs = []
        for pidx, page in enumerate(pdf.pages):
            words = page.extract_words(use_text_flow=False, keep_blank_chars=False)
            if words:
                all_top_mins.append(min(w['top'] for w in words))
                all_bot_maxs.append(max(w['bottom'] for w in words))

        # 找典型的页眉页脚位置（排除封面页的特殊值）
        top_sorted = sorted(all_top_mins)
        bot_sorted = sorted(all_bot_maxs, reverse=True)
        print(f"页眉top范围: min={min(all_top_mins):.0f}, median(跳过前2页)={top_sorted[3] if len(top_sorted)>3 else top_sorted[0]:.0f}")
        print(f"页脚bottom范围: max={max(all_bot_maxs):.0f}, median={bot_sorted[3] if len(bot_sorted)>3 else bot_sorted[0]:.0f}")

        markers = []
        for pidx, page in enumerate(pdf.pages):
            words = page.extract_words(use_text_flow=False, keep_blank_chars=False)
            for w in words:
                if w['x0'] > 80:
                    continue
                txt = w['text']
                m = q_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'top': w['top'], 'kind': 'q', 'num': int(m.group(1)), 'raw': txt})
                    continue
                m = sub_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'top': w['top'], 'kind': 'sub', 'label': m.group(2), 'raw': txt})
                    continue
                m = major_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'top': w['top'], 'kind': 'major', 'label': m.group(1), 'raw': txt})
                    continue
                m = chap_pat.match(txt)
                if m:
                    markers.append({'page': pidx, 'top': w['top'], 'kind': 'chap', 'raw': txt})
                    continue

        print(f"\n标记总数: {len(markers)}")
        kinds = {}
        for m in markers:
            kinds[m['kind']] = kinds.get(m['kind'], 0) + 1
        print(f"各类标记: {kinds}")

        chaps = [m for m in markers if m['kind'] == 'chap']
        for c in chaps:
            print(f"  章: {c['raw']} (第{c['page']+1}页)")

        print("\n前20个标记:")
        for m in markers[:20]:
            raw = m.get('raw','')
            print(f"  p{m['page']+1:03d} top={m['top']:6.1f} {m['kind']:5s} {raw}")

        # 保存
        out_path = os.path.join(PDF_DIR, f"markers_{subject}.json")
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(markers, f, ensure_ascii=False, indent=1)
        print(f"\n标记已保存至: {out_path}")

print("\n\n分析完成!")
