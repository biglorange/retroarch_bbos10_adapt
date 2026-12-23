# RC1 基线（2026-12-07）

真机验证通过的 VMRP / nano_j2me 版本。

## 内容

```text
cores/vmrp_libretro_qnx.so        306,621 B
  cksum 3651638319
  SHA256 fa93cd481acfae7ed15e945177c2c16f5fc23be9fd9731d9019a98df5733a1af
  MD5    8ef19b66010beee936d6c5828a21a5ca
cores/nano_j2me_libretro_qnx.so  2,895,899 B
  SHA256 83b3a6fb6e00aa1f2d0189e36c36084df645747cdfe918104cff25c4c98b0203

config/retroarch.cfg             部署模板（绝对路径版）
config/per-core/*.cfg            三个 per-core 最小覆盖
config/info/*.info               fceu_next / snes9x_next info
patches/vmrp-exit-letterbox.patch
                                  VMRP 相对原目录的完整源码差异
```

设备上 RA 退出时会把 `data/` 下的路径回写成 `~/cores`、`~/info`、
`~/assets`；`~` 展开为 `appdata/<id>/data`，等价。配置模板保留绝对路径，
便于重新部署。

## 真机验证

- 中文 UI、MaterialUI MHeiM 字体、无 overlay；
- VMRP 320×320 letterbox，540×720 游戏区；
- `gxcb_n.mrp` 与 `中文测试.mrp` 可运行；
- 游戏内退出：RA 保持运行、黑屏 + “Game ended…”，左 Shift 菜单 →
  Close Content → 重新加载 → 再次退出，均正常，无 assistant；
- nano `中文测试.jar` 可运行。

## 回退

`baseline-20261207/` 保存的是退出修复前的版本。
