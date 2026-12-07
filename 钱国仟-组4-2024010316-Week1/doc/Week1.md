# Week 1 实验报告

GitHub仓库地址:https://github.com/GSAZS4M/Work_2024010326.git

---

## 一、实验任务

| 序号 | 实验任务 | 主要内容 |
| :--- | :--- | :--- |
| 任务一 | 安装 Ubuntu 20.04 | 下载镜像、创建虚拟机、安装系统并完成基础配置 |
| 任务二 | VS Code 的安装与配置 | 安装 VS Code、安装 C/C++ 与中文扩展、配置 GCC 编译环境 |
| 任务三 | 编写 Markdown 实验报告 | 学习 Markdown 基础语法并撰写本报告 |

---

## 二、实验过程

### 2.1 任务一：安装 Ubuntu 20.04

#### 2.1.1 下载系统镜像

考虑到 Ubuntu 官方源在国内下载速度较慢，选择**清华大学开源软件镜像站**获取镜像。

1. 在浏览器中访问 `https://mirrors.tuna.tsinghua.edu.cn/ubuntu-releases/20.04/`。
2. 在文件列表中找到桌面版镜像 `ubuntu-20.04.6-desktop-amd64.iso`。

![下载 Ubuntu 20.04.6 镜像](../imgs/01-tuna-ubuntu-mirror.png)

*图 1：在清华大学开源软件镜像站下载 Ubuntu 20.04.6 桌面版镜像*

#### 2.1.2 创建虚拟机并挂载镜像

1. 安装并启动 VMware Workstation，选择**新建虚拟机**，安装方式选择"稍后安装操作系统"（也可直接选择 ISO 镜像文件）。
2. 客户机操作系统选择 **Linux → Ubuntu 64 位**，虚拟机命名为 `Ubuntu 64 位`。
3. 分配虚拟硬件资源：内存 **6 GB**、处理器 **2 个**、虚拟硬盘 **60 GB**（SCSI，拆分为单个文件）。
4. 打开**虚拟机设置 → Hardware**，选中 `CD/DVD 2 (SATA)`，勾选右上方 **Connect at power on**，并选择 **Use ISO image file**，路径指向刚下载的 `ubuntu-20.04.6-desktop-amd64.iso`，使虚拟机开机时自动从镜像引导。

![VMware 虚拟机设置](../imgs/02-vmware-vm-settings.png)

*图 2：VMware 虚拟机设置界面，将 CD/DVD 挂载到 Ubuntu 镜像并设置开机连接*

#### 2.1.3 启动安装与基础配置

1. 开启虚拟机，进入 Ubuntu 安装引导界面，选择 **Install Ubuntu** 进入图形化安装向导。
2. 按向导依次完成：语言与键盘布局、网络连接（NAT 模式下自动获取 IP）、安装类型选择"清除整个磁盘并安装 Ubuntu"（60 GB 为虚拟磁盘，不会影响宿主机数据）。
3. 在**创建用户**步骤中设置用户名、计算机名与登录密码，时区按实际所在地选择。
4. 首次登录后进入 **Welcome to Ubuntu** 引导页，完成初始配置。

![Ubuntu 首次启动欢迎界面](../imgs/03-ubuntu-first-boot.png)

*图 3：Ubuntu 20.04 首次启动的 Welcome 引导页，关闭定位服务*


### 2.2 任务二：VS Code 的安装与配置

#### 2.2.1 通过 Ubuntu Software 安装 VS Code

1. 在左侧 Dock 栏点击 **Ubuntu Software** 打开应用商店。
2. 搜索**Visual Studio Code**，点击 **Install** 安装。

![在 Ubuntu Software 中安装 VS Code](../imgs/04-ubuntu-software-vscode.png)

*图 4：在 Ubuntu Software 中搜索并安装 Visual Studio Code*

#### 2.2.2 从终端启动 VS Code

按 `Ctrl + Alt + T` 打开终端，输入 `code` 并回车即可启动 VS Code；之后也可以直接点击 Dock 栏中的 VS Code 图标启动。

```bash
code
```

#### 2.2.3 安装常用扩展

在 VS Code 左侧活动栏点击**扩展**图标（或按 `Ctrl + Shift + X`），搜索并安装以下两个扩展：

