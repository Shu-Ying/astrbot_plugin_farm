"""pytest 配置：在导入插件包前注入最小的 fake astrbot 模块。

本插件依赖 AstrBot 运行时，但 steal 参数解析（main.parse_arguments）
可以在不启动 AstrBot 的情况下独立测试。这里用轻量桩模块替身模拟
main.py 实际用到的 astrbot.api 接口（filter/Star/StarTools 等）。
"""

import sys
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _identity_decorator_factory(*_args, **_kwargs):
    """支持 filter.command(...) 的调用形式。"""

    def decorator(fn):
        return fn

    return decorator


def _install_fake_astrbot():
    if "astrbot" in sys.modules:
        return

    astrbot = types.ModuleType("astrbot")
    api = types.ModuleType("astrbot.api")
    event = types.ModuleType("astrbot.api.event")
    star = types.ModuleType("astrbot.api.star")
    message_components = types.ModuleType("astrbot.api.message_components")

    class _Logger:
        def info(self, *_args, **_kwargs):
            pass

        def error(self, *_args, **_kwargs):
            pass

        def warning(self, *_args, **_kwargs):
            pass

        def exception(self, *_args, **_kwargs):
            pass

    class _Filter:
        command = staticmethod(_identity_decorator_factory)

    class Star:
        def __init__(self, context=None):
            self.context = context

    class StarTools:
        pass

    event.filter = _Filter
    event.AstrMessageEvent = type("AstrMessageEvent", (), {})
    star.Context = type("Context", (), {})
    star.Star = Star
    star.StarTools = StarTools
    StarTools.get_data_dir = staticmethod(lambda *args, **kwargs: "/tmp/farmdata")
    message_components.At = type("At", (), {})
    message_components.Image = type("Image", (), {})

    api.AstrBotConfig = dict
    api.logger = _Logger()
    api.event = event
    api.star = star
    api.message_components = message_components
    astrbot.api = api

    sys.modules["astrbot"] = astrbot
    sys.modules["astrbot.api"] = api
    sys.modules["astrbot.api.event"] = event
    sys.modules["astrbot.api.star"] = star
    sys.modules["astrbot.api.message_components"] = message_components


_install_fake_astrbot()

# 插件以包名 astrbot_plugin_farm 被加载（内部使用相对导入），
# 需要仓库根目录的父目录在 sys.path 中。
if str(REPO_ROOT.parent) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT.parent))

import astrbot_plugin_farm.main as plugin_main  # noqa: E402

plugin_module = plugin_main
