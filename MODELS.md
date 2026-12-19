# 图案生成、依赖与使用边界

## 生成方式

本工程无需模型权重，无推理服务、在线生图、DeepSeek 调用、API 密钥、定位或遥测。没有模型提供方、型号、权重下载、安装路径或模型许可要求。程序运行时仅访问本机服务，离线仍可完成制稿、协作、校样和取件。

`drawing.py` 的 `render` 以主题和构图序号设定本地确定性伪随机序列，绘制弧券、日影、连续砖花与街牌，按主题或指定色板排版，再用本机中文字库栅格化。历史建筑采用抽象意象，不据此判断具体建筑原貌。图形由项目代码绘制，未导入外部照片、真人形象或第三方图案。

AI 参与构图程序的编写。图面右下「AI生成」、PNG iTXt AIGC 及 CSV 来源说明保留。AI 标识与来源复核属于文件技术检查，不能据此推定知识产权或商用许可。

## 可核验的本地组件

| 用途 | 已验证版本与来源 | 许可与安装 |
|---|---|---|
| 本地 HTTP、SQLite 与业务逻辑 | [Python](https://www.python.org/) 3.12.14，标准库 sqlite3 | Python Software Foundation License，使用 Windows x64 Python 3.12 |
| PNG 绘制和校样 | [Pillow](https://python-pillow.org/) 13.0.0 | 安装包元数据 License-Expression 为 MIT-CMU，安装到项目 .venv |
| 导出件独立解码 | [PyPNG](https://gitlab.com/drj11/pypng) 0.20220715.0 | MIT，测试使用。可从 requirements.txt 安装，原 vendor 也保留该版本及许可 |
| 中文文字 | Windows 本机微软雅黑 msyh.ttc、msyhbd.ttc | 由系统提供，不随工程分发。实际商用须另行核对字体授权 |

安装方法见 [README](README.md)。无需安装显卡组件。用 `python -m pip show Pillow pypng` 核对当前解释器的版本。缺少 Pillow 或微软雅黑时，启动器会提示补齐依赖。没有自动外发或切换云端的后备路径。Node、Playwright、Edge 与 FFmpeg 仅用于复测或录屏，业务服务不依赖这些开发工具。
