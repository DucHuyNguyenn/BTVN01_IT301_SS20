# Phân Tích & Thiết Kế — Viettel Post Manifest CLI

## 1. Input / Output từng chức năng & xử lý các bẫy dữ liệu

| Chức năng | Input | Output (trường hợp thường) | Xử lý các bẫy / ngoại lệ |
|---|---|---|---|
| **1. Xem các bưu cục** | Chọn `1` | Liệt kê từng bưu cục kèm số bưu phẩm: `<stt>. <tên>: <số> bưu phẩm` | Bưu cục rỗng hiển thị `0 bưu phẩm`; không làm thay đổi dữ liệu gốc. |
| **2. Nhận bưu phẩm** | Chọn `2`, nhập `Bưu cục số`, `Mã bưu phẩm`, `Giờ nhận (HH:MM)` | Chuẩn hóa mã về chữ hoa, thêm `(giờ, mã)` vào cuối bưu cục và in `Đã nhận <mã> tại bưu cục <tên>` | **Bẫy 4 — Thứ tự kiểm tra lỗi**: kiểm tra lần lượt đúng 5 bước:<br>1) Bưu cục `1..k` → `Lỗi: Bưu cục phải từ 1 đến <k>`<br>2) Định dạng mã `VP` + 4 chữ số → `Lỗi: Mã bưu phẩm phải có dạng VP và 4 chữ số`<br>3) Trùng mã mọi bưu cục → `Lỗi: Mã bưu phẩm đã có: <mã>`<br>4) Giờ `HH:MM` trong `06:00..21:00` → `Lỗi: Giờ phải có dạng HH:MM từ 06:00 đến 21:00`<br>5) Không sớm hơn bưu phẩm cuối → `Lỗi: Giờ nhận không được sớm hơn bưu phẩm cuối của bưu cục (<giờ>)` |
| **3. Xem bảng kê chung** | Chọn `3` | Danh sách bưu phẩm đã trộn theo giờ nhận và dòng `Tổng <n> bưu phẩm, <c> phép so sánh` | **Bẫy 1**: Cùng giờ thì bưu cục đứng trước đi trước.<br>**Bẫy 2**: Không có bưu cục / mọi bưu cục rỗng → `Tổng 0 bưu phẩm, 0 phép so sánh`; chỉ 1 bưu cục → trả về `list` bản sao mới, không dùng chung tham chiếu.<br>**Bẫy 3**: Danh sách của từng bưu cục giữ nguyên sau khi trộn.<br>**Bẫy 5**: Không dùng `sort()`/`sorted()`, 20 bưu cục / 40.000 bưu phẩm trộn dưới 3 giây. |
| **4. Xem bưu phẩm trong khung giờ** | Chọn `4`, nhập `Giờ bắt đầu`, `Giờ kết thúc` | Các bưu phẩm có giờ trong đoạn `[giờ bắt đầu, giờ kết thúc]` (tính cả 2 đầu); nếu rỗng in `Không có bưu phẩm trong khung giờ này` | Sai định dạng/khoảng giờ → `Lỗi: Giờ phải có dạng HH:MM từ 06:00 đến 21:00`; khung giờ ngược → `Lỗi: Giờ bắt đầu không được muộn hơn giờ kết thúc`. |
| **5. Thoát** | Chọn `5` | In lời chào tạm biệt và dừng vòng lặp | Nhập lựa chọn ngoài `1..5` hoặc ký tự lạ → in thông báo lỗi và hiển thị lại menu, không làm dừng chương trình. |

### Luồng chương trình chính (Mã giả)

```text
KHỞI TẠO offices = make_offices()
LẶP VÔ HẠN:
    In menu 5 chức năng
    Đọc choice từ người dùng
    NẾU choice == "1":
        Gọi get_office_summaries(offices) và in từng dòng
    NẾU choice == "2":
        Đọc office_num, code, time_str
        ok, message = receive_parcel(offices, office_num, code, time_str)
        In message (nếu ok) hoặc "Lỗi: " + message (nếu không ok)
    NẾU choice == "3":
        merged, total_comparisons = merge_all(offices)
        In danh sách merged và dòng "Tổng <n> bưu phẩm, <c> phép so sánh"
    NẾU choice == "4":
        Đọc start_time, end_time
        ok, result = filter_by_time_range(offices, start_time, end_time)
        Nếu không ok: in "Lỗi: " + result
        Ngược lại nếu result rỗng: in "Không có bưu phẩm trong khung giờ này"
        Ngược lại: in từng bưu phẩm trong result
    NẾU choice == "5":
        Thoát vòng lặp
    NGƯỢC LẠI:
        In "Lỗi: Vui lòng chọn chức năng từ 1 đến 5"
```

