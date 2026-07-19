"""
从 markers_<tag>.json 构建 segments.json，含 exam_type 和 subject 字段。
自动处理线概→线代+概率论拆分。

用法：python build_index.py
"""
import json, re, os, glob

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE_H = 842

CN_NUM = {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,
          '十一':11,'十二':12,'十三':13,'十四':14,'十五':15,
          '十六':16,'十七':17,'十八':18,'十九':19,'二十':20,
          '二十一':21,'二十二':22,'二十三':23}

# 线概→拆分规则：(exam_type, 线代ch范围, 概率论ch范围)
SPLIT_RULES = {
    "数一_线概": ("数一", (10,15), (16,23)),
    "数三_线概": ("数三", (9,14), (15,21)),
}

# 单科目PDF映射: (exam_type, subject)
SINGLE_RULES = {
    "数一_高数": ("数一", "高数"),
    "数二_高数": ("数二", "高数"),
    "数二_线代": ("数二", "线代"),
    "数三_高数": ("数三", "高数"),
}


def parse_chapter_num(raw):
    m = re.match(r'第([一二三四五六七八九十]+)章', raw)
    return CN_NUM.get(m.group(1), 0) if m else 0


def build_segments(markers):
    markers = sorted(markers, key=lambda m: (m['page'], m['top']))
    segments = []
    cur_chap = None; cur_major = None; cur_sub = None

    for i, m in enumerate(markers):
        if m['kind'] == 'chap':
            cur_chap = parse_chapter_num(m['raw'])
            cur_major = None; cur_sub = None; continue
        if m['kind'] == 'major':
            cur_major = m['label']; cur_sub = None; continue
        if m['kind'] == 'sub':
            cur_sub = m['label']; continue
        if m['kind'] == 'q':
            if cur_chap is None: continue
            sp, st = m['page'], m['top']
            # 用下一个任意标记作为终点，但跨页时截断到当页页脚
            if i + 1 < len(markers):
                nm = markers[i+1]
                ep, et = nm['page'], nm['top']
                if ep != sp:  # 下一标记在另一页 → 本题到此页页脚为止
                    ep, et = sp, PAGE_H
            else:
                ep, et = m['page'], PAGE_H
            segments.append({
                'tag': m['tag'], 'chap': cur_chap,
                'major': cur_major, 'sub': cur_sub, 'num': m['num'],
                'start_page': sp, 'start_top': st, 'end_page': ep, 'end_top': et,
            })
    return segments


def main():
    all_segments = []
    for fpath in sorted(glob.glob(os.path.join(BASE_DIR, "markers_*.json"))):
        fname = os.path.basename(fpath)
        tag = fname.replace("markers_", "").replace(".json", "")
        markers = json.load(open(fpath, encoding='utf-8'))
        segments = build_segments(markers)
        print(f"[构建] {tag}: {len(segments)}片段")

        if tag in SPLIT_RULES:
            exam, (cs1, ce1), (cs2, ce2) = SPLIT_RULES[tag]
            for subj, (cs, ce) in [("线代", (cs1, ce1)), ("概率论", (cs2, ce2))]:
                sub = [s for s in segments if cs <= s['chap'] <= ce]
                offset = cs - 1
                for s in sub:
                    s['exam_type'] = exam; s['subject'] = subj
                    s['chap_local'] = s['chap'] - offset
                all_segments.extend(sub)
                print(f"  → {exam}/{subj}: {len(sub)}题 (raw ch{cs}-{ce})")
        elif tag in SINGLE_RULES:
            exam, subj = SINGLE_RULES[tag]
            chaps = sorted(set(s['chap'] for s in segments))
            offset = chaps[0] - 1 if chaps else 0
            for s in segments:
                s['exam_type'] = exam; s['subject'] = subj
                s['chap_local'] = s['chap'] - offset
            all_segments.extend(segments)
            print(f"  → {exam}/{subj}: {len(segments)}题 (raw ch{chaps[0]}-{chaps[-1]}, offset={offset})")

    # 合并 source_pages
    for tag in set(s['tag'] for s in all_segments):
        sp_path = os.path.join(BASE_DIR, f"source_pages_{tag}.json")
        if os.path.exists(sp_path):
            sp = json.load(open(sp_path, encoding='utf-8'))
            for s in all_segments:
                if s['tag'] == tag:
                    src = sp.get(str(s['start_page']))
                    if src is None: src = sp.get(s['start_page'])
                    s['source_page'] = src

    out = os.path.join(BASE_DIR, "segments.json")
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(all_segments, f, ensure_ascii=False, indent=1)
    print(f"\n总计: {len(all_segments)}片段 → {out}")

    for exam in ['数一','数二','数三']:
        for subj in ['高数','线代','概率论']:
            cnt = sum(1 for s in all_segments if s['exam_type']==exam and s['subject']==subj)
            if cnt > 0:
                chs = sorted(set(s['chap'] for s in all_segments if s['exam_type']==exam and s['subject']==subj))
                print(f"  {exam}/{subj}: {cnt}题 ch{chs}")


if __name__ == '__main__':
    main()
