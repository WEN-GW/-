"""pytest 配置：把项目根目录加进 sys.path，这样 tests 里能 import app.core。

没有这个文件时，pytest 只把 tests/ 目录加进路径，
`from app.core import ...` 会报 ModuleNotFoundError。
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
