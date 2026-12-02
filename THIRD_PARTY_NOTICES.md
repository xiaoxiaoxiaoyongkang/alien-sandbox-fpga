# Third-party components

本项目自有源代码与文档采用根目录 MIT 许可。第三方库、字体、硬件文档及其商标保留原权利，不能因根目录许可证而被重新授权。下列 notice 也适用于公开发行的控制器包。

- pyserial3.5: upstream BSD license, reproduced in vendor/licenses/pyserial_LICENSE.txt; universal wheel included for offline controller setup.
- Pillow12.3.0: license reproduced in vendor/licenses/pillow_0.txt; used by asset/verification tools, not required by the controller.
- Yosys/YoWASP/wasmtime: optional verification tools, versions in requirements-verification.txt, binaries not bundled.
- Vivado2023.2 and UNISIM libraries: installed vendor tools required for rebuild/cache replay; not redistributed. The generated cache netlist is included.
- Production bitmap layers are in art/source, separate from actual RTL captures. They were generated with ImageGen and compiled by project scripts; provenance is documented in art/generation_prompts.md. They are not hand-drawn hardware screenshots.

- Windows controller EXE embeds CPython/Tk/pyserial using PyInstaller6.21.0. Runtime licenses are retained in vendor/licenses/python_LICENSE.txt, tk_license.terms, tcl_license.terms, pyinstaller_COPYING.txt and pyserial_LICENSE.txt. PyInstaller bootloader exception remains in the supplied COPYING.
- The optional BGM is procedurally composed by tools/build_controller.py. The Chinese instruction asset is a rendered bitmap; system font files are not redistributed.

## 硬件资料页图

本地 docs/hardware_evidence 中的页图及 references 中的手册来自用户提供的依元素 Minisys 资料，原作者保留权利；这些原件和页图不纳入公开 Git 仓库或公开 board ZIP。公开引脚依据与资料 SHA256 见 docs/HARDWARE.md。系统字体文件不随源代码分发；中文面板为离线字形位图，说明书为已渲染文档，原字体权利不属于本项目 MIT 授权。
