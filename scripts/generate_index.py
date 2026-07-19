"""
从 segments.json + question-bank 目录生成 index.json。
"""
import json, os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEGMENTS = os.path.join(BASE_DIR, "segments.json")
OUT = os.path.join(BASE_DIR, "index.json")

CHAPTER_SHORT = {1:"ch1",2:"ch2",3:"ch3",4:"ch4",5:"ch5",6:"ch6",7:"ch7",8:"ch8",9:"ch9"}

CHAPTER_NAMES = {
    ("高数",1):"函数、极限、连续",("高数",2):"一元函数微分学",("高数",3):"一元函数积分学",
    ("高数",4):"空间解析几何",("高数",5):"多元函数微分学",("高数",6):"二重积分",
    ("高数",7):"微分方程",("高数",8):"无穷级数",("高数",9):"曲线积分与曲面积分",
    ("线代",1):"行列式",("线代",2):"矩阵",("线代",3):"向量",
    ("线代",4):"线性方程组",("线代",5):"特征值与特征向量",("线代",6):"二次型",
    ("概率论",1):"随机事件与概率",("概率论",2):"随机变量及其分布",
    ("概率论",3):"多维随机变量及其分布",("概率论",4):"随机变量的数字特征",
    ("概率论",5):"大数定律与中心极限定理",("概率论",6):"数理统计",
    ("概率论",7):"参数估计",("概率论",8):"假设检验",
}

# 与 crop.py 保持一致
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


def build():
    segs = json.load(open(SEGMENTS, encoding='utf-8'))
    index = []
    for s in segs:
        subj = s['subject']; exam = s['exam_type']
        major = s['major'] or "未知"; sub = s['sub'] or "未知"
        num = s['num']; cl = s['chap_local']
        chs = CHAPTER_SHORT.get(cl, f"ch{cl}")
        sid = f"{exam}-{subj}-{chs}-{major}-{sub}-{num:02d}"
        key = (subj, cl)
        cdir = CHAPTER_DIRNAME.get(key, f"第{cl}章")
        rel = f"question-bank/{exam}/{subj}/{cdir}/{major}/{sub}/{num:02d}.png"
        entry = {
            "id": sid, "exam_type": exam, "subject": subj,
            "chapter": cl, "chapter_name": CHAPTER_NAMES.get(key, ""),
            "major": major, "sub": sub, "num": num,
            "source_page": s.get("source_page"),
            "image": rel, "has_answer_image": False,
        }
        index.append(entry)
    order = {"数一":0,"数二":1,"数三":2}
    order2 = {"高数":0,"线代":1,"概率论":2}
    index.sort(key=lambda x: (order.get(x["exam_type"],99), order2.get(x["subject"],99), x["chapter"], x["num"]))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(index, f, ensure_ascii=False, indent=1)

    exist = sum(1 for e in index if os.path.exists(os.path.join(BASE_DIR, e["image"])))
    print(f"index.json: {len(index)}条, {exist}文件存在")
    for exam in ['数一','数二','数三']:
        for subj in ['高数','线代','概率论']:
            entries = [e for e in index if e['exam_type']==exam and e['subject']==subj]
            if entries:
                ex = sum(1 for e in entries if os.path.exists(os.path.join(BASE_DIR, e["image"])))
                print(f"  {exam}/{subj}: {len(entries)}条/{ex}存在")
    if exist < len(index): print(f"\n警告: {len(index)-exist}条缺失!")
    else: print("全部匹配!")

if __name__ == '__main__':
    build()
