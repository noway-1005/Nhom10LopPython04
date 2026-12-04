# -*- coding: utf-8 -*-
"""Tiện ích giao diện dùng chung: bắt lỗi an toàn, dựng ô nhập, bật/tắt widget."""
import functools
from tkinter import messagebox, ttk

from exceptions import LoiUngDung
from services.nhat_ky import ghi_nhat_ky


def an_toan(ham):
    """Decorator cho các handler: lỗi dự kiến -> hộp thoại rõ ràng; lỗi lạ -> ghi nhật ký, ứng dụng không dừng đột ngột."""
    @functools.wraps(ham)
    def boc(*args, **kwargs):
        try:
            return ham(*args, **kwargs)
        except LoiUngDung as e:
            messagebox.showerror("Không thực hiện được", str(e))
        except Exception as e:  # chốt chặn cuối của giao diện, đã ghi nhật ký và báo người dùng
            ghi_nhat_ky("he_thong", f"LOI KHONG DU KIEN trong {ham.__name__}: {e!r}")
            messagebox.showerror("Lỗi không mong đợi", f"{e}\n\nChi tiết đã được ghi vào nhật ký. Dữ liệu vẫn an toàn.")
    return boc


def tao_o_nhap(cha, nhan, hang, cot, widget):
    """Đặt Label + widget cạnh nhau trên lưới của `cha` (cột nhãn = cot*2, cột widget = cot*2+1)."""
    ttk.Label(cha, text=nhan).grid(row=hang, column=cot * 2, sticky="e", padx=(6, 3), pady=3)
    widget.grid(row=hang, column=cot * 2 + 1, sticky="ew", padx=(0, 6), pady=3)
    return widget


def dat_trang_thai(widgets, bat):
    for w in widgets:
        if hasattr(w, "dat_trang_thai"):
            w.dat_trang_thai(bat)
        elif isinstance(w, ttk.Combobox):
            w.configure(state="readonly" if bat else "disabled")
        else:
            w.configure(state="normal" if bat else "disabled")


def lay_ma_tu_combobox(gia_tri):
    """'NL001 - Cà chua (kg)' -> 'NL001'; '(không)' -> ''."""
    gia_tri = (gia_tri or "").strip()
    return gia_tri.split(" - ")[0] if " - " in gia_tri else ""
