# 880 题模拟卷生成器

## 在新设备上运行

1. 把整个 `小螃蟹爱工作` 文件夹拷贝到新设备
2. 安装 Python 3（如果还没有）
3. 安装依赖：
   ```
   pip install -r requirements.txt
   ```
4. 双击 `启动服务器.bat`，或命令行运行：
   ```
   python server.py 8080
   ```
5. 浏览器打开 `http://localhost:8080`

如果换端口，把 `8080` 换成其他数字即可。

## 文件夹说明

| 文件/目录 | 用途 |
|-----------|------|
| `server.py` | 本地服务器 |
| `index.html` | 网页界面 |
| `index.json` | 题库索引（已生成好） |
| `exam-scope.json` | 考纲范围 |
| `draw-rules.json` | 抽题数量规则 |
| `question-bank/` | 裁好的题目图片（已生成好） |
| `scripts/` | 扫描/构建/裁图脚本（如需重新处理PDF时使用） |
| `启动服务器.bat` | Windows 一键启动 |

## 重新处理 PDF

如果换了新的 PDF 源文件，按顺序运行：

```
python scripts/scan.py          # 扫描 PDF → markers
python scripts/build_index.py   # 构建片段 → segments.json
python scripts/crop.py          # 裁图 → question-bank/
python scripts/generate_index.py # 生成索引 → index.json
```
