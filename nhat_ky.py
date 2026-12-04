# -*- coding: utf-8 -*-
"""Ghi nhật ký đăng nhập và thao tác quan trọng ra file văn bản."""
import os
import sys
from datetime import datetime

import config


def ghi_nhat_ky(nguoi, hanh_dong, duong_dan=None):
    duong_dan = duong_dan or config.FILE_NHAT_KY
    try:
        os.makedirs(os.path.dirname(duong_dan), exist_ok=True)
        with open(duong_dan, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {nguoi} | {hanh_dong}\n")
    except OSError as e:
        # Không để lỗi ghi nhật ký làm dừng chương trình; chỉ báo ra stderr.
        print(f"[Cảnh báo] Không ghi được nhật ký: {e}", file=sys.stderr)

