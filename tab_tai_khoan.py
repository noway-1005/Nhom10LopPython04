# -*- coding: utf-8 -*-
"""Tab quản lý tài khoản (chỉ Quản trị viên): tạo, xóa, đặt lại mật khẩu. Không hiển thị mật khẩu."""
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

from exceptions import DuLieuKhongHopLe
from ui.dang_nhap import HopThoaiDangKy
from ui.helpers import an_toan
from ui.widgets import DataTree

COT = [("ten", "Tên đăng nhập", 200), ("vai", "Vai trò", 120), ("mk", "Mật khẩu", 120, "center")]


class TabTaiKhoan(ttk.Frame):
    def __init__(self, cha, mh):
        super().__init__(cha, padding=8)
        self.mh, self.auth = mh, mh.auth
        ttk.Label(self, text="Quản lý tài khoản người dùng", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.bang = DataTree(self, COT, height=8)
        self.bang.pack(fill="both", expand=True, pady=8)
        nut = ttk.Frame(self)
        nut.pack(fill="x", side="bottom", before=self.bang)
        ttk.Button(nut, text="Tạo tài khoản mới", style="Accent.TButton", command=self.tao).grid(row=0, column=0, padx=4)
        ttk.Button(nut, text="Đặt lại mật khẩu", command=self.dat_lai).grid(row=0, column=1, padx=4)
        ttk.Button(nut, text="Xóa tài khoản", command=self.xoa).grid(row=0, column=2, padx=4)
        self.lam_moi()

    def lam_moi(self):
        self.bang.nap([(t.ten_dang_nhap, [t.ten_dang_nhap, t.vai_tro, "••••••••"]) for t in self.auth.danh_sach()])

    def tao(self):
        h = HopThoaiDangKy(self, self.auth, cho_chon_vai_tro=True)
        self.wait_window(h)
        self.lam_moi()

    def _chon(self):
        ten = self.bang.chon()
        if not ten:
            raise DuLieuKhongHopLe("Hãy chọn một tài khoản trong bảng.")
        return ten

    @an_toan
    def dat_lai(self):
        ten = self._chon()
        mk = simpledialog.askstring("Đặt lại mật khẩu", f"Mật khẩu mới cho '{ten}':", show="*", parent=self)
        if mk is None:
            return
        self.auth.dat_lai_mat_khau(ten, mk)
        messagebox.showinfo("Thành công", f"Đã đặt lại mật khẩu cho '{ten}'.")

    @an_toan
    def xoa(self):
        ten = self._chon()
        if not messagebox.askyesno("Xác nhận xóa", f"Xóa tài khoản '{ten}'?"):
            return
        self.auth.xoa_tai_khoan(ten)
        self.lam_moi()
