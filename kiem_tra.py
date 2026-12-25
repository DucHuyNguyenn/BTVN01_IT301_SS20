"""
Bộ kiểm thử tự động gồm 4 mục (kiem_tra.py) cho Viettel Post Manifest CLI.
Chạy lệnh: python kiem_tra.py
"""

import ast
import inspect
import os
import subprocess
import sys
import time
from pathlib import Path

import bang_ke


def test_muc_1_merge_va_bay_co_ban():
    """Mục 1: Kiểm tra merge_two, merge_all (0, 4, 11), Bẫy 1-2-3 & quy định mã nguồn."""
    # Kiểm tra bang_ke.py không gọi sort(), sorted(), input(), print()
    source_path = Path(inspect.getfile(bang_ke))
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in {"sorted", "input", "print"}:
                raise AssertionError(f"bang_ke.py không được gọi {node.func.id}()")
            if isinstance(node.func, ast.Attribute) and node.func.attr == "sort":
                raise AssertionError("bang_ke.py không được gọi .sort()")

    # Dữ liệu mẫu và số phép so sánh sau từng bưu cục: 0, 4, 11
    offices = bang_ke.make_offices()
    merged_1, cmp_1 = bang_ke.merge_all(offices[:1])
    merged_2, cmp_2 = bang_ke.merge_all(offices[:2])
    merged_3, cmp_3 = bang_ke.merge_all(offices)

    assert (cmp_1, cmp_2, cmp_3) == (0, 4, 11), f"Sai số so sánh: {(cmp_1, cmp_2, cmp_3)}"
    assert [code for _, code in merged_3] == [
        "VP1001", "VP1002", "VP1006", "VP1003", "VP1004", "VP1007", "VP1005", "VP1008"
    ]

    # Bẫy 1: Cùng giờ 07:10 -> VP1001 (Cầu Giấy) trước VP1002 (Hà Đông)
    assert merged_3[0] == ("07:10", "VP1001")
    assert merged_3[1] == ("07:10", "VP1002")

    # Bẫy 2: Rỗng và chỉ một bưu cục (phải trả về list mới)
    assert bang_ke.merge_all([]) == ([], 0)
    assert bang_ke.merge_all([{"name": "A", "items": []}, {"name": "B", "items": []}]) == ([], 0)
    assert merged_1 is not offices[0]["items"], "Một bưu cục phải trả về list mới"

    # Bẫy 3: Không sửa dữ liệu gốc của từng bưu cục
    snapshot = [list(office["items"]) for office in offices]
    bang_ke.merge_all(offices)
    assert [office["items"] for office in offices] == snapshot
    print("[ĐẠT] Mục 1: merge_all (0, 4, 11), Bẫy 1-2-3 và quy chuẩn bang_ke.py")


def test_muc_2_nghiep_vu_va_bay_4():
    """Mục 2: Kiểm tra nhận bưu phẩm, lọc khung giờ và Bẫy 4 (thứ tự báo lỗi)."""
    offices = bang_ke.make_offices()

    # Bẫy 4: Sai đồng thời bưu cục + mã + giờ -> báo lỗi bưu cục trước
    ok, msg = bang_ke.receive_parcel(offices, "9", "SAI_MA", "99:99")
    assert not ok and msg == "Bưu cục phải từ 1 đến 3"

    ok, msg = bang_ke.receive_parcel(offices, "abc", "VP9999", "12:00")
    assert not ok and msg == "Bưu cục phải từ 1 đến 3"

    # Đúng bưu cục, sai mã + sai giờ -> báo lỗi mã trước
    ok, msg = bang_ke.receive_parcel(offices, "1", "VP123", "99:99")
    assert not ok and msg == "Mã bưu phẩm phải có dạng VP và 4 chữ số"

    # Trùng mã (không phân biệt hoa thường) + sai giờ -> báo trùng mã trước
    ok, msg = bang_ke.receive_parcel(offices, "1", "vp1001", "25:00")
    assert not ok and msg == "Mã bưu phẩm đã có: VP1001"

    # Sai khoảng giờ -> báo lỗi giờ trước
    ok, msg = bang_ke.receive_parcel(offices, "3", "VP1010", "21:01")
    assert not ok and msg == "Giờ phải có dạng HH:MM từ 06:00 đến 21:00"

    # Sớm hơn bưu phẩm cuối của Long Biên (11:30)
    ok, msg = bang_ke.receive_parcel(offices, "3", "VP1010", "11:00")
    assert not ok and msg == "Giờ nhận không được sớm hơn bưu phẩm cuối của bưu cục (11:30)"

    # Nhận thành công (chữ thường được chuẩn hóa thành chữ hoa)
    ok, msg = bang_ke.receive_parcel(offices, "2", "vp1009", "09:30")
    assert ok and msg == "Đã nhận VP1009 tại bưu cục Hà Đông"

    # Chức năng 4: Lọc khung giờ (tính cả 2 đầu + kiểm tra khung giờ ngược)
    ok, msg = bang_ke.filter_by_time_range(offices, "05:59", "10:00")
    assert not ok and msg == "Giờ phải có dạng HH:MM từ 06:00 đến 21:00"

    ok, msg = bang_ke.filter_by_time_range(offices, "11:00", "08:00")
    assert not ok and msg == "Giờ bắt đầu không được muộn hơn giờ kết thúc"

    ok, result = bang_ke.filter_by_time_range(offices, "07:10", "07:45")
    assert ok and result == [
        ("07:10", "VP1001"),
        ("07:10", "VP1002"),
        ("07:45", "VP1006"),
    ]

    ok, empty_result = bang_ke.filter_by_time_range(offices, "18:00", "20:00")
    assert ok and empty_result == []
    print("[ĐẠT] Mục 2: Nghiệp vụ nhận bưu phẩm, khung giờ và Bẫy 4 (thứ tự kiểm tra lỗi)")


