# -*- coding: utf-8 -*-
"""Màn hình chính: tiêu đề người dùng, Notebook các chức năng theo phân quyền, thanh trạng thái."""
from tkinter import ttk

import config
from services.tien_ich import dinh_dang_tien
from ui.tab_du_lieu import TabDuLieu
from ui.tab_giao_dich import TabGiaoDich
from ui.tab_mon_an import TabMonAn
from ui.tab_nguyen_lieu import TabNguyenLieu
from ui.tab_nha_cung_cap import TabNhaCungCap
from ui.tab_tai_khoan import TabTaiKhoan
from ui.tab_thong_ke import TabThongKe


class ManHinhChinh(ttk.Frame):
    def __init__(self, ung_dung):
        super().__init__(ung_dung)
        self.ung_dung, self.kho, self.auth = ung_dung, ung_dung.kho, ung_dung.auth
        dau = ttk.Frame(self, padding=(10, 6))
        dau.pack(fill="x")
        ttk.Label(dau, text=config.TEN_UNG_DUNG, style="Tieu.TLabel").grid(row=0, column=0, sticky="w")
        tk_ = self.auth.hien_tai
        ttk.Label(dau, text=f"👤 {tk_.ten_dang_nhap}  ({tk_.vai_tro})", font=config.FONT_DAM).grid(row=0, column=1, sticky="e")
        ttk.Button(dau, text="Đăng xuất", command=ung_dung.dang_xuat).grid(row=0, column=2, padx=(10, 0))
        dau.columnconfigure(1, weight=1)
        self.lbl_trang_thai = ttk.Label(self, relief="sunken", anchor="w", padding=3)
        self.lbl_trang_thai.pack(side="bottom", fill="x")          # đóng gói trước Notebook để luôn thấy khi thu nhỏ cửa sổ
        self.nb = ttk.Notebook(self)
        self.nb.pack(fill="both", expand=True, padx=8, pady=(0, 4))
        self.tabs = []
        cac_tab = [("📦 Nguyên liệu", TabNguyenLieu), ("🚚 Nhà cung cấp", TabNhaCungCap), ("🔁 Nhập / Xuất kho", TabGiaoDich),
                   ("🍲 Món ăn & chế biến", TabMonAn), ("📊 Thống kê & cảnh báo", TabThongKe)]
        if self.auth.co_quyen("quan_ly_du_lieu"):
            cac_tab.append(("🗄 Dữ liệu & API", TabDuLieu))
        if self.auth.co_quyen("quan_ly_tai_khoan"):
            cac_tab.append(("👥 Tài khoản", TabTaiKhoan))
        for ten, lop in cac_tab:
            t = lop(self.nb, self)
            self.nb.add(t, text=ten)
            self.tabs.append(t)
        self.nb.bind("<<NotebookTabChanged>>", lambda _e: self.lam_moi_tat_ca())
        self.lam_moi_tat_ca()

    def lam_moi_tat_ca(self):
        for t in self.tabs:
            t.lam_moi()
        self.dat_thong_bao()

    def dat_thong_bao(self, them=""):
        self.lbl_trang_thai.configure(
            text=f"  {len(self.kho.danh_sach_nguyen_lieu)} nguyên liệu · {len(self.kho.danh_sach_mon_an)} món · "
                 f"tổng giá trị kho {dinh_dang_tien(self.kho.tinh_tong_gia_tri_kho())} đ" + (f"   |   {them}" if them else ""))