---

## 2. Giải thuật `merge_all`, lưu đồ & chạy tay

### Các bước giải thuật `merge_all(offices)`
1. Khởi tạo `merged = []` và `total_comparisons = 0`.
2. Duyệt từng `office` trong `offices` theo đúng thứ tự từ đầu đến cuối:
   - Lấy danh sách `items = office["items"]`.
   - Nếu `merged` đang rỗng: gán `merged = list(items)` (tạo bản sao mới, 0 phép so sánh).
   - Ngược lại, nếu `items` không rỗng: gọi `merged, count = merge_two(merged, items)` và cộng `total_comparisons += count`.
3. Trả về `(merged, total_comparisons)`.

### Lưu đồ thuật toán

```text
[Bắt đầu merge_all(offices)]
            |
            v
  merged = [], total_cmp = 0
            |
            v
  +---> Còn bưu cục chưa duyệt? ---(Không)---> Trả về (merged, total_cmp) ---> [Kết thúc]
  |         | (Có)
  |         v
  |   items = office["items"]
  |         |
  |         v
  |   merged đang rỗng? ---(Có)---> merged = list(items) ---+
  |         | (Không)                                       |
  |         v                                               |
  |   items không rỗng? ---(Không)--------------------------+
  |         | (Có)                                          |
  |         v                                               |
  |   merged, cmp = merge_two(merged, items)                |
  |   total_cmp += cmp                                      |
  |         |                                               |
  +---------+<----------------------------------------------+
```

Lưu đồ chi tiết `merge_two(left, right)`:

```text
[Bắt đầu merge_two(left, right)]
  i = 0, j = 0, merged = [], cmp = 0
            |
            v
  +---> i < len(left) VÀ j < len(right)? ---(Không)---> Nối left[i:] và right[j:] vào merged
  |         | (Có)                                                |
  |         v                                                     v
  |      cmp += 1                                       Trả về (merged, cmp) ---> [Kết thúc]
  |         |
  |         v
  |   left[i][0] <= right[j][0]?
  |     /                 \
  |   (Có)               (Không)
  |    v                    v
  |  append(left[i])     append(right[j])
  |  i += 1              j += 1
  |     \                 /
  +------+<--------------+
```

### Chạy tay trên dữ liệu mẫu (`0 -> 4 -> 11`)

Dữ liệu mẫu `make_offices()`:
- **Bưu cục 1 — Cầu Giấy (3):** `(07:10, VP1001)`, `(08:30, VP1003)`, `(10:15, VP1005)`
- **Bưu cục 2 — Hà Đông (2):** `(07:10, VP1002)`, `(09:00, VP1004)`
- **Bưu cục 3 — Long Biên (3):** `(07:45, VP1006)`, `(09:45, VP1007)`, `(11:30, VP1008)`

| Giai đoạn | Diễn biến các phép so sánh | Danh sách kết quả `merged` | Số phép so sánh tích lũy |
|---|---|---|---|
| **Sau bưu cục 1 (Cầu Giấy)** | Khởi tạo `list(items)` — không so sánh | `(07:10, VP1001)`, `(08:30, VP1003)`, `(10:15, VP1005)` | **0** |
| **Sau bưu cục 2 (Hà Đông)** | 1) `07:10 <= 07:10` (Đ → VP1001)<br>2) `08:30 <= 07:10` (S → VP1002)<br>3) `08:30 <= 09:00` (Đ → VP1003)<br>4) `10:15 <= 09:00` (S → VP1004)<br>*(Nối dư: VP1005)* | `(07:10, VP1001)`, `(07:10, VP1002)`, `(08:30, VP1003)`, `(09:00, VP1004)`, `(10:15, VP1005)` | 0 + 4 = **4** |
| **Sau bưu cục 3 (Long Biên)** | 1) `07:10 <= 07:45` (Đ → VP1001)<br>2) `07:10 <= 07:45` (Đ → VP1002)<br>3) `08:30 <= 07:45` (S → VP1006)<br>4) `08:30 <= 09:45` (Đ → VP1003)<br>5) `09:00 <= 09:45` (Đ → VP1004)<br>6) `10:15 <= 09:45` (S → VP1007)<br>7) `10:15 <= 11:30` (Đ → VP1005)<br>*(Nối dư: VP1008)* | `(07:10, VP1001)`, `(07:10, VP1002)`, `(07:45, VP1006)`, `(08:30, VP1003)`, `(09:00, VP1004)`, `(09:45, VP1007)`, `(10:15, VP1005)`, `(11:30, VP1008)` | 4 + 7 = **11** |

