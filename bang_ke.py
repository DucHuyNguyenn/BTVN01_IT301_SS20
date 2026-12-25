"""
Module nghiệp vụ Viettel Post Manifest CLI (bang_ke.py).
Chứa các hàm xử lý dữ liệu bảng kê; KHÔNG gọi input() hoặc print().
"""


def check_time(time_str):
    """Có sẵn: Kiểm tra giờ đúng định dạng HH:MM từ 06:00 đến 21:00."""
    if not isinstance(time_str, str) or len(time_str) != 5 or time_str[2] != ":":
        return False

    hour_part = time_str[:2]
    minute_part = time_str[3:]
    if not (
        hour_part.isascii()
        and minute_part.isascii()
        and hour_part.isdigit()
        and minute_part.isdigit()
    ):
        return False

    hour = int(hour_part)
    minute = int(minute_part)
    if not (0 <= minute <= 59):
        return False

    total_minutes = hour * 60 + minute
    return 6 * 60 <= total_minutes <= 21 * 60


def make_offices():
    """Có sẵn: Tạo dữ liệu mẫu gồm 3 bưu cục đã xếp sẵn theo giờ nhận."""
    return [
        {
            "name": "Cầu Giấy",
            "items": [
                ("07:10", "VP1001"),
                ("08:30", "VP1003"),
                ("10:15", "VP1005"),
            ],
        },
        {
            "name": "Hà Đông",
            "items": [
                ("07:10", "VP1002"),
                ("09:00", "VP1004"),
            ],
        },
        {
            "name": "Long Biên",
            "items": [
                ("07:45", "VP1006"),
                ("09:45", "VP1007"),
                ("11:30", "VP1008"),
            ],
        },
    ]


def check_code(code_str):
    """Kiểm tra mã bưu phẩm dạng VP và 4 chữ số (không phân biệt hoa thường)."""
    if not isinstance(code_str, str):
        return False
    normalized = code_str.strip().upper()
    return (
        len(normalized) == 6
        and normalized.startswith("VP")
        and normalized[2:].isascii()
        and normalized[2:].isdigit()
    )


def normalize_code(code_str):
    """Chuẩn hóa mã bưu phẩm về chữ hoa và bỏ khoảng trắng thừa."""
    return code_str.strip().upper()


def has_code(offices, code):
    """Kiểm tra mã bưu phẩm đã tồn tại ở bất kỳ bưu cục nào chưa."""
    target = normalize_code(code)
    for office in offices:
        for _, item_code in office["items"]:
            if item_code.upper() == target:
                return True
    return False


def merge_two(left, right):
    """
    Trộn hai danh sách bưu phẩm đã sắp xếp theo giờ nhận (không dùng sort/sorted).
    Cùng giờ thì phần tử ở `left` (bưu cục đứng trước) đi trước nhờ điều kiện <=.
    Trả về: (danh_sach_da_tron, so_phep_so_sanh)
    """
    merged = []
    i = 0
    j = 0
    comparisons = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        comparisons += 1
        if left[i][0] <= right[j][0]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])

    return merged, comparisons


def merge_all(offices):
    """
    Trộn lần lượt từng bưu cục vào bảng kê chung.
    Luôn trả về list mới và không thay đổi dữ liệu gốc của từng bưu cục.
    Trả về: (bang_ke_chung, tong_so_phep_so_sanh)
    """
    merged = []
    total_comparisons = 0

    for office in offices:
        items = office["items"]
        if not merged:
            # Sao chép sang list mới để tránh trả về tham chiếu gốc khi chỉ có 1 bưu cục
            merged = list(items)
        elif items:
            merged, comparisons = merge_two(merged, items)
            total_comparisons += comparisons

    return merged, total_comparisons


def get_office_summaries(offices):
    """Trả về danh sách (stt, ten_buu_cuc, so_buu_pham) cho chức năng 1."""
    summaries = []
    for index, office in enumerate(offices, start=1):
        summaries.append((index, office["name"], len(office["items"])))
    return summaries


def receive_parcel(offices, office_num_raw, code_raw, time_raw):
    """
    Nhận một bưu phẩm vào bưu cục chỉ định, kiểm tra lỗi đúng thứ tự đề bài:
      1. Bưu cục phải từ 1 đến <k>
      2. Mã bưu phẩm phải có dạng VP và 4 chữ số
      3. Mã bưu phẩm đã có: <mã>
      4. Giờ phải có dạng HH:MM từ 06:00 đến 21:00
      5. Giờ nhận không được sớm hơn bưu phẩm cuối của bưu cục (<giờ>)
    Trả về: (thanh_cong: bool, thong_bao: str)
    """
    office_count = len(offices)

    # Bước 1: Kiểm tra chỉ số bưu cục
    office_index = None
    if isinstance(office_num_raw, int) and not isinstance(office_num_raw, bool):
        office_index = office_num_raw
    elif isinstance(office_num_raw, str):
        cleaned_num = office_num_raw.strip()
        if cleaned_num.isascii() and cleaned_num.isdigit():
            office_index = int(cleaned_num)

    if office_index is None or not (1 <= office_index <= office_count):
        return False, f"Bưu cục phải từ 1 đến {office_count}"

    # Bước 2: Kiểm tra định dạng mã bưu phẩm
    if not isinstance(code_raw, str) or not check_code(code_raw):
        return False, "Mã bưu phẩm phải có dạng VP và 4 chữ số"

    code = normalize_code(code_raw)

    # Bước 3: Kiểm tra trùng mã ở mọi bưu cục
    if has_code(offices, code):
        return False, f"Mã bưu phẩm đã có: {code}"

    # Bước 4: Kiểm tra định dạng và khoảng giờ nhận
    cleaned_time = time_raw.strip() if isinstance(time_raw, str) else ""
    if not check_time(cleaned_time):
        return False, "Giờ phải có dạng HH:MM từ 06:00 đến 21:00"

    # Bước 5: Kiểm tra giờ nhận so với bưu phẩm cuối cùng của bưu cục
    target_office = offices[office_index - 1]
    if target_office["items"]:
        last_time = target_office["items"][-1][0]
        if cleaned_time < last_time:
            return (
                False,
                f"Giờ nhận không được sớm hơn bưu phẩm cuối của bưu cục ({last_time})",
            )

    target_office["items"].append((cleaned_time, code))
    return True, f"Đã nhận {code} tại bưu cục {target_office['name']}"


def filter_by_time_range(offices, start_raw, end_raw):
    """
    Lọc bưu phẩm trong khung giờ [start_time, end_time] (tính cả hai đầu).
    Trả về: (thanh_cong: bool, danh_sach_hoac_thong_bao_loi)
    """
    start_time = start_raw.strip() if isinstance(start_raw, str) else ""
    end_time = end_raw.strip() if isinstance(end_raw, str) else ""

    if not check_time(start_time) or not check_time(end_time):
        return False, "Giờ phải có dạng HH:MM từ 06:00 đến 21:00"

    if start_time > end_time:
        return False, "Giờ bắt đầu không được muộn hơn giờ kết thúc"

    merged, _ = merge_all(offices)
    filtered = [item for item in merged if start_time <= item[0] <= end_time]
    return True, filtered
