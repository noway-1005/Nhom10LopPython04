# -*- coding: utf-8 -*-
"""Quản lý tài khoản: tạo, đăng nhập, đăng xuất, đổi mật khẩu, phân quyền. Lưu trong tai_khoan.json."""
import config
from exceptions import DuLieuKhongHopLe, LoiNghiepVu, LoiXacThuc
from models.tai_khoan import TaiKhoan
from services.file_handler import JsonFile
from services.nhat_ky import ghi_nhat_ky
from services.validators import kiem_tra_do_manh_mat_khau

_LOI_DOC = (DuLieuKhongHopLe, KeyError, TypeError, ValueError)


class AuthManager:
    def __init__(self, duong_dan=config.FILE_TAI_KHOAN):
        self._file = JsonFile(duong_dan)
        self.tai_khoan = {}               # khóa: tên đăng nhập viết thường
        self.hien_tai = None
        self.thong_bao = ""
        self.can_doi_mat_khau = False     # True nếu vừa đăng nhập bằng mật khẩu chưa đủ mạnh

    # ---------- File ----------
    def doc(self):
        du_lieu = self._file.doc(mac_dinh=None)
        self.thong_bao = self._file.thong_bao
        self.tai_khoan = {}
        if isinstance(du_lieu, dict):
            for d in du_lieu.get("tai_khoan", []):
                try:
                    tk = TaiKhoan.from_dict(d)
                    self.tai_khoan[tk.ten_dang_nhap.lower()] = tk
                except _LOI_DOC as e:
                    self.thong_bao += f"\nBỏ qua tài khoản lỗi: {e}"
        if not any(t.la_admin() for t in self.tai_khoan.values()):
            ten, mk = config.ADMIN_MAC_DINH
            self.tai_khoan[ten] = TaiKhoan(ten, mk, config.VAI_TRO_ADMIN)
            self.luu()

    def luu(self):
        self._file.ghi({"tai_khoan": [t.to_dict() for t in self.tai_khoan.values()]})

    # ---------- Nghiệp vụ ----------
    def dang_ky(self, ten_dang_nhap, mat_khau, nhap_lai=None, vai_tro=config.VAI_TRO_USER):
        if nhap_lai is not None and nhap_lai != mat_khau:
            raise DuLieuKhongHopLe("Mật khẩu nhập lại không khớp.")
        if (ten_dang_nhap or "").lower() in self.tai_khoan:
            raise LoiNghiepVu(f"Tên đăng nhập '{ten_dang_nhap}' đã tồn tại.")
        tk = TaiKhoan(ten_dang_nhap, mat_khau, vai_tro)
        self.tai_khoan[ten_dang_nhap.lower()] = tk
        self.luu()
        ghi_nhat_ky(self.ten_hien_tai(), f"Tạo tài khoản {ten_dang_nhap} ({vai_tro})")
        return tk

    def dang_nhap(self, ten_dang_nhap, mat_khau):
        tk = self.tai_khoan.get((ten_dang_nhap or "").strip().lower())
        if tk is None or not tk.kiem_tra_mat_khau(mat_khau):      # cùng một thông báo để không lộ tài khoản có tồn tại
            ghi_nhat_ky(ten_dang_nhap or "?", "Đăng nhập THẤT BẠI")
            raise LoiXacThuc("Sai tên đăng nhập hoặc mật khẩu.")
        self.hien_tai = tk
        self.can_doi_mat_khau = bool(kiem_tra_do_manh_mat_khau(mat_khau))   # tài khoản cũ có mật khẩu yếu phải đặt lại
        ghi_nhat_ky(tk.ten_dang_nhap, "Đăng nhập")
        return tk

    def dang_xuat(self):
        if self.hien_tai:
            ghi_nhat_ky(self.hien_tai.ten_dang_nhap, "Đăng xuất")
        self.hien_tai = None
        self.can_doi_mat_khau = False

    def doi_mat_khau(self, mat_khau_cu, mat_khau_moi, nhap_lai):
        tk = self._yeu_cau_dang_nhap()
        if not tk.kiem_tra_mat_khau(mat_khau_cu):
            raise LoiXacThuc("Mật khẩu hiện tại không đúng.")
        if mat_khau_moi != nhap_lai:
            raise DuLieuKhongHopLe("Mật khẩu mới nhập lại không khớp.")
        tk.doi_mat_khau(mat_khau_moi)
        self.luu()
        self.can_doi_mat_khau = False
        ghi_nhat_ky(tk.ten_dang_nhap, "Đổi mật khẩu")

    def dat_lai_admin_mac_dinh(self):
        """Khôi phục tài khoản quản trị mặc định (dùng khi quên mật khẩu admin hoặc file tài khoản bị lỗi)."""
        ten, mat_khau = config.ADMIN_MAC_DINH
        tk = self.tai_khoan.get(ten)
        if tk is None:
            self.tai_khoan[ten] = TaiKhoan(ten, mat_khau, config.VAI_TRO_ADMIN)
        else:
            tk.vai_tro = config.VAI_TRO_ADMIN
            tk.doi_mat_khau(mat_khau)
        self.luu()
        ghi_nhat_ky("he_thong", f"Đặt lại tài khoản {ten} về mặc định")

    def dat_lai_mat_khau(self, ten, mat_khau_moi):
        self.yeu_cau_quyen("quan_ly_tai_khoan")
        self._lay(ten).doi_mat_khau(mat_khau_moi)
        self.luu()
        ghi_nhat_ky(self.ten_hien_tai(), f"Đặt lại mật khẩu cho {ten}")

    def xoa_tai_khoan(self, ten):
        self.yeu_cau_quyen("quan_ly_tai_khoan")
        tk = self._lay(ten)
        if tk is self.hien_tai:
            raise LoiNghiepVu("Không thể xóa tài khoản đang đăng nhập.")
        if tk.la_admin() and sum(t.la_admin() for t in self.tai_khoan.values()) <= 1:
            raise LoiNghiepVu("Không thể xóa quản trị viên cuối cùng.")
        del self.tai_khoan[tk.ten_dang_nhap.lower()]
        self.luu()
        ghi_nhat_ky(self.ten_hien_tai(), f"Xóa tài khoản {ten}")

    # ---------- Phân quyền ----------
    def _lay(self, ten):
        tk = self.tai_khoan.get((ten or "").lower())
        if tk is None:
            raise LoiNghiepVu(f"Không có tài khoản '{ten}'.")
        return tk

    def _yeu_cau_dang_nhap(self):
        if self.hien_tai is None:
            raise LoiXacThuc("Bạn chưa đăng nhập.")
        return self.hien_tai

    def ten_hien_tai(self):
        return self.hien_tai.ten_dang_nhap if self.hien_tai else "(chưa đăng nhập)"

    def co_quyen(self, quyen):
        return bool(self.hien_tai and self.hien_tai.kiem_tra_quyen(quyen))

    def yeu_cau_quyen(self, quyen):
        if not self.co_quyen(quyen):
            raise LoiXacThuc("Bạn không có quyền thực hiện chức năng này (chỉ dành cho Quản trị viên).")

    def danh_sach(self):
        return sorted(self.tai_khoan.values(), key=lambda t: (not t.la_admin(), t.ten_dang_nhap.lower()))