---

## 3. Vì sao điều kiện `<=` trong `merge_two` và thứ tự trộn bảo đảm quy định cùng giờ?

1. **Thứ tự trộn cố định từ bưu cục 1 đến $k$:** Ở bước trộn bưu cục thứ $r$, toàn bộ phần tử trong danh sách bên trái (`left`) đều thuộc các bưu cục $1 \dots r-1$ (đứng trước), còn danh sách bên phải (`right`) chỉ gồm các bưu phẩm của bưu cục $r$ (đứng sau).
2. **Toán tử `<=` tạo tính ổn định (stability):** Khi gặp hai bưu phẩm cùng giờ (`left[i][0] == right[j][0]`), điều kiện `left[i][0] <= right[j][0]` luôn trả về `True`, buộc thuật toán lấy phần tử của `left` đưa vào bảng kê trước. Nếu dùng `<`, phần tử cùng giờ của bưu cục sau sẽ bị đảo lên trước.
3. **Kết luận:** Nhờ quy nạp qua từng bước trộn, với mọi cặp bưu phẩm cùng giờ, bưu cục đứng trước trong danh sách luôn xuất hiện trước và không thay đổi giữa các lần in (ví dụ `VP1001` của Cầu Giấy luôn đứng trước `VP1002` của Hà Đông ở mốc `07:10`).

---

## 4. Phân tích độ phức tạp & gợi ý cách trộn tốn ít hơn

### Số phần tử được chép khi trộn lần lượt
Giả sử có $k$ bưu cục, mỗi bưu cục có $m$ bưu phẩm (tổng $N = k \cdot m$):
- Bước 1 (chép bưu cục 1): chép $m$ phần tử.
- Bước 2 (trộn kích thước $m$ và $m$): chép $2m$ phần tử.
- Bước 3 (trộn kích thước $2m$ và $m$): chép $3m$ phần tử.
- ...
- Bước $k$ (trộn kích thước $(k-1)m$ và $m$): chép $km$ phần tử.

Tổng số phần tử được chép là:
$$T(k, m) = m + 2m + 3m + \dots + km = m \cdot rac{k(k + 1)}{2} pprox rac{k^2 \cdot m}{2}$$

Độ phức tạp thời gian là $O(k^2 m) = O(kN)$ vì các phần tử của bưu cục đầu tiên bị duyệt và chép lại lặp đi lặp lại tới $k$ lần.

### Gợi ý cách trộn tốn ít chi phí hơn (Trộn ghép cặp chia để trị — Pairwise / Bottom-up k-way Merge)
Thay vì gộp tuần tự từng bưu cục vào một danh sách tích lũy ngày càng phình to, ta ghép cặp từng đôi danh sách liền kề để trộn theo từng vòng:
- Vòng 1: trộn `(BC1, BC2)`, `(BC3, BC4)`, ..., `(BC_{k-1}, BC_k)`.
- Vòng 2: trộn từng cặp liền kề các danh sách thu được từ vòng 1.
- Lặp lại cho đến khi chỉ còn đúng 1 danh sách chung.

**Hiệu quả:**
- Tổng số vòng chỉ còn $\lceil \log_2 k ceil$, mỗi vòng chỉ chép tổng cộng $k \cdot m$ phần tử → số phép chép giảm từ cỡ $rac{k^2 m}{2}$ xuống còn $O(k m \log_2 k)$.
- Vẫn bảo toàn tuyệt đối quy định cùng giờ vì mỗi phép `merge_two` luôn đặt nhóm bưu cục có chỉ số nhỏ hơn ở vế trái và giữ điều kiện `<=`.
