"""
裁图脚本 — 纯坐标裁剪。支持多册多版本PDF。

用法：python crop.py [--exam 数一] [--subject 高数] [--chap 1]
"""
import json, os, sys, argparse
import fitz
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DPI, SCALE = 150, 150/72.0
PAGE_H_PT = 842
HEADER_MARGIN, FOOTER_MARGIN = 42, 780
PAD_TOP = 15
GAP_BEFORE_NEXT = 12  # pt，在下一题标记上方留空白

# 线代矩阵/行列式题需要更宽松的裁剪范围
PAD_TOP_LINDAI = 25
GAP_BEFORE_NEXT_LINDAI = 8
OUT_DIR = os.path.join(BASE_DIR, "question-bank")

# 章节目录名（按科目+本地章节号）
CHAPTER_DIRNAME = {
    ("高数",1):"第一章_函数极限连续",("高数",2):"第二章_一元函数微分学",
    ("高数",3):"第三章_一元函数积分学",("高数",4):"第四章_空间解析几何",
    ("高数",5):"第五章_多元函数微分学",("高数",6):"第六章_二重积分",
    ("高数",7):"第七章_微分方程",("高数",8):"第八章_无穷级数",
    ("高数",9):"第九章_曲线积分与曲面积分",
    ("线代",1):"第一章_行列式",("线代",2):"第二章_矩阵",
    ("线代",3):"第三章_向量",("线代",4):"第四章_线性方程组",
    ("线代",5):"第五章_特征值与特征向量",("线代",6):"第六章_二次型",
    ("概率论",1):"第一章_随机事件与概率",("概率论",2):"第二章_随机变量及其分布",
    ("概率论",3):"第三章_多维随机变量及其分布",("概率论",4):"第四章_随机变量的数字特征",
    ("概率论",5):"第五章_大数定律与中心极限定理",("概率论",6):"第六章_数理统计",
    ("概率论",7):"第七章_参数估计",("概率论",8):"第八章_假设检验",
}

# tag → PDF文件关键字
TAG_KEYWORDS = {
    "数一_高数":"留白版】880数一高数篇",
    "数一_线概":"留白版】880数一线概篇",
    "数二_高数":"留白版】李林880数二高数篇",
    "数二_线代":"留白版】李林880数二线代篇",
    "数三_高数":"留白】李林880数三高数篇",
    "数三_线概":"留白】李林880数三线概篇",
}


def pt_to_px(pt): return int(pt*SCALE)


class PdfRenderer:
    def __init__(self, pdf_path):
        self.doc = fitz.open(pdf_path); self._cache = {}
    def page_img(self, pidx):
        if pidx not in self._cache:
            pix = self.doc[pidx].get_pixmap(dpi=DPI)
            self._cache[pidx] = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return self._cache[pidx]
    def close(self): self.doc.close()


def crop_segment(seg, renderer):
    sp, st = seg['start_page'], seg['start_top']
    ep, et = seg['end_page'], seg['end_top']
    # 线代使用更宽松的参数（矩阵/行列式需要更多空间）
    is_lindai = seg.get('subject') == '线代'
    pad_top = PAD_TOP_LINDAI if is_lindai else PAD_TOP
    gap = GAP_BEFORE_NEXT_LINDAI if is_lindai else GAP_BEFORE_NEXT
    start_px = max(0, pt_to_px(max(HEADER_MARGIN, st) - pad_top))
    # 下边界：下一题标记上方留 gap pt 空白
    end_pt = max(HEADER_MARGIN, min(FOOTER_MARGIN, et) - gap)
    end_px = min(pt_to_px(PAGE_H_PT), pt_to_px(end_pt))
    # 安全保护：如果间隙太小（下一题紧贴本题），退回到页脚边界
    if end_px <= start_px:
        end_px = pt_to_px(FOOTER_MARGIN)
    if sp == ep:
        return renderer.page_img(sp).crop((0, start_px, renderer.page_img(sp).width, end_px))
    else:
        parts = [renderer.page_img(sp).crop((0, start_px, renderer.page_img(sp).width, pt_to_px(FOOTER_MARGIN)))]
        hp = pt_to_px(HEADER_MARGIN); fp = pt_to_px(FOOTER_MARGIN)
        for mid in range(sp+1, ep): parts.append(renderer.page_img(mid).crop((0, hp, renderer.page_img(mid).width, fp)))
        last_px = max(hp + 1, end_px)  # 确保最后一页裁剪高度有效
        parts.append(renderer.page_img(ep).crop((0, hp, renderer.page_img(ep).width, last_px)))
        out = Image.new('RGB', (parts[0].width, sum(p.height for p in parts)), 'white')
        y = 0
        for p in parts: out.paste(p, (0, y)); y += p.height
        return out


def get_output_path(seg):
    key = (seg['subject'], seg['chap_local'])
    chap_dir = CHAPTER_DIRNAME.get(key, f"第{seg['chap_local']}章")
    major_dir = seg['major'] or "未知"
    sub_dir = seg['sub'] or "未知"
    return os.path.join(OUT_DIR, seg['exam_type'], seg['subject'], chap_dir, major_dir, sub_dir, f"{seg['num']:02d}.png")


def find_pdf(tag):
    kw = TAG_KEYWORDS.get(tag, '')
    for f in os.listdir(BASE_DIR):
        if kw in f and f.endswith('.pdf'): return os.path.join(BASE_DIR, f)
    return None

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--exam'); p.add_argument('--subject'); p.add_argument('--chap', type=int)
    p.add_argument('--segments', default=os.path.join(BASE_DIR, 'segments.json'))
    args = p.parse_args()

    segs = json.load(open(args.segments, encoding='utf-8'))
    if args.exam: segs = [s for s in segs if s['exam_type'] == args.exam]
    if args.subject: segs = [s for s in segs if s['subject'] == args.subject]
    if args.chap: segs = [s for s in segs if s['chap_local'] == args.chap]

    print(f"待裁: {len(segs)}题 (上{PAD_TOP}pt, 下=下一题上方{GAP_BEFORE_NEXT}pt)")

    # 按tag分组
    by_tag = {}
    for s in segs: by_tag.setdefault(s['tag'], []).append(s)

    total = 0
    for tag, tsegs in by_tag.items():
        pdf = find_pdf(tag)
        if not pdf: print(f"[错误] 找不到 {tag} 的PDF"); continue
        print(f"\n[裁切] {tag}: {len(tsegs)}题 | {os.path.basename(pdf)}")
        r = PdfRenderer(pdf)
        for seg in tsegs:
            try:
                img = crop_segment(seg, r)
                op = get_output_path(seg)
                os.makedirs(os.path.dirname(op), exist_ok=True)
                img.save(op, 'PNG')
                total += 1
                if total % 100 == 0: print(f"  进度: {total}/{len(segs)}")
            except Exception as e:
                print(f"  [错误] {seg.get('subject','')} ch{seg.get('chap_local','')} #{seg.get('num','')}: {e}")
        r.close()
    print(f"\n完成! {total}/{len(segs)} → {OUT_DIR}")


if __name__ == '__main__':
    main()
