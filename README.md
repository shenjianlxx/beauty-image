# beauty-image

motd 的品牌视觉图：4 个场景，每个有一张用户卡横图和一张 4:5 主视觉。画面用 Python 代码建模，由 Blender Cycles 渲染，没有使用 diffusion。

## 成图

横图 2124 × 1344（用户卡显示尺寸 354 × 224），竖版约 1600 × 2000。都没有文字。

| 场景 | 用户卡 | 主视觉 | 代码 |
|---|---|---|---|
| 静水 | ![](images/still-water-card.jpg) | ![](images/still-water-poster.jpg) | [s1.py](src/s1.py) |
| 藤影 | ![](images/vine-shadow-card.jpg) | ![](images/vine-shadow-poster.jpg) | [s2.py](src/s2.py) |
| 虹雾 | ![](images/iris-mist-card.jpg) | ![](images/iris-mist-poster.jpg) | [s3.py](src/s3.py) |
| 夜光（深色模式） | ![](images/nocturne-card.jpg) | ![](images/nocturne-poster.jpg) | [s4.py](src/s4.py) |

## 目录

- `images/`：最终成图
- `out/`：后期前的 16 位 PNG。`s1`–`s4` 是场景编号，`c` 是用户卡，`p` 是主视觉
- `src/`：`lib.py` 是共用工具，`post.py` 是后期算法，`grade.py` 是各场景的后期参数，`sheet.py` 用来拼对比图
- `canvas/`：设计画布的源文件备份。里面的 `/_blob/...` 图片地址只在原画布中有效，不能直接在本地打开看图。[原画布](https://claude.ai/artifact/VwDZGrnTE8AY5VUiJYqg4f)（默认私有）

## 重新渲染

需要 Python 3.13 和 Apple 芯片的 Mac（代码固定使用 Metal 显卡）。bpy 约 254 MB。在仓库根目录安装：

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python -r requirements.txt
```

脚本使用相对路径，要在 `src/` 里运行。参数依次是：画面类型、尺寸百分比、采样数、输出文件。下面的命令会覆盖 `out/` 里的原始渲染图：

```bash
cd src
../.venv/bin/python s1.py card 150 220 ../out/s1c.png
../.venv/bin/python s1.py poster 133 220 ../out/s1p.png
../.venv/bin/python grade.py s1c s1p
```

快速预览可以用 `50 48`，并输出到 `../out/s1c_t.png`。

`grade.py` 的结果是 `out/*_f.jpg`，不提交到 Git。满意后，再按上面的文件名复制到 `images/`。只调后期时不用重新渲染，改参数后运行 `grade.py` 即可。
