# -*- coding: utf-8 -*-
"""Cửa sổ gốc: chuyển giữa màn hình đăng nhập và màn hình chính, menu, xác nhận thoát."""
import tkinter as tk
from tkinter import messagebox, ttk

import config
from exceptions import LoiUngDung
from ui.dang_nhap import FrameDangNhap, HopThoaiDoiMatKhau
from ui.helpers import an_toan
from ui.man_hinh_chinh import ManHinhChinh


class UngDung(tk.Tk):
    def __init__(self, kho, auth):
        super().__init__()
        self.kho, self.auth = kho, auth
        self.title(config.TEN_UNG_DUNG)
        # Cỡ cửa sổ không vượt quá màn hình (màn hình nhỏ/phóng to 125-150% vẫn thấy đủ nút)
        rong = min(1200, self.winfo_screenwidth() - 40)
        cao = min(760, self.winfo_screenheight() - 90)
        self.geometry(f"{rong}x{cao}+10+10")
        self.minsize(min(900, rong), min(560, cao))
        self._ap_dung_style()
        self.protocol("WM_DELETE_WINDOW", self.thoat)
        self.khung = None
        self.hien_dang_nhap()
        self.after(300, self._canh_bao_khoi_dong)

    def _ap_dung_style(self):
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", font=config.FONT)
        s.configure("Treeview", rowheight=24, font=config.FONT)
        s.configure("Treeview.Heading", font=config.FONT_DAM)
        s.configure("TButton", padding=5)
        s.configure("Tieu.TLabel", font=config.FONT_TIEU_DE, foreground=config.MAU_CHINH)
        s.configure("Accent.TButton", background=config.MAU_CHINH, foreground="white", font=config.FONT_DAM)
        s.map("Accent.TButton", background=[("active", "#1f4e80"), ("disabled", "#b0b8c0")])

    def _canh_bao_khoi_dong(self):
        thong_bao = [m for m in (self.kho.canh_bao_doc + ([self.auth.thong_bao] if self.auth.thong_bao else [])) if m]
        if thong_bao:
            messagebox.showwarning("Cảnh báo khi đọc dữ liệu", "\n\n".join(thong_bao[:6]))

    def _thay_khung(self, khung):
        if self.khung is not None:
            self.khung.destroy()
        self.khung = khung
        self.khung.pack(fill="both", expand=True)

    def hien_dang_nhap(self):
        self.config(menu=tk.Menu(self))
        self.unbind("<F5>")
        self._thay_khung(FrameDangNhap(self, self.auth, self.hien_chinh))

    def hien_chinh(self):
        man_hinh = ManHinhChinh(self)
        self._thay_khung(man_hinh)
        bar = tk.Menu(self)
        m_tep = tk.Menu(bar, tearoff=0)
        m_tep.add_command(label="Làm mới (F5)", command=man_hinh.lam_moi_tat_ca)
        m_tep.add_command(label="Sao lưu dữ liệu", command=self.sao_luu)
        m_tep.add_separator()
        m_tep.add_command(label="Thoát", command=self.thoat)
        m_tk = tk.Menu(bar, tearoff=0)
        m_tk.add_command(label="Đổi mật khẩu", command=lambda: HopThoaiDoiMatKhau(self, self.auth))
        m_tk.add_command(label="Đăng xuất", command=self.dang_xuat)
        m_tg = tk.Menu(bar, tearoff=0)
        m_tg.add_command(label="Giới thiệu", command=lambda: messagebox.showinfo(
            "Giới thiệu", f"{config.TEN_UNG_DUNG}\nĐồ án môn Lập trình Python – Đề tài 10.\nDữ liệu lưu tại: {config.DATA_DIR}"))
        bar.add_cascade(label="Tệp", menu=m_tep)
        bar.add_cascade(label="Tài khoản", menu=m_tk)
        bar.add_cascade(label="Trợ giúp", menu=m_tg)
        self.config(menu=bar)
        self.bind("<F5>", lambda _e: man_hinh.lam_moi_tat_ca())
        if self.auth.can_doi_mat_khau:
            self.after(300, self._bat_doi_mat_khau)

    def _bat_doi_mat_khau(self):
        """Tài khoản đăng nhập bằng mật khẩu yếu (tạo từ trước) bắt buộc đặt lại mật khẩu mới."""
        messagebox.showwarning("Cần đổi mật khẩu",
                               f"Mật khẩu hiện tại chưa đủ mạnh (cần ≥ {config.MAT_KHAU_TOI_THIEU} ký tự, gồm chữ hoa, chữ thường, "
                               "chữ số và ký tự đặc biệt).\nVui lòng đặt mật khẩu mới để tiếp tục sử dụng.")
        hop = HopThoaiDoiMatKhau(self, self.auth)
        self.wait_window(hop)
        if self.auth.can_doi_mat_khau:
            messagebox.showinfo("Đăng xuất", "Bạn chưa đổi mật khẩu nên phiên đăng nhập sẽ kết thúc.")
            self.auth.dang_xuat()
            self.hien_dang_nhap()

    @an_toan
    def sao_luu(self):
        self.auth.yeu_cau_quyen("quan_ly_du_lieu")
        self.kho.luu_du_lieu_json()
        ten = self.kho.sao_luu()
        messagebox.showinfo("Sao lưu", f"Đã sao lưu: {ten}" if ten else "Chưa có dữ liệu để sao lưu.")

    def dang_xuat(self):
        if messagebox.askyesno("Đăng xuất", "Bạn có chắc muốn đăng xuất?"):
            self.auth.dang_xuat()
            self.hien_dang_nhap()

    def thoat(self):
        if not messagebox.askyesno("Thoát", "Bạn có chắc muốn thoát ứng dụng?"):
            return
        try:
            self.kho.luu_du_lieu_json()
        except LoiUngDung as e:
            if not messagebox.askyesno("Không lưu được dữ liệu", f"{e}\n\nVẫn thoát?"):
                return
        self.auth.dang_xuat()
        self.destroy()