| 扩展名称 | 发布者 | 作用 |
| :--- | :--- | :--- |
| C/C++ | Microsoft | 提供 C/C++ 语法高亮、IntelliSense 智能补全与调试支持 |
| Chinese (Simplified) (简体中文) Language Pack | Microsoft | 将 VS Code 界面切换为简体中文 |

安装中文语言包后，编辑器右下角会弹出提示 *"Would you like to change Visual Studio Code's display language to Chinese Simplified and restart?"*，点击 **Change Language and Restart** 重启，界面即切换为简体中文。

![VS Code 扩展与编译器安装提示](../imgs/05-vscode-extensions-gcc.png)

*图 5：已安装 C/C++ 与简体中文扩展，并弹出安装 GCC 编译器的提示*

#### 2.2.4 配置 C/C++ 编译环境

VS Code 本身只是编辑器，不含编译器。打开一个 C++ 文件时，C/C++ 扩展会检测到系统中缺少编译器，并提示安装。按官方文档，安装 GCC 与 GDB 共三步：

```bash
sudo apt update                        # 1. 更新软件包索引
sudo apt install build-essential gdb   # 2. 安装 GCC/G++/make 与 GDB 调试器
gcc --version                          # 3. 验证编译器是否安装成功
```

![VS Code 官方 C++ 编译器安装说明](../imgs/06-vscode-cpp-doc.png)

*图 6：VS Code 官方文档中在 Linux 上安装 C++ 编译器的三个步骤*

也可直接在 VS Code 弹出的提示框中点击 **Install**，或在终端中执行下面这条命令，效果等同于分步执行上述第 1、2 步：

```bash
sudo sh -c 'apt update ; apt install -y build-essential'
```

安装过程中，终端会输出依赖解析与下载进度

![终端安装 build-essential](../imgs/07-terminal-build-essential.png)

*图 7：终端中通过 apt 安装 build-essential 工具链*

安装完成后执行 `gcc --version`、`gdb --version`，若能正常输出版本信息，说明编译与调试环境已配置完成，可在 VS Code 中编写并调试 C/C++ 程序。

#### 2.2.5 编译运行 hello.c 与 hello.cpp

在 `~/Desktop/test/output` 目录下新建 `hello.c` 与 `hello.cpp`，两个文件都只输出一行 `Hello World!`：

```c
#include <stdio.h>

int main(void) {
    printf("Hello World!\n");
    return 0;
}
```

**① 确认编译器是否齐全。** 第一次编译时提示找不到 gcc，于是先安装并确认 gcc 与 g++：

```bash
sudo apt install gcc g++
```

终端提示 gcc、g++ 的 `4:9.3.0-1ubuntu2` 版本均已是最新、无需新装（图 8），说明编译器本身并不缺少，问题出在后面的配置上。

![安装并确认 gcc 与 g++](../imgs/08-install-gcc-g++.png)

*图 8：执行 sudo apt install gcc g++，提示两者的 9.3.0 版本均已是最新*

**② 编译 C 与 C++。** 使用下面的命令分别编译两个源文件：

```bash
gcc hello.c   -o hello    # 编译 C 程序
g++ hello.cpp -o hello    # 编译 C++ 程序
./hello                   # 运行生成的可执行文件
```

先编译 `hello.c` 一切正常；随后编译 `hello.cpp` 却失败，报错信息指向 C 的编译配置。原因是 VS Code 第一次编译 C 文件时，自动在 `.vscode` 目录下生成了 `tasks.json` 与 `launch.json`，其中的编译命令被固定为 `gcc`；切换到 C++ 后，VS Code 仍沿用这份"C 的配置"去编译 C++ 源码，因此编译失败。

**③ 两种解决办法。**

- **方法一：先删配置再编译。** 在编译 C++ 之前，删除 `.vscode` 目录下由 gcc 生成的 `tasks.json` 与 `launch.json`（或直接删除整个 `.vscode` 目录），让 VS Code 按当前语言重新生成配置；反过来从 C++ 切回 C 时同样处理。
- **方法二：安装一键编译插件。** 安装扩展 **C/C++ Compile Run**（danielpinto8zz6），打开 `.c` 或 `.cpp` 文件后按 `F6` 即可直接编译并运行，按 `F7` 可在运行前自定义参数、按 `F5` 调试，既不用手工维护 json，也不用在两个源文件之间来回删除配置。

