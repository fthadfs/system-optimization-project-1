# 基于LLVM BOLT的Lua字符类匹配优化

提交版本为L版，平台为Linux x86-64。Docker镜像包含修改后的llvm-bolt、原始Lua5.4.7可执行文件、训练记录、三份英文语料和复现脚本。无需联网、安装LLVM或重新编译Lua。请使用Linux容器，计时建议在原生x86-64处理器上进行。

## 一、从提交目录启动

在README.md所在目录打开终端，依次执行以下命令。第一条只需执行一次。

```sh
docker load -i docker/bolt-lua-l.tar
docker run --rm --network none bolt-lua-l:2026.11
```

默认quick模式先用同一份Lua和profile.fdata分别生成A版和L版，随后检查改写日志、.text机器码、L版的只读表和匹配输出，再交替计时。出现“PASS: rewrite and correctness checks”且进程退出码为0表示改写和正确性检查通过。计时结果单独报告，不以速度决定是否通过。快速测试的每项任务只做6组配对，仅用于验证流程。

## 二、更多测试

| 命令末尾参数 | 操作 |
|---|---|
| quick | A与L。3种长文本词频、短文本及非目标模式共9项，6组配对 |
| check | A、B、M、L、ML共5个版本，72项任务，验证完整输出，不测速 |
| full | 在check的基础上复现报告表10所在的查表顺序实验。每轮每项24组，共2轮，累计20736次计时，耗时较长 |

```sh
docker run --rm --network none bolt-lua-l:2026.11 check
docker run --rm --network none bolt-lua-l:2026.11 full
```

默认结果位于容器的/tmp/results。上面命令使用--rm，容器退出后仅保留终端输出。若要保留日志和CSV，可改用以下命令。请确保容器名和目标目录未被占用。最后一条仅移除本次已退出的容器。

```sh
docker run --name bolt-lua-results --network none bolt-lua-l:2026.11 full
docker cp bolt-lua-results:/tmp/results ./results
docker rm bolt-lua-results
```

结果包含各版本的改写日志。计时模式另有times.csv逐次计时和summary.csv配对统计。时间列ns为纳秒，ref_ms和test_ms为毫秒。paired_median_pct是每组按“（参照耗时－待测耗时）÷参照耗时×100%”计算后取的中位数，正值表示变快，负值表示变慢。wins为待测版本更快的配对次数。full中C表示第二次运行A，用于观察自然波动。round1_pct、round2_pct分别统计两轮，合并值取48组配对改善率的中位数。

脚本固定在容器可用的首个逻辑CPU上，设置LC_ALL=C。长文本计时包含启动、读取、匹配和统计。短文本在同一进程内重复创建迭代器并取完结果。BOLT改写和输出校验不计入这些运行时间。不同CPU、虚拟化及后台负载会影响测量，特别是小幅回退。

## 三、开关及适用范围

A为关闭新增功能的BOLT基准，L为首尾优先查表共享循环版。B和M逐项比较类别，分别采用首尾优先和中间优先。L和ML采用相同的两种顺序，改为查表。原始Lua只作正确性参照。脚本每次现场生成各版程序，未使用保存的优化程序代替改写。报告中早期的五模式及缓存实验用于说明方案取舍，未打包为本次最终优化选项。

如需手工复查，先打开容器内的终端。

```sh
docker run --rm -it --network none --entrypoint /bin/bash bolt-lua-l:2026.11
```

在容器内执行以下命令。四个新增选项省略时关闭本项目优化。默认关闭，主开关为-lua-gmatch-selector-first。

```sh
cd /project/tests
llvm-bolt --version
llvm-bolt workload/lua -data=workload/profile.fdata -lite=0 -reorder-blocks=ext-tsp -three-way-branch -o /tmp/A
llvm-bolt workload/lua -data=workload/profile.fdata -lite=0 -reorder-blocks=ext-tsp -three-way-branch -lua-gmatch-selector-first -lua-scan-shared -lua-shape-first -lua-class-map -o /tmp/L
/tmp/A scripts/task.lua workload/novel '%a+' frequency
/tmp/L scripts/task.lua workload/novel '%a+' frequency
```

L版日志应出现“LUA-CLASS-MAP: 256 entries, 1024 bytes”和“LUA-ALPHA changed: classes=22 loops=1”。两次词频任务应打印相同的总词数和the出现次数。日志中的1070700是训练时原代码块的执行次数。

仅对已验证的Lua构建生效。运行时只接受string.gmatch的22种完整三字节模式，第二个字母为a、c、d、g、l、p、s、u、w、x、z或相应大写，首尾固定为百分号和加号。其他模式如%!+、cat、%a*、%a+!+走原始通用路径。该路径仍可能有额外开销，尚未实现所有非目标负载无回退。验证包括18512组基本用例、1904组边界用例、878次首次请求及所选任务的真实输出。参数表和代码段校验针对随附构建。另行编译时若机器码有变化，需要独立检查差异。

## 四、源码补丁和测试材料

- patch/bolt-lua.patch修改bolt/lib/Rewrite/BinaryPassManager.cpp和bolt/lib/Core/BinaryEmitter.cpp，新增bolt/include/bolt/Core/LuaClassParams.inc。
- tests/run.py为镜像入口，tests/scripts包含6个Lua脚本，tests/workload包含原始解释器、训练记录和输入。tests/text-digests.json记录报告中5个版本的.text指纹，仅用于校验。
- 镜像内的/project包含相同的README、patch和tests，llvm-bolt位于/usr/local/bin。镜像使用非root用户执行。
- LLVM基准为2026年11月2日的[llvm-project提交](https://github.com/llvm/llvm-project/commit/3bd152ddbb6df45e0e07d6c9e9eb1573dcfd3dc6)。使用X86、Debug、断言开启的构建。下列为可选源码检查步骤，请在该提交的干净源码根目录运行，将补丁路径替换为实际位置。镜像复现不需要此步骤。

```sh
git rev-parse HEAD
git apply --check /path/to/patch/bolt-lua.patch
git apply /path/to/patch/bolt-lua.patch
cmake -S llvm -B build -G Ninja -DLLVM_ENABLE_PROJECTS=bolt -DLLVM_TARGETS_TO_BUILD=X86 -DCMAKE_BUILD_TYPE=Debug -DLLVM_ENABLE_ASSERTIONS=ON
cmake --build build --target llvm-bolt
```

## 五、材料来源

Lua5.4.7使用本项目固定构建，见[Lua源码与许可](https://www.lua.org/license.html)。LLVM及Lua的许可保存在tests/licenses。输入文件沿用报告中的原始字节，novel对应Pride and Prejudice.txt，biology对应First course in biology.txt，stations对应ghcnd-stations.txt。英文书籍保留随附的原始文本说明，气象站名录来自[NOAA GHCN-Daily](https://www.ncei.noaa.gov/pub/data/ghcn/daily/ghcnd-stations.txt)。
