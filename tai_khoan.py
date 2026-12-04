# -*- coding: utf-8 -*-
"""Lớp TaiKhoan: mật khẩu được băm PBKDF2-SHA256 + muối ngẫu nhiên, không lưu/hiển thị mật khẩu gốc."""
import hashlib
import hmac
import os

import config
from exceptions import DuLieuKhongHopLe
from services.validators import kiem_tra_do_manh_mat_khau, kiem_tra_ten_dang_nhap


class TaiKhoan:
    def __init__(self, ten_dang_nhap, mat_khau=None, vai_tro=config.VAI_TRO_USER, mat_khau_bam=None, muoi=None):
        if not kiem_tra_ten_dang_nhap(ten_dang_nhap):
            raise DuLieuKhongHopLe("Tên đăng nhập gồm 3-20 ký tự: chữ không dấu, số hoặc dấu gạch dưới.")
        self._ten = ten_dang_nhap
        self.vai_tro = vai_tro
        if mat_khau is not None:
            self.doi_mat_khau(mat_khau)
        elif mat_khau_bam and muoi:
            self._bam, self._muoi = mat_khau_bam, muoi
        else:
            raise DuLieuKhongHopLe("Tài khoản thiếu mật khẩu.")

    @property
    def ten_dang_nhap(self):
        return self._ten

    @property
    def vai_tro(self):
        return self._vai_tro

    @vai_tro.setter
    def vai_tro(self, v):
        if v not in config.QUYEN:
            raise DuLieuKhongHopLe(f"Vai trò phải là một trong: {', '.join(config.QUYEN)}.")
        self._vai_tro = v

    @staticmethod
    def _bam_mat_khau(mat_khau, muoi_hex):
        return hashlib.pbkdf2_hmac("sha256", mat_khau.encode("utf-8"), bytes.fromhex(muoi_hex),
                                   config.PBKDF2_LAN_LAP).hex()

    def doi_mat_khau(self, mat_khau_moi):
        loi = kiem_tra_do_manh_mat_khau(mat_khau_moi)
        if loi:
            raise DuLieuKhongHopLe("Mật khẩu chưa đủ mạnh, cần có: " + "; ".join(loi) + ".")
        self._muoi = os.urandom(16).hex()
        self._bam = self._bam_mat_khau(mat_khau_moi, self._muoi)

    def kiem_tra_mat_khau(self, mat_khau):
        return hmac.compare_digest(self._bam, self._bam_mat_khau(mat_khau or "", self._muoi))

    def la_admin(self):
        return self.vai_tro == config.VAI_TRO_ADMIN

    def kiem_tra_quyen(self, quyen):
        return quyen in config.QUYEN[self.vai_tro]

    def to_dict(self):
        return {"ten_dang_nhap": self._ten, "vai_tro": self._vai_tro, "mat_khau_bam": self._bam, "muoi": self._muoi}

    @classmethod
    def from_dict(cls, d):
        return cls(d["ten_dang_nhap"], vai_tro=d.get("vai_tro", config.VAI_TRO_USER),
                   mat_khau_bam=d["mat_khau_bam"], muoi=d["muoi"])
