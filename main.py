"""
Chương trình giao diện dòng lệnh (CLI) — Viettel Post Manifest CLI (main.py).
Chịu trách nhiệm hiển thị menu, đọc input, in kết quả/lỗi và gọi hàm từ bang_ke.py.
"""

from bang_ke import (
    filter_by_time_range,
    get_office_summaries,
    make_offices,
    merge_all,
    receive_parcel,
)


def print_menu():
    """Hiển thị menu chính của chương trình."""
    print("===== VIETTEL POST - BẢNG KÊ BƯU PHẨM =====")
    print("1. Xem các bưu cục")
    print("2. Nhận bưu phẩm")
    print("3. Xem bảng kê chung")
    print("4. Xem bưu phẩm trong khung giờ")
    print("5. Thoát")


def handle_view_offices(offices):
    """Chức năng 1: Xem các bưu cục và số lượng bưu phẩm."""
    for index, name, count in get_office_summaries(offices):
        print(f"{index}. {name}: {count} bưu phẩm")


def handle_receive_parcel(offices):
    """Chức năng 2: Nhập dữ liệu và nhận bưu phẩm vào một bưu cục."""
    office_num_raw = input("Bưu cục số: ")
    code_raw = input("Mã bưu phẩm: ")
    time_raw = input("Giờ nhận (HH:MM): ")

    ok, message = receive_parcel(offices, office_num_raw, code_raw, time_raw)
    if ok:
        print(message)
    else:
        print(f"Lỗi: {message}")


def handle_view_manifest(offices):
    """Chức năng 3: Trộn và hiển thị bảng kê chung cùng tổng số phép so sánh."""
    merged, total_comparisons = merge_all(offices)
    for index, (received_time, code) in enumerate(merged, start=1):
        print(f"{index}. {received_time} - {code}")
    print(f"Tổng {len(merged)} bưu phẩm, {total_comparisons} phép so sánh")


def handle_view_time_range(offices):
    """Chức năng 4: Xem các bưu phẩm trong khung giờ (tính cả 2 đầu)."""
    start_raw = input("Giờ bắt đầu (HH:MM): ")
    end_raw = input("Giờ kết thúc (HH:MM): ")

    ok, result = filter_by_time_range(offices, start_raw, end_raw)
    if not ok:
        print(f"Lỗi: {result}")
        return

    if not result:
        print("Không có bưu phẩm trong khung giờ này")
        return

    for index, (received_time, code) in enumerate(result, start=1):
        print(f"{index}. {received_time} - {code}")


def main():
    """Vòng lặp điều khiển menu chính, không dừng vì lỗi ở bất kỳ thao tác nào."""
    offices = make_offices()
    first_turn = True

    while True:
        if not first_turn:
            print()
        first_turn = False
        print_menu()

        try:
            choice = input("Chọn chức năng (1-5): ").strip()
            if choice == "1":
                handle_view_offices(offices)
            elif choice == "2":
                handle_receive_parcel(offices)
            elif choice == "3":
                handle_view_manifest(offices)
            elif choice == "4":
                handle_view_time_range(offices)
            elif choice == "5":
                print("Tạm biệt!")
                break
            else:
                print("Lỗi: Vui lòng chọn chức năng từ 1 đến 5")
        except (EOFError, KeyboardInterrupt):
            print()
            break
        except Exception as err:
            print(f"Lỗi: {err}")


if __name__ == "__main__":
    main()
