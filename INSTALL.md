# 安装说明（INSTALL）

> 这是 `video-subjective-eval` skill：视频主观评测文字的 Badcase 审核与写作自检（QA，不生成点评、不输入视频）。
> 一个 skill = 一个带 `SKILL.md` 的文件夹，放进 DSH 的 skill 目录即可被自动识别。

## 给用户：怎么装

1. 把整个 `video-subjective-eval/` 文件夹复制到：
   - Windows：`%USERPROFILE%\.dsh\skills\`（即 `C:\Users\<你的用户名>\.dsh\skills\`）
   - macOS / Linux：`~/.dsh/skills/`
   - 没有 `skills` 目录就新建一个。
2. **新开一个会话**（skill 目录会热加载，但新会话最稳）。
3. 验证：问 AI「你有哪些 skill」，应能看到 `video-subjective-eval`。

## 给 AI：当用户拖入本文件夹并要求"帮我安装这个skill"时

按下面做，不要发明别的路径：

1. 把**当前这个文件夹整体**复制到用户的 DSH skill 目录：
   - Windows：`%USERPROFILE%\.dsh\skills\video-subjective-eval\`
   - macOS / Linux：`~/.dsh/skills/video-subjective-eval/`
   - 目标目录不存在就先 `New-Item -ItemType Directory -Force`（或 `mkdir -p`）创建。
2. 复制后确认 `SKILL.md` 位于 `<目标>\video-subjective-eval\SKILL.md`。
3. 告诉用户：「已安装。新开一个会话即可使用，问"你有哪些 skill"能看到 video-subjective-eval」。

## 验证是否装好

- 新会话里让 AI 列出可用 skill，出现 `video-subjective-eval` 即成功。
- 若没出现：检查文件夹是否复制对、`SKILL.md` 是否在最外层、文件名是否就是 `SKILL.md`（大小写一致）。

## 卸载

删除 `~/.dsh/skills/video-subjective-eval/` 即可。