def test_muc_3_hieu_nang_bay_5():
    """Mục 3: Kiểm tra Bẫy 5 — 20 bưu cục, 40.000 bưu phẩm trộn dưới 3 giây."""
    big_offices = []
    code_counter = 1000
    for office_idx in range(20):
        items = []
        for item_idx in range(2000):
            total_min = 6 * 60 + (item_idx * 900) // 2000
            time_label = f"{total_min // 60:02d}:{total_min % 60:02d}"
            items.append((time_label, f"VP{code_counter:04d}"))
            code_counter += 1
        big_offices.append({"name": f"Bưu cục {office_idx + 1}", "items": items})

    start_time = time.perf_counter()
    big_merged, total_cmp = bang_ke.merge_all(big_offices)
    elapsed = time.perf_counter() - start_time

    assert len(big_merged) == 40000
    assert all(
        big_merged[idx][0] <= big_merged[idx + 1][0]
        for idx in range(len(big_merged) - 1)
    )
    assert elapsed < 3.0, f"Thời gian trộn quá chậm: {elapsed:.3f}s"
    print(f"[ĐẠT] Mục 3: Bẫy 5 — 20 bưu cục, 40.000 bưu phẩm trộn trong {elapsed:.3f}s ({total_cmp} phép so sánh)")


def test_muc_4_chay_cli_main():
    """Mục 4: Tự chạy main.py với kịch bản gồm cả dữ liệu hợp lệ, sai và kiểm tra thông báo."""
    script_inputs = "\n".join([
        "1",                           # Xem các bưu cục
        "2", "2", "vp1009", "09:30",   # Nhận thành công
        "2", "1", "VP1001", "12:00",   # Lỗi trùng mã
        "2", "3", "VP1010", "11:00",   # Lỗi sớm hơn bưu phẩm cuối
        "2", "9", "BAD", "99:99",      # Bẫy 4: báo lỗi bưu cục trước
        "2", "1", "AB12", "12:00",     # Lỗi định dạng mã
        "2", "1", "VP2020", "22:30",   # Lỗi giờ ngoài 06:00-21:00
        "3",                           # Xem bảng kê chung
        "4", "12:00", "08:00",         # Lỗi khung giờ ngược
        "4", "18:00", "20:00",         # Không có bưu phẩm
        "4", "07:10", "07:45",         # Có 3 bưu phẩm (tính cả 2 đầu)
        "9",                           # Nhập menu sai -> không dừng chương trình
        "5",                           # Thoát
    ]) + "\n"

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    main_path = Path(__file__).resolve().parent / "main.py"

    proc = subprocess.run(
        [sys.executable, str(main_path)],
        input=script_inputs,
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
        timeout=10,
        check=False,
    )

    assert proc.returncode == 0, f"main.py thoát bất thường: {proc.stderr}"
    out = proc.stdout

    expected_snippets = [
        "===== VIETTEL POST - BẢNG KÊ BƯU PHẨM =====",
        "1. Cầu Giấy: 3 bưu phẩm",
        "2. Hà Đông: 2 bưu phẩm",
        "3. Long Biên: 3 bưu phẩm",
        "Đã nhận VP1009 tại bưu cục Hà Đông",
        "Lỗi: Mã bưu phẩm đã có: VP1001",
        "Lỗi: Giờ nhận không được sớm hơn bưu phẩm cuối của bưu cục (11:30)",
        "Lỗi: Bưu cục phải từ 1 đến 3",
        "Lỗi: Mã bưu phẩm phải có dạng VP và 4 chữ số",
        "Lỗi: Giờ phải có dạng HH:MM từ 06:00 đến 21:00",
        "Tổng 9 bưu phẩm,",
        "Lỗi: Giờ bắt đầu không được muộn hơn giờ kết thúc",
        "Không có bưu phẩm trong khung giờ này",
        "07:10 - VP1001",
        "07:10 - VP1002",
        "07:45 - VP1006",
    ]

    for snippet in expected_snippets:
        assert snippet in out, f"Thiếu thông báo mong đợi trong output CLI: {snippet!r}"

    # Kiểm tra thứ tự VP1001 trước VP1002 trong bảng kê chung
    assert out.index("07:10 - VP1001") < out.index("07:10 - VP1002")
    print("[ĐẠT] Mục 4: Chạy tự động main.py với đủ dữ liệu đúng/sai và khớp toàn bộ thông báo")


def main():
    test_muc_1_merge_va_bay_co_ban()
    test_muc_2_nghiep_vu_va_bay_4()
    test_muc_3_hieu_nang_bay_5()
    test_muc_4_chay_cli_main()
    print("\n>>> KẾT QUẢ: ĐẠT CẢ 4/4 MỤC KIỂM THỬ! <<<")


if __name__ == "__main__":
    main()
