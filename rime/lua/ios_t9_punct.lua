-- ios_t9_punct.lua
-- 还原原生 iOS 26 中文九宫格（T9）1 键（,｡?!）标点体验：
--   1. 打字中（纯 2~9/' 编码）按 1 键：直接把当前首选词上屏，并立刻进入 1 键标点候选（， + 。？！……～#：、“”《》）
--   2. 处于 1 键标点候选态（input == "1"）时：
--      - 直接按 2~9 / a~z 继续打字：自动上屏首选「，」，并无缝开始拼下一个词（无需先点逗号）
--      - 再次按 1 键：自动上屏第一个「，」，并开启下一个标点候选
--      - 按确认（Return）：直接上屏「，」（防止方案把 Return 映射为 Shift+Return 导致上屏数字 1）
--      - 点击候选栏的 。/？/！ 等符号：直接替换当前内嵌的「，」并上屏（不会出现「，。」）
--   3. 仅在中文模式下、且非 / ` R V N U = 等特殊引导前缀时生效，零干扰万象其他功能。

local kRejected = 0
local kAccepted = 1
local kNoop = 2

local M = {}

local function commit_current(ctx)
  if ctx:has_menu() then
    ctx:confirm_current_selection()
  end
  ctx:commit()
end

function M.func(key, env)
  if key:release() or key:ctrl() or key:alt() or key:super() then
    return kNoop
  end

  local ctx = env.engine.context
  if not ctx or ctx:get_option("ascii_mode") then
    return kNoop
  end

  local input = ctx.input or ""
  local repr = key:repr()

  -- 场景 1：正处于 1 键标点候选态（input == "1"）
  if input == "1" then
    -- 继续按 2~9 或字母打下一个词：自动上屏逗号，并放行当前按键开始拼新词
    if repr:match("^[2-9a-zA-Z]$") then
      commit_current(ctx)
      return kNoop
    end
    -- 连续按 1 键：先上屏第一个逗号，再重新进入标点态
    if repr == "1" then
      commit_current(ctx)
      ctx:push_input("1")
      return kAccepted
    end
    -- 按回车/确认：直接上屏逗号（避免 wanxiang_t9i 的 Shift+Return 上屏数字 1）
    if repr == "Return" or repr == "KP_Enter" then
      commit_current(ctx)
      return kAccepted
    end
    return kNoop
  end

  -- 场景 2：正在拼中文九键词（纯 2~9 与分词符 '），按 1 键 -> 像原生 iOS 一样直接上屏首选词并紧接逗号候选
  if repr == "1" and ctx:is_composing() and input:match("^[2-9']+$") then
    commit_current(ctx)
    ctx:push_input("1")
    return kAccepted
  end

  return kNoop
end

return M
