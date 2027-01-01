"""steal（偷菜）参数解析的回归测试。

对应 issue #5（/偷菜 @某人 100% 返回"请只指定一个偷菜目标，不要附加QQ号或其他文字"）。

根因：AstrBot 的 aiocqhttp 适配器会把 At 段渲染成 " @昵称(QQ号) " 拼进
message_str（见 astrbot/core/platform/sources/aiocqhttp/
aiocqhttp_platform_adapter.py 的 at_parts 渲染），而 main.py 直接把
message_str 剩余部分当作用户附加参数传给 runtime。偷菜目标其实已经
从 At 段单独提取（target_user_id），残留的 At 渲染文本却被 runtime 的
`if args:` "不得附加其他文字"校验误判，导致带真实 At 段的偷菜永远被拒绝。

修复：main.parse_arguments 在 steal 分支剔除适配器渲染的 " @昵称(QQ号) "
文本，让 args 重新只反映用户手打的附加文字，恢复该校验的设计意图。
"""

import shlex

from conftest import plugin_module

parse_arguments = plugin_module.parse_arguments


def parse_from_message_str(message_str):
    """复现 main.farm 的参数切分与 runtime 的 shlex 切分链路。"""
    parts = message_str.strip().split(maxsplit=1)
    action = plugin_module.COMMANDS[parts[0]]
    arguments = parse_arguments(action, parts[1] if len(parts) == 2 else "")
    return action, arguments, shlex.split(arguments) if arguments else []


# ---------------------------------------------------------------------------
# issue #5 的核心场景：真实 At 段渲染文本必须被剔除
# ---------------------------------------------------------------------------

def test_steal_with_single_at_succeeds():
    action, arguments, args = parse_from_message_str("偷菜  @张三(123456) ")
    assert action == "steal"
    assert args == [], "At 渲染文本剔除后 runtime 的 `if args:` 不应命中"


def test_steal_at_nickname_with_space():
    _, _, args = parse_from_message_str("偷菜 @张 三(123456)")
    assert args == []


def test_steal_at_nickname_with_parenthesis_emoji():
    _, _, args = parse_from_message_str("偷菜 @阿伟(´･ｰ･`)(123456)")
    assert args == [], "昵称含括号时不应误吃，应完整剔除整段 At 渲染文本"


def test_steal_multiple_at_falls_back_to_multi_target_check():
    """多个 At 渲染文本剔除后 args 为空，交由原有校验处理。"""
    _, arguments, args = parse_from_message_str("偷菜 @张三(123) @李四(456)")
    assert args == []
    assert arguments == ""


# ---------------------------------------------------------------------------
# 用户手打的附加文字仍按原设计拒绝（保持原校验意图）
# ---------------------------------------------------------------------------

def test_steal_with_extra_text_still_rejected():
    _, arguments, args = parse_from_message_str("偷菜 @张 三(123456) 快跑")
    assert arguments == "快跑"
    assert args == ["快跑"], "剔除 At 渲染文本后，剩余手打文字应原样保留供校验拒绝"


def test_steal_does_not_eat_unrelated_parentheses():
    _, arguments, args = parse_from_message_str("偷菜 @张三(123) 我想偷 (5) 个")
    assert arguments == "我想偷 (5) 个"
    assert len(args) == 3


def test_steal_without_arguments_unchanged():
    _, arguments, args = parse_from_message_str("偷菜")
    assert arguments == ""
    assert args == []


# ---------------------------------------------------------------------------
# 其他指令不受影响：共用参数解析对非 steal 动作原样透传
# ---------------------------------------------------------------------------

def test_non_steal_arguments_passed_through():
    action, arguments, _ = parse_from_message_str("购买种子 白萝卜 2")
    assert action == "buy"
    assert parse_arguments(action, arguments) == arguments


def test_non_steal_action_ignores_at_pattern():
    """非 steal 动作即使参数形似 At 渲染文本也不做剔除。"""
    assert parse_arguments("register", "@张三(123)") == "@张三(123)"
