# -*- coding: utf-8 -*-
"""Màn hình đăng nhập, hộp thoại đăng ký và đổi mật khẩu."""
import tkinter as tk
from tkinter import messagebox, ttk

import config
from ui.helpers import an_toan


class FrameDangNhap(ttk.Frame):
    def __init__(self, cha, auth, sau_dang_nhap):
        super().__init__(cha)
        self.auth, self.sau_dang_nhap = auth, sau_dang_nhap
        ttk.Label(self, text="🍽  " + config.TEN_UNG_DUNG.upper(), style="Banner.TLabel").place(x=0, y=0, relwidth=1, height=70)
        o = ttk.Frame(self, padding=28, style="Card.TFrame")
        o.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(o, text="ĐĂNG NHẬP", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 4))
        ttk.Label(o, text="Nhập tài khoản để tiếp tục", style="Card.TLabel", foreground="#666666").grid(row=1, column=0, columnspan=2, pady=(0, 14))
        self.v_ten, self.v_mk, self.v_hien = tk.StringVar(), tk.StringVar(), tk.BooleanVar()
        self.v_vai_tro = tk.StringVar(value=config.VAI_TRO_USER)
        ttk.Label(o, text="Tên đăng nhập", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=6, pady=4)
        self.e_ten = ttk.Entry(o, textvariable=self.v_ten, width=26)
        self.e_ten.grid(row=2, column=1, pady=4)
        ttk.Label(o, text="Mật khẩu", style="Card.TLabel").grid(row=3, column=0, sticky="e", padx=6, pady=4)
        self.e_mk = ttk.Entry(o, textvariable=self.v_mk, show="*", width=26)
        self.e_mk.grid(row=3, column=1, pady=4)
        ttk.Label(o, text="Bạn là", style="Card.TLabel").grid(row=4, column=0, sticky="e", padx=6, pady=4)
        vt = ttk.Frame(o, style="Card.TFrame", borderwidth=0)
        vt.grid(row=4, column=1, sticky="w", pady=4)
        ttk.Radiobutton(vt, text="Admin", value=config.VAI_TRO_ADMIN, variable=self.v_vai_tro, style="Card.TRadiobutton").grid(row=0, column=0, padx=(0, 18))
        ttk.Radiobutton(vt, text="User", value=config.VAI_TRO_USER, variable=self.v_vai_tro, style="Card.TRadiobutton").grid(row=0, column=1)
        ttk.Checkbutton(o, text="Hiện mật khẩu", style="Card.TCheckbutton", variable=self.v_hien,
                        command=lambda: self.e_mk.configure(show="" if self.v_hien.get() else "*")).grid(row=5, column=1, sticky="w")
        nut = ttk.Frame(o, style="Card.TFrame", borderwidth=0)
        nut.grid(row=6, column=0, columnspan=2, pady=(14, 0))
        ttk.Button(nut, text="Đăng nhập", style="Accent.TButton", command=self.dang_nhap).grid(row=0, column=0, padx=4)
        ttk.Label(o, text="Chưa có tài khoản? Hãy liên hệ Quản trị viên để được cấp.", style="Card.TLabel",
                  foreground="#666666").grid(row=7, column=0, columnspan=2, pady=(12, 0))
        self.e_ten.focus_set()
        self.e_ten.bind("<Return>", lambda _e: self.e_mk.focus_set())
        self.e_mk.bind("<Return>", lambda _e: self.dang_nhap())

    @an_toan
    def dang_nhap(self):
        tk_ = self.auth.dang_nhap(self.v_ten.get(), self.v_mk.get(), self.v_vai_tro.get())
        if tk_.la_admin() and tk_.kiem_tra_mat_khau(config.ADMIN_MAC_DINH[1]):
            messagebox.showwarning("Khuyến nghị bảo mật", "Bạn đang dùng mật khẩu mặc định.\nHãy đổi tại menu Tài khoản → Đổi mật khẩu.")
        self.sau_dang_nhap()


class _HopThoai(tk.Toplevel):
    def __init__(self, cha, tieu_de):
        super().__init__(cha)
        self.title(tieu_de)
        self.resizable(False, False)
        self.transient(cha.winfo_toplevel())
        self.grab_set()
        self.khung = ttk.Frame(self, padding=16)
        self.khung.pack()

    def them_o(self, hang, nhan, bien, an=True):
        ttk.Label(self.khung, text=nhan).grid(row=hang, column=0, sticky="e", padx=6, pady=4)
        e = ttk.Entry(self.khung, textvariable=bien, show="*" if an else "", width=26)
        e.grid(row=hang, column=1, pady=4)
        return e


class HopThoaiDangKy(_HopThoai):
    def __init__(self, cha, auth, cho_chon_vai_tro=False):
        super().__init__(cha, "Tạo tài khoản")
        self.auth = auth
        self.v_ten, self.v_mk, self.v_lai = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.v_vai_tro = tk.StringVar(value=config.VAI_TRO_USER)
        self.them_o(0, "Tên đăng nhập", self.v_ten, an=False).focus_set()
        self.them_o(1, "Mật khẩu", self.v_mk)
        self.them_o(2, "Nhập lại mật khẩu", self.v_lai)
        if cho_chon_vai_tro:
            ttk.Label(self.khung, text="Vai trò").grid(row=3, column=0, sticky="e", padx=6, pady=4)
            ttk.Combobox(self.khung, textvariable=self.v_vai_tro, values=list(config.QUYEN), state="readonly", width=23).grid(row=3, column=1)
        ttk.Label(self.khung, text=f"Tên: 3-20 ký tự (chữ/số/_).\nMật khẩu ≥ {config.MAT_KHAU_TOI_THIEU} ký tự, gồm chữ hoa, chữ thường,\nchữ số và ký tự đặc biệt (ví dụ Matkhau@1).",
                  foreground="#666666").grid(row=4, column=0, columnspan=2, pady=(2, 8))
        ttk.Button(self.khung, text="Tạo tài khoản", style="Accent.TButton", command=self.tao).grid(row=5, column=0, columnspan=2)

    @an_toan
    def tao(self):
        self.auth.dang_ky(self.v_ten.get().strip(), self.v_mk.get(), self.v_lai.get(), self.v_vai_tro.get())
        messagebox.showinfo("Thành công", f"Đã tạo tài khoản '{self.v_ten.get().strip()}'.", parent=self)
        self.destroy()


class HopThoaiDoiMatKhau(_HopThoai):
    def __init__(self, cha, auth):
        super().__init__(cha, "Đổi mật khẩu")
        self.auth = auth
        self.v_cu, self.v_moi, self.v_lai = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.them_o(0, "Mật khẩu hiện tại", self.v_cu).focus_set()
        self.them_o(1, "Mật khẩu mới", self.v_moi)
        self.them_o(2, "Nhập lại mật khẩu mới", self.v_lai)
        ttk.Label(self.khung, text=f"Mật khẩu mới ≥ {config.MAT_KHAU_TOI_THIEU} ký tự, gồm chữ hoa, chữ thường,\nchữ số và ký tự đặc biệt.",
                  foreground="#666666").grid(row=3, column=0, columnspan=2, pady=(2, 4))
        ttk.Button(self.khung, text="Đổi mật khẩu", style="Accent.TButton", command=self.doi).grid(row=4, column=0, columnspan=2, pady=(6, 0))

    @an_toan
    def doi(self):
        self.auth.doi_mat_khau(self.v_cu.get(), self.v_moi.get(), self.v_lai.get())
        messagebox.showinfo("Thành công", "Đã đổi mật khẩu.", parent=self)
        self.destroy()
