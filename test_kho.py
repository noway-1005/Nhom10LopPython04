"""Kiểm thử đơn vị cho tầng nghiệp vụ. Chạy:  python -m unittest discover -s tests -v"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from exceptions import DuLieuKhongHopLe, LoiNghiepVu, LoiXacThuc
from models.giao_dich import PhieuNhap, PhieuXuat
from models.mon_an import MonAn
from models.tai_khoan import TaiKhoan
from models.nguyen_lieu import NguyenLieu
from models.nha_cung_cap import NhaCungCap
from services import crawler, validators as vd
from services.auth import AuthManager
from services.file_handler import JsonFile
from services.kho import Kho
from services.sample_data import tao_du_lieu_mau


def ngay(so_ngay):
    return vd.dinh_dang_ngay(date.today() + timedelta(days=so_ngay))


class Co_So(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        config.FILE_NHAT_KY = os.path.join(self.tmp.name, "nhat_ky.log")
        self.duong_dan = os.path.join(self.tmp.name, "kho.json")
        self.kho = Kho(self.duong_dan)
        self.kho.them_nha_cung_cap(NhaCungCap("NCC001", "An Phú", "0901234567", "a@b.vn"))
        self.kho.them_nguyen_lieu(NguyenLieu("NL001", "Cà chua", 10, "kg", 25000, ngay(30), "NCC001", 5))
        self.kho.them_nguyen_lieu(NguyenLieu("NL002", "Trứng gà", 20, "quả", 3500, ngay(3), "NCC001", 30))

    def tearDown(self):
        self.tmp.cleanup()


class TestDuLieuVaRegex(Co_So):
    def test_01_nguyen_lieu_hop_le(self):                       # TC01 hợp lệ
        nl = NguyenLieu("NL010", "Hành", "2,5", "kg", "20000", ngay(10))
        self.assertEqual(nl.so_luong, 2.5)
        self.assertAlmostEqual(nl.gia_tri(), 50000)

    def test_02_so_luong_am(self):                              # TC02 không hợp lệ
        with self.assertRaises(DuLieuKhongHopLe):
            NguyenLieu("NL010", "Hành", -1, "kg", 1000, ngay(10))

    def test_03_ngay_khong_ton_tai(self):                       # TC03 biên: 31/02
        with self.assertRaises(DuLieuKhongHopLe):
            NguyenLieu("NL010", "Hành", 1, "kg", 1000, "31/02/2026")

    def test_04_ma_sai_dinh_dang(self):                         # TC04 Regex mã
        for ma in ("nl1", "XX001", "NL12", ""):
            with self.assertRaises(DuLieuKhongHopLe):
                NguyenLieu(ma, "A", 1, "kg", 1, ngay(1))

    def test_05_regex_sdt_email(self):                          # TC05 Regex SĐT/email
        for sdt in ("0901234567", "+84901234567"):
            self.assertTrue(vd.kiem_tra_sdt(sdt))
        for sdt in ("090123456", "12345678901", "09012345ab"):
            self.assertFalse(vd.kiem_tra_sdt(sdt))
        self.assertTrue(vd.kiem_tra_email("a.b@x.com.vn"))
        self.assertFalse(vd.kiem_tra_email("a@@x"))
        with self.assertRaises(DuLieuKhongHopLe):
            NhaCungCap("NCC002", "X", "123", "")

    def test_06_cap_nhat_sai_khong_lam_hong_du_lieu(self):      # TC06 cập nhật nguyên tử
        with self.assertRaises(DuLieuKhongHopLe):
            self.kho.cap_nhat_nguyen_lieu("NL001", ten_nguyen_lieu="Mới", gia_nhap="abc")
        self.assertEqual(self.kho.lay_nguyen_lieu("NL001").ten_nguyen_lieu, "Cà chua")

    def test_07_trung_ma(self):                                 # TC07 trùng mã
        with self.assertRaises(LoiNghiepVu):
            self.kho.them_nguyen_lieu(NguyenLieu("NL001", "Khác", 1, "kg", 1, ngay(1)))


class TestNghiepVuKho(Co_So):
    def test_08_nhap_kho_tang_ton(self):                        # TC08
        self.kho.ghi_nhan_giao_dich(PhieuNhap("PN001", ngay(0), "admin", "NCC001", [{"ma_nl": "NL001", "so_luong": 5}]))
        self.assertEqual(self.kho.lay_nguyen_lieu("NL001").so_luong, 15)

    def test_09_xuat_kho_khong_du_giu_nguyen_ton(self):         # TC09 giao dịch nguyên tử
        phieu = PhieuXuat("PX001", ngay(0), "u", [{"ma_nl": "NL001", "so_luong": 5}, {"ma_nl": "NL002", "so_luong": 999}], "Chế biến")
        with self.assertRaises(LoiNghiepVu):
            self.kho.ghi_nhan_giao_dich(phieu)
        self.assertEqual(self.kho.lay_nguyen_lieu("NL001").so_luong, 10)
        self.assertEqual(self.kho.lich_su_giao_dich, [])

    def test_10_xuat_dung_bang_ton_la_0(self):                  # TC10 biên
        self.kho.ghi_nhan_giao_dich(PhieuXuat("PX001", ngay(0), "u", [{"ma_nl": "NL001", "so_luong": 10}], "Hủy"))
        self.assertEqual(self.kho.lay_nguyen_lieu("NL001").so_luong, 0)

    def test_11_xuat_so_luong_0_hoac_am(self):                  # TC11 biên
        for sl in (0, -3):
            with self.assertRaises(DuLieuKhongHopLe):
                self.kho.ghi_nhan_giao_dich(PhieuXuat("PX9", ngay(0), "u", [{"ma_nl": "NL001", "so_luong": sl}], "x"))

    def test_12_da_hinh_ghi_nhan(self):                         # TC12 đa hình qua cùng một hàm
        for gd in (PhieuNhap("PN001", ngay(0), "a", "", [{"ma_nl": "NL002", "so_luong": 10}]),
                   PhieuXuat("PX001", ngay(0), "a", [{"ma_nl": "NL002", "so_luong": 5}], "Chế biến")):
            self.kho.ghi_nhan_giao_dich(gd)
        self.assertEqual(self.kho.lay_nguyen_lieu("NL002").so_luong, 25)
        self.assertEqual(self.kho.sinh_ma("PN"), "PN002")

    def test_13_che_bien_tru_kho_va_thieu(self):                # TC13
        mon = MonAn("MA001", "Trứng chiên cà chua", {"NL001": 0.5, "NL002": 2})
        self.kho.them_mon_an(mon)
        phieu = mon.che_bien(self.kho, 4, "admin")
        self.assertEqual(self.kho.lay_nguyen_lieu("NL002").so_luong, 12)
        self.assertEqual(phieu.LOAI, "XUAT")
        with self.assertRaises(LoiNghiepVu):
            mon.che_bien(self.kho, 100, "admin")
        with self.assertRaises(DuLieuKhongHopLe):
            mon.tinh_nguyen_lieu_can(0)

    def test_14_rang_buoc_xoa(self):                            # TC14
        self.kho.them_mon_an(MonAn("MA001", "Món", {"NL001": 1}))
        with self.assertRaises(LoiNghiepVu):
            self.kho.xoa_nguyen_lieu("NL001")
        with self.assertRaises(LoiNghiepVu):
            self.kho.xoa_nha_cung_cap("NCC001")
        self.kho.xoa_mon_an("MA001")
        self.kho.xoa_nguyen_lieu("NL001")
        self.assertIsNone(self.kho.tim_nguyen_lieu_theo_ma("NL001"))


class TestTimKiemCanhBaoThongKe(Co_So):
    def test_15_tim_khong_dau_va_gan_dung(self):                # TC15
        self.assertEqual([n.ma_nguyen_lieu for n in self.kho.tim_kiem_nguyen_lieu("ca chua")], ["NL001"])
        self.assertEqual(len(self.kho.tim_kiem_nguyen_lieu("an phu", "ncc")), 2)
        self.assertEqual(self.kho.tim_kiem_nguyen_lieu("xyz"), [])
        self.assertEqual([n.ma_nguyen_lieu for n in self.kho.tim_kiem_nguyen_lieu("ca chuaa", gan_dung=True)], ["NL001"])
        with self.assertRaises(DuLieuKhongHopLe):
            self.kho.tim_kiem_nguyen_lieu("a", tieu_chi="sai")

    def test_16_canh_bao(self):                                 # TC16
        self.assertEqual([n.ma_nguyen_lieu for n in self.kho.canh_bao_sap_het_hang()], ["NL002"])   # 20 <= 30
        self.assertEqual([n.ma_nguyen_lieu for n in self.kho.canh_bao_sap_het_han(7)], ["NL002"])
        self.kho.them_nguyen_lieu(NguyenLieu("NL003", "Sữa", 9, "hộp", 1000, ngay(-1)))
        self.assertEqual(self.kho.canh_bao_sap_het_han(7)[0].ma_nguyen_lieu, "NL003")               # đã hết hạn đứng đầu
        self.assertEqual(len(self.kho.tim_kiem_nguyen_lieu(trang_thai="Đã hết hạn")), 1)

    def test_17_thong_ke_gia_tri(self):                         # TC17
        self.assertAlmostEqual(self.kho.tinh_tong_gia_tri_kho(), 10 * 25000 + 20 * 3500)
        self.kho.ghi_nhan_giao_dich(PhieuXuat("PX001", ngay(0), "u", [{"ma_nl": "NL001", "so_luong": 2}], "Chế biến"))
        tk = self.kho.thong_ke_tieu_thu()
        self.assertAlmostEqual(tk["NL001"]["gia_tri"], 50000)
        self.assertEqual(self.kho.thong_ke_nhap_xuat()["XUAT"]["so_phieu"], 1)
        self.assertEqual(Kho(self.duong_dan).tinh_tong_gia_tri_kho(), 0)    # kho rỗng không lỗi chia/0


class TestFileJson(Co_So):
    def test_18_luu_doc_khu_hoi(self):                          # TC18
        self.kho.ghi_nhan_giao_dich(PhieuXuat("PX001", ngay(0), "u", [{"ma_nl": "NL001", "so_luong": 2}], "Chế biến"))
        self.kho.them_mon_an(MonAn("MA001", "Món", {"NL001": 1}))
        self.kho.luu_du_lieu_json()
        k2 = Kho(self.duong_dan)
        self.assertTrue(k2.doc_du_lieu_json())
        self.assertEqual(k2.lay_nguyen_lieu("NL001").so_luong, 8)
        self.assertEqual(len(k2.lich_su_giao_dich), 1)
        self.assertEqual(k2.lay_mon_an("MA001").ten_mon, "Món")

    def test_19_file_khong_ton_tai_va_rong(self):               # TC19
        k = Kho(os.path.join(self.tmp.name, "khong_co.json"))
        self.assertFalse(k.doc_du_lieu_json())
        rong = os.path.join(self.tmp.name, "rong.json")
        open(rong, "w").close()
        self.assertFalse(Kho(rong).doc_du_lieu_json())

    def test_20_file_hong_tu_khoi_phuc_tu_backup(self):         # TC20
        self.kho.luu_du_lieu_json()
        self.kho.luu_du_lieu_json()          # lần 2 tạo bản sao lưu của lần 1
        with open(self.duong_dan, "w", encoding="utf-8") as f:
            f.write("{ không phải json")
        k2 = Kho(self.duong_dan)
        self.assertTrue(k2.doc_du_lieu_json())
        self.assertEqual(len(k2.danh_sach_nguyen_lieu), 2)
        self.assertTrue(k2.canh_bao_doc)

    def test_21_ban_ghi_loi_bi_bo_qua(self):                    # TC21
        self.kho.luu_du_lieu_json()
        with open(self.duong_dan, encoding="utf-8") as f:
            d = json.load(f)
        d["nguyen_lieu"].append({"ma_nguyen_lieu": "SAI", "ten_nguyen_lieu": "x"})
        with open(self.duong_dan, "w", encoding="utf-8") as f:
            json.dump(d, f)
        k2 = Kho(self.duong_dan)
        k2.doc_du_lieu_json()
        self.assertEqual(len(k2.danh_sach_nguyen_lieu), 2)
        self.assertEqual(len(k2.canh_bao_doc), 1)

    def test_22_sao_luu_gioi_han_so_ban(self):                  # TC22
        tep = JsonFile(self.duong_dan)
        for _ in range(config.SO_BAN_SAO_LUU_TOI_DA + 4):
            tep.ghi({"a": 1})
        self.assertLessEqual(len(tep.danh_sach_sao_luu()), config.SO_BAN_SAO_LUU_TOI_DA)

    def test_23_sample_data_seed_tai_lap(self):                 # TC23
        a, b = Kho(), Kho()
        tao_du_lieu_mau(a, seed=7)
        tao_du_lieu_mau(b, seed=7)
        self.assertEqual([n.to_dict() for n in a.danh_sach_nguyen_lieu], [n.to_dict() for n in b.danh_sach_nguyen_lieu])


class TestTaiKhoan(Co_So):
    def setUp(self):
        super().setUp()
        self.auth = AuthManager(os.path.join(self.tmp.name, "tk.json"))
        self.auth.doc()

    def test_24_dang_nhap_dung_sai(self):                       # TC24
        self.auth.dang_nhap("admin", "Admin@123")
        self.assertTrue(self.auth.co_quyen("quan_ly_tai_khoan"))
        self.auth.dang_xuat()
        for ten, mk in (("admin", "sai"), ("khong_co", "Admin@123"), ("", "")):
            with self.assertRaises(LoiXacThuc):
                self.auth.dang_nhap(ten, mk)

    def test_25_dang_ky_va_phan_quyen(self):                    # TC25
        self.auth.dang_ky("nhanvien1", "Matkhau@1", "Matkhau@1")
        self.auth.dang_nhap("NhanVien1", "Matkhau@1")            # không phân biệt hoa thường tên đăng nhập
        self.assertTrue(self.auth.co_quyen("xuat_kho"))
        self.assertFalse(self.auth.co_quyen("sua_nguyen_lieu"))
        with self.assertRaises(LoiXacThuc):
            self.auth.yeu_cau_quyen("quan_ly_tai_khoan")
        with self.assertRaises(LoiNghiepVu):
            self.auth.dang_ky("nhanvien1", "Matkhau@1")
        for ten, mk in (("ab", "Matkhau@1"), ("a b c", "Matkhau@1"), ("hopLe", "12")):
            with self.assertRaises(DuLieuKhongHopLe):
                self.auth.dang_ky(ten, mk)

    def test_26_mat_khau_duoc_bam_va_luu_file(self):            # TC26
        self.auth.dang_ky("nv2", "Bimat@123")
        with open(self.auth._file.duong_dan, encoding="utf-8") as f:
            self.assertNotIn("Bimat@123", f.read())
        a2 = AuthManager(self.auth._file.duong_dan)
        a2.doc()
        a2.dang_nhap("nv2", "Bimat@123")

    def test_27_doi_mat_khau_va_xoa_admin_cuoi(self):           # TC27
        self.auth.dang_nhap("admin", "Admin@123")
        with self.assertRaises(LoiXacThuc):
            self.auth.doi_mat_khau("sai", "Moi@12345", "Moi@12345")
        self.auth.doi_mat_khau("Admin@123", "Moi@12345", "Moi@12345")
        with self.assertRaises(LoiNghiepVu):
            self.auth.xoa_tai_khoan("admin")


    def test_31_mat_khau_yeu_bi_tu_choi(self):                  # TC31
        for mk in ("Ab@1", "abcdefg@1", "ABCDEFG@1", "Abcdefgh@", "Abcdefgh1", "12345678"):
            with self.assertRaises(DuLieuKhongHopLe):
                self.auth.dang_ky("nhanvien9", mk, mk)
        self.assertNotIn("nhanvien9", self.auth.tai_khoan)

    def test_32_mat_khau_manh_va_bien_do_dai(self):             # TC32 biên: đúng 8 ký tự và thiếu 1 ký tự
        self.assertEqual(vd.kiem_tra_do_manh_mat_khau("Abcde@12"), [])
        self.auth.dang_ky("nhanvien8", "Abcde@12", "Abcde@12")
        with self.assertRaises(DuLieuKhongHopLe):
            self.auth.dang_ky("nhanvien7", "Abcd@12", "Abcd@12")

    def test_33_tai_khoan_cu_mat_khau_yeu_bi_bat_doi(self):     # TC33
        tk = TaiKhoan("nvcu", "Matkhau@1")                       # giả lập tài khoản tạo từ phiên bản trước: mật khẩu yếu
        tk._bam = TaiKhoan._bam_mat_khau("123456", tk._muoi)
        self.auth.tai_khoan["nvcu"] = tk
        self.auth.dang_nhap("nvcu", "123456")
        self.assertTrue(self.auth.can_doi_mat_khau)
        with self.assertRaises(DuLieuKhongHopLe):
            self.auth.doi_mat_khau("123456", "yeu123", "yeu123")
        self.auth.doi_mat_khau("123456", "Moi@12345", "Moi@12345")
        self.assertFalse(self.auth.can_doi_mat_khau)
        self.auth.dang_xuat()
        self.auth.dang_nhap("nvcu", "Moi@12345")
        self.assertFalse(self.auth.can_doi_mat_khau)


class TestCrawler(unittest.TestCase):
    def test_28_phan_tich_dinh_luong(self):                     # TC28
        self.assertEqual(crawler.phan_tich_dinh_luong("200g"), (200.0, "g"))
        self.assertEqual(crawler.phan_tich_dinh_luong("1 1/2 cups"), (360.0, "ml"))
        self.assertEqual(crawler.phan_tich_dinh_luong("2 tbsp"), (30.0, "ml"))
        self.assertEqual(crawler.phan_tich_dinh_luong("pinch"), (5.0, "g"))
        self.assertEqual(crawler.phan_tich_dinh_luong("1/0 g"), (5.0, "g"))     # chia cho 0 không làm sập

    def test_29_lam_sach_va_nhap_vao_kho(self):                 # TC29
        meal = {"idMeal": "1", "strMeal": "Test Dish", "strIngredient1": "chicken", "strMeasure1": "400g",
                "strIngredient2": "Chicken", "strMeasure2": "1", "strIngredient3": "", "strMeasure3": ""}
        mon = crawler.lam_sach_mon(meal)
        self.assertEqual(len(mon["dinh_muc"]), 1)                # trùng tên bị loại
        self.assertEqual(mon["dinh_muc"][0]["so_luong"], 100.0)  # 400g / 4 suất
        self.assertIsNone(crawler.lam_sach_mon({"idMeal": "2"}))  # thiếu tên
        kho = Kho()
        kq = crawler.nhap_crawl_vao_kho(kho, {"mon_an": [mon]})
        self.assertEqual(kq, (1, 1, 0))
        self.assertEqual(crawler.nhap_crawl_vao_kho(kho, {"mon_an": [mon]}), (0, 0, 1))   # không trùng món

    def test_30_loi_ket_noi_khong_lam_sap(self):                # TC30
        from exceptions import LoiKetNoi
        with self.assertRaises(LoiKetNoi):
            crawler.lay_json("http://127.0.0.1:9/", timeout=1)


if __name__ == "__main__":
    unittest.main()
