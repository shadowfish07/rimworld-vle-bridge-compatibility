# Vanilla Landmarks Expanded - Bridge Compatibility Patch

A small XML-only compatibility patch for RimWorld 1.7 by **shadowfish**.

![Preview](About/Preview.png)

## English

To address the lack of ways to improve certain soft terrains and their limited support for buildings, this patch allows vanilla bridges and the Odyssey DLC's heavy bridges to be built on the following terrains:

- Dry riverbank
- Dry riverbed
- Salt
- Salty sand
- Gravel beach
- Loose pebbles

Requires **Odyssey DLC** and **[Vanilla Landmarks Expanded](https://github.com/Vanilla-Expanded/VanillaLandmarksExpanded)**. Load this patch after both.

The patch adds only `Bridgeable` to six existing terrain definitions. It adds no buildings or assemblies and does not grant `Heavy` support directly. Missing definitions are skipped, and an existing `Bridgeable` entry is not duplicated.

## 简体中文

为解决部分软地缺乏改造方式、限制建筑承重的问题，本补丁允许在以下地形上建造原版桥梁和 Odyssey DLC 的重型桥梁：

- 干涸河岸
- 干涸河床
- 盐地
- 盐沙地
- 砾石滩
- 松散卵石地

需要 **Odyssey DLC** 和 **Vanilla Landmarks Expanded**，加载顺序放在它们之后。

本补丁仅为六个现有地形定义添加 `Bridgeable`，不添加建筑或程序集，也不直接赋予地形 `Heavy` 承重。缺失定义会跳过，已有 `Bridgeable` 不会重复添加。

## Installation / 安装

Place this repository's folder in `RimWorld/Mods/`, with `About/` and `Patches/` immediately inside it. Enable the patch after both dependencies. Back up saves before use.

将仓库文件夹放入 `RimWorld/Mods/`，确保 `About/` 和 `Patches/` 位于该文件夹的第一层，然后启用补丁并排在两个前置之后。使用前请备份存档。

- Version / 版本: `1.0.0`
- RimWorld: `1.7`
- Package ID: `shadowfish.vle.bridgecompatibility`
- More installation and Workshop notes / 详细安装与工坊说明: [docs/Installation-and-Publishing.txt](docs/Installation-and-Publishing.txt)
- Workshop copy / 工坊文案: [English](docs/Workshop-English-Description.txt) · [简体中文](docs/Workshop-简体中文.txt)

## Validation / 验证

24 offline XML/XPath tests passed against the final patch, including checks with locally supplied upstream definitions. These tests do **not** run RimWorld. In-game construction, save/load and interactions with other installed mods have not been tested.

最终补丁通过了 24 项离线 XML/XPath 检查，其中包括使用本地提供的上游定义进行检查。测试**未运行 RimWorld**；尚未进行游戏内施工、读档或模组组合实测。

Run the 17 self-contained tests (Python 3 and `lxml` required):

```sh
python -m pip install -r Tests/requirements.txt
python Tests/test_patch.py
```

Seven additional checks require separately obtained, read-only local source files; these are not distributed here:

```sh
python Tests/test_patch.py --vle-source /path/to/VanillaLandmarksExpanded --core-natural /path/to/Terrain_Natural.xml
```

## License and credits / 许可与致谢

The independently written patch, tests and documentation are provided under the [MIT License](LICENSE). RimWorld and its DLC are by Ludeon Studios. Vanilla Landmarks Expanded is by Oskar Potocki and Sarg Bjornson. No game assemblies, upstream mod files or upstream artwork are redistributed. The preview was created specifically for this patch.