![C/C++ Compile Run 扩展](../imgs/09-plugin-compile-run.png)

*图 9：C/C++ Compile Run 扩展，支持 F6 一键编译运行、F5 调试*

**④ 运行结果。** 在 `~/Desktop/test/output` 目录下执行 `./hello`，终端正确输出 `Hello World!`（图 10）；至此 `hello.c` 与 `hello.cpp` 均可正常编译运行，编译环境配置完成。

![运行 hello 程序](../imgs/10-run-hello.png)

*图 10：在 ~/Desktop/test/output 下执行 ./hello，输出 Hello World!*

---

## 三、遇到的问题与解决方法

| 序号 | 问题现象 | 原因分析 | 解决方法 |
| :---: | :--- | :--- | :--- |
| 1 | 没有 U 盘，无法安装 Windows + Ubuntu 双系统 | 物理机安装需先用 U 盘制作启动盘，并调整 BIOS 启动项 | 改用 VMware Workstation 虚拟机安装 Ubuntu，不影响原 Windows 系统，还可随时快照与回滚 |
| 2 | 编写 C++ 程序时提示找不到编译器 | 系统未安装 gcc/g++，VS Code 仅提供编辑功能 | `sudo apt update` 后执行 `sudo apt install -y build-essential gdb`，再用 `gcc --version` 验证 |
| 3 | 官方源下载镜像与安装软件速度慢 | 官方服务器在境外，访问带宽受限 | 镜像改用清华大学 TUNA 镜像站下载；软件源也可换成国内镜像源加速 |
| 4 | 编译完 `hello.c` 后再编译 `hello.cpp` 失败 | 编译 C 时 VS Code 在 `.vscode` 下生成的 `tasks.json`、`launch.json` 把编译器固定为 gcc，切换到 C++ 后仍沿用旧配置 | 编译 C++ 前删除这两个 json（或整个 `.vscode` 目录）重新生成，反之亦然；或安装 C/C++ Compile Run 扩展，按 `F6` 一键编译运行 |

## 四、总结与心得

### 4.1 实验总结

本次实验完成了从零搭建 Linux 开发环境的完整流程：在 VMware Workstation 中创建虚拟机并安装 Ubuntu 20.04.6 LTS，完成用户、网络与隐私等基础配置；通过 Ubuntu Software 安装 VS Code，配置 C/C++ 与简体中文扩展，并使用 `build-essential` 与 `gdb` 补齐编译调试工具链；最后学习 Markdown 语法，完成本报告的撰写与排版。三项任务均按预期完成，环境可直接用于后续实验。

### 4.2 心得体会

1. **虚拟机是低成本的实验方案。** 在缺少 U 盘、又不希望改动宿主机系统的条件下，虚拟机既能完整复现 Linux 环境，又能通过快照快速恢复到干净状态，很适合反复试错的课程实验。
2. **编辑器与环境要分清。** 一开始以为装上 VS Code 就能直接编译 C++，实际上 VS Code 只负责编辑，编译、链接、调试分别依赖 gcc/g++、make 与 gdb，三者缺一不可。理解这条"工具链分工"后，配置环境时的报错就不再难以定位。
3. **遇到问题先看现象再找原因。** 无论是没有 U 盘无法安装双系统、`gcc` 未安装，还是镜像下载速度慢，都有明确的提示信息或可复现的现象；按"现象 → 原因 → 解决"的顺序排查，比盲目搜索更高效。
4. **文档与排版同样重要。** 实验过程只有配上清晰的分步说明和对应的截图，才能让他人复现；Markdown 的标题层级、列表与表格能让报告结构一目了然，截图统一命名、按序编号也让图文对应更加清楚。

---

## 参考链接

- 清华大学开源软件镜像站 Ubuntu 20.04 镜像目录：<https://mirrors.tuna.tsinghua.edu.cn/ubuntu-releases/20.04/>
- VS Code 官方文档：在 Linux 上配置 C++ 环境：<https://code.visualstudio.com/docs/cpp/config-linux>
