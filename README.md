# 菲律宾政府关系图 · Who Holds Office

线上地址：<https://jyb635050-ai.github.io/ph-gov-map/>

也可以双击 `index.html` 在本机打开，不需要安装任何东西。数据截至 **2027-01-01**。
联网时地图会多显示道路和水系；断网时行政区、人物和关系图照常可用。

## 看什么

| 页面 | 内容 |
|---|---|
| 地图 | 大区 → 省 → 市镇 → 村。每一级显示现任、得票、任期、上几任、下次选举 |
| 国家机构 | 总统与内阁、参议院、众议院、最高法院、独立机构 |
| 家族与财团 | 313 个政治家族、18 个财团，以及它们之间有记录的关系 |

底部可以切换地图颜色：党派、家族、任期。`/` 或 `⌘K` 打开搜索，支持中英文。

## 数据来源

| 内容 | 来源 |
|---|---|
| 正副省长、正副市镇长、议员得票 | 选举委员会 COMELEC 2025 官方计票 |
| 选后变动、历任、履历、亲属 | 英文维基百科（CC BY-SA）、Wikidata，重要变动另查新闻 |
| 内阁与国家机构 | 菲律宾通讯社 PNA 2026-12 年终报道、维基百科、机构官网 |
| 税务局各税区 | BIR 官网 Weekender Briefs |
| 圣托马斯市、八打雁省各部门 | 市政府、DTI、BFP、PEZA 官网和 2026 年新闻，逐条附链接 |
| 人口、面积 | 2024 年人口普查、登记土地面积 |
| 边界 | PSA / NAMRIA 行政区划 |
| 头像 | 维基共享资源与圣托马斯市政府网站；人物卡片底部有作者和许可 |

## 标签的意思

- **官方计票与百科一致**：两个独立来源相同
- **仅官方计票**：只有 COMELEC 一个来源
- **选后变动**：当选人已去世、被取消资格、停职或离任，旁边写明原因和出处
- **资料较旧**：来源早于 2026 年，联系前先打电话确认

## 已知的缺口

- 全国没有公开的村长名单，只有圣托马斯市有（2024-12 的旧页面）。
- 5 个邦萨摩洛和苏禄的镇查不到 COMELEC 结果，用的是维基百科。
- 姓氏相同不等于亲属。只有资料明确写出的亲属关系才会连线。
- 部分官员没有可自由使用的照片，或合影里分不清是谁，显示姓名缩写。

## 更新数据

原始数据和抓取脚本在 `tools/raw.tar.gz`（只在本机，不上传），手工核实的内容在 `tools/src/*.json`。

```bash
mkdir -p /tmp/phg && tar xzf tools/raw.tar.gz -C /tmp/phg
```

```bash
cd /tmp/phg && python3 ~/Desktop/ph-gov-map/tools/build_data.py $PWD ~/Desktop/ph-gov-map && python3 ~/Desktop/ph-gov-map/tools/build_out.py $PWD ~/Desktop/ph-gov-map && python3 verify.py
```

- 有人上任或离任：市镇长改 `tools/src/changes.json`，部门负责人改 `tools/src/offices.json`，内阁和机构改 `tools/src/national.json`，再运行上面的命令。
- 头像：先运行 `dl4.py 0` 补下载原图，再运行 `build_img.py`（需要 Pillow；人脸裁切用 macOS 自带的 Vision）。维基共享资源限流很严，脚本会自动等待。
- `verify.py` 会把网站文件逐条对照 COMELEC 原始计票；`mislink.py` 和 `dupes.py` 检查同名错配（例如议员被连到同名歌手）。每次更新后都要运行。
