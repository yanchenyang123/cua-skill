---
name: asset-crossapp-tasks
description: >-
  Author event-driven Mac-CUA tasks by chaining what each app can leave
  behind. Use when creating or reviewing task packages, their setup, or
  their evaluation across Finder, Calendar, System Settings, Notes,
  TextEdit, Mail, Reminders, Numbers, Excel, PowerPoint, Photoshop,
  美图秀秀, WPS, 剪映, Figma, Chrome, Safari, and Firefox. Read apps.md
  for capabilities, then write workflows before any task.json.
---

# 跨应用出题

出题按下面三步走，一步做完再做下一步。不要写一个 Python 脚本把题库批量印出来。每道题的 `task.json`、`initial_setup.py`、`evaluation.py` 按这一件事自己的成品来写。

若这场指定了职业，先读 [occupations.md](occupations.md)，只扮演那一个职业，只用他的应用和他要处理的事。

题面是英文。它写一件事办完之后，各个应用里是什么状态。不写菜单、按钮、分步清单，也不写「打开这份 txt，按里面的字段写出那个文件」。

## 1. 先读能力表

读 [references/asset-crossapp-tasks-apps.md](references/asset-crossapp-tasks-apps.md)。每一节是这个应用里能做完的一块工作：比一次点击大，比跨应用的整件事小。

能力表不是题单。不要把某一条改写成一道题，也不要按应用各出一道。跨应用的组装在下一步。Figma 没有随题离线文件时不进工作流。

## 2. 再把动作串成一件事

在套件目录写 `workflows.md`，再写任何 `task.json`。一行是一件事，不是一个应用的配额。

一件事跨多个应用。接点是前一个应用留下的状态，后一个应用必须用到它。例如日历上这场事的日期被写进未发送的草稿，表里算出来的对象决定剪映用哪一条素材、Finder 里哪一批文件归到一起。文件是这件事的材料。题面不把材料翻译成输出路径、像素、标题、日期或标签色。

列要有：草案 id、这件事、串上的应用和动作、接点、评分顺着哪条链查、用哪几份现有文件、题面里不能写出的事实。

从已验证并登记的职业素材索引选原件。历史素材目录可以继续复用。新增公开、合成或派生素材按 [素材建设技能](asset-wanter.md) 登记来源、用途、许可与验证结果。离线确定性题包使用已取得的文件，复制后再使用。若在线获取本身是题目目标，先确认镜像可访问，并确保评分可以独立核对证据。

现有原件撑不起工作交接时，在 `needs-assets.yaml` 记录缺少的业务事实、应用和可复用场景。优先补同一业务事件的关联原件。避免用字段表代替业务原件。

选题时先写清可审计的原始事实、应用间交接的内容和可读取的得分证据。按业务目标、传递事实和验收结果去重。同一应用组合可以服务不同委托。

细节和反例在 [references/asset-crossapp-tasks-examples.md](references/asset-crossapp-tasks-examples.md)。

## 3. 按一行写成一道题，审过再收

打包后用最终题面、实际输入、初始化和评分条款逐项反查[工作流交接记录](references/occupational-case-design-workflow-handoff.md)。逐项定位判断仍在哪里发生、保留约束在哪里生效、下游读取什么结果。任何关键环节在打包中丢失时，返工或重定范围与难度。

按 `workflows.md` 的一行写一道题，写完再写下行。题目落在套件的 `tasks/<id>/`。

从库里复制进这道题的 `tasks/<id>/assets/`。`inputs[].source` 是套件根下的相对路径，不能指向素材库。`destination` 是客户机路径。平台在初始化前把 source 拷到 destination。题面只写客户机路径。

`initial_setup.py` 只做开场：退出这道题要用的应用。偏好若是这件事的一部分，把要改的那一项写成要求的反面，把要求保持不动的那一项写成原值。里面不能有得分答案，不能替人把事件、书签、单元格或导出文件做好。

`evaluation.py` 顺着这条链读成品。后一个应用里的结果，必须和前一个应用从原件得到的事实是同一件。合计、尺寸、时长从没有被改过的输入重算。题面说不许改的文件，用库里原件的哈希去对。返回 `{"status":"graded","score":0|1,"details":...}`。只用标准库。评分不启动应用去把活干完。

核对时：Finder 标签读 `com.apple.metadata:_kMDItemUserTags`，颜色名是 Red、Orange、Yellow、Green、Blue、Purple、Gray；替身用 Finder 读 original item，废纸篓是 `~/.Trash`。日历查可写日历，不用 `first calendar`，时间用 `current date` 改字段。偏好用 `defaults read`，程序坞在 `com.apple.dock`，外观和键盘在 `-g`。备忘录、邮件、提醒用 AppleScript 读本机状态，邮件只读未发送草稿。Excel 和 WPS 的公式看 xlsx 里的 `<f>`。讲稿里要求是文字时，不能靠整页贴图交差。剪映只读 `draft_meta_info.json` 的草稿名、微秒时长（容差 0.3 秒）和素材文件名，不解析加密的 `draft_info.json`、`draft_content.json`。三个浏览器各查自己的书签库，书签名是页面自己的标题。

从 `ppt_png_sample10` 取图时，把要用的 PNG 复制出来，放到普通文件夹名下再声明 inputs。同一题里文件名会撞车时，assets 里用展开后的路径做文件名，destination 仍用客户机上的嵌套路径。

题都写完后先审查，再收进 `suite.json`：

- 以最终候选为范围，保存案例报告、评分器复核报告和套件多样性报告。

- 每一行都跨了多个应用，接点在评分里查得到。
- 题面里没有「读某份 txt，按字段改或写出某个文件」。也没有胜出项、像素、返回值、标签色、草稿时长。
- 从业务目标、交接事实和验收结果检查重复。
- setup 没有把答案写好。
- 该哈希的文件有哈希。该重算的数字是读输入算出来的。
- Photoshop 和美图秀秀若都出现，原图、格式、像素尺寸不同。三个浏览器各自对不同的本地页面。
- 用 `mac-cua tasks validate --task-dir <套件>`。用正确样例、缺失产物、关键事实被改错的近似样例和改动原件的样例检查评分。依赖应用状态且无法离线覆盖的评分，在隔离镜像中回放并记录验证状态。不要在出题的这台 Mac 上改日历、邮件、提醒、备忘录或系统偏好。

候选审查后按[出题后验证](task-quality-gate.md)生成诊断和审核记录。最终清单仅收录通过题，且必须通过入库检查才发布。`schema_version` 为 1，`tasks` 是 `tasks/<id>/task.json` 的列表。

没有人明确要求时，不套 `.tj/sky3-as.txt`，也不交到 office。提交时用原题面。只有明确要求再套时，才用 `.tj/sky3-as.txt` 包题面，原文放在 `Original user task:` 下面。
