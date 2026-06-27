# Hướng dẫn sử dụng

Ứng dụng này dùng để đọc dữ liệu từ các file PDF hóa đơn và các item trong từng hóa đơn, xuất ra dữ liệu với 2 tab:
-Tab 1: Invoices: chứa thông tin các hóa đơn
-Tab 2: Items: Chứa thông tin item của từng hóa đơn 
-Sau đó có thể xem trước dữ liệu trên Streamlit, lưu ra file Excel, hoặc upload lên Google Sheet.

## 1. Cài đặt môi trường

Vào thư mục project:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Chuẩn bị file

- Các file pdf hóa đơn trong thư mục `invoices`.
- Đảm bảo có file JSON Google Service Account để dùng cho Google Sheet.
- File mặc định là `google-service.json`.
- File google sheet ở trên drive đã share access mode - edit/write cho google service user

## 3. Chạy ứng dụng Streamlit

```bash
streamlit run streamlit_app.py
```

## 4. Các trường cần nhập ở sidebar

### a) Extract Data
- `Invoices folder`: thư mục chứa PDF hóa đơn: mặc định là invoices
- `Sheet name 1`: tên sheet cho dữ liệu hóa đơn: mặc định là Invoices
- `Sheet name 2`: tên sheet cho dữ liệu item: mặc định là Items

### b) Upload to Google Sheet
- `Google Sheet ID`: ID của Google Sheet cần ghi dữ liệu
- `Credentials file`: đường dẫn tới file `google-service.json`
- `Write mode`:
  - `Replace sheet`: xóa toàn bộ dữ liệu cũ rồi ghi mới
  - `Append rows`: chỉ thêm dữ liệu mới, không ghi đè dữ liệu cũ

### c) Save Excel
- `Excel file name (.xlsx)`: tên file Excel sẽ tạo ra: mặc định là invoices.xlsx

## 5. Các chức năng chính

### 5.1 Preview dữ liệu
Nhấn nút:
- `Extract data and Preview`

Chức năng này sẽ:
- đọc các file PDF
- trích xuất dữ liệu
- hiển thị kết quả ngay trên Streamlit

### 5.2 Xuất ra file Excel
Nhấn nút:
- `Extract data and Save to Excel`

Chức năng này sẽ:
- đọc PDF
- tạo file Excel
- lưu vào thư mục hiện tại

### 5.3 Upload lên Google Sheet
Nhấn nút:
- `Extract data and Upload to Google Sheet`

Chức năng này sẽ:
- đọc PDF
- ghi dữ liệu vào Google Sheet

## 6. Cách dùng Write mode và Append mode

### Replace sheet
- Dùng khi muốn ghi lại toàn bộ dữ liệu mới.
- Dữ liệu cũ trong sheet sẽ bị xóa và thay bằng dữ liệu mới.

### Append rows
- Dùng khi muốn giữ dữ liệu cũ và chỉ thêm dữ liệu mới ở cuối preview/ excel/ google sheet
- Hữu ích khi chạy nhiều lần với các hóa đơn mới.

## 7. Cách kiểm tra dữ liệu

Sau khi chạy, bạn có thể kiểm tra bằng các cách sau:

1/ Nếu chạy `Write mode`
- Nếu `Preview + Write mode`: Xem kết quả preview ở trang Streamlit.
- Nếu lưu `Excel + Write mode`: Mở file Excel đã tạo ra và xem kết quả.
- Nếu lưu `google sheet + Write mode`: Mở Google Sheet đã upload và xem kết quả.

2/ Nếu chạy `Append mode`
- Move 1 file hóa đơn pdf ra khỏi thư mục invoices
- Nếu `Preview + Write mode`: Xem kết quả preview ở trang Streamlit. => sẽ không có inovoice đã move ở trên trong kết quả
- Nếu lưu `Excel + Write mode`: Mở file Excel đã tạo ra và xem kết quả. => sẽ không có inovoice đã move ở trên trong kết quả
- Nếu lưu `google sheet + Write mode`: Mở Google Sheet đã upload và xem kết quả. => sẽ không có inovoice đã move ở trên trong kết quả
- Move file hóa đơn pdf ở trên về lại thử mục invoices
- Nếu `Preview + Append mode`: Xem kết quả preview ở trang Streamlit. => sẽ có inovoice đã move ở trên trong kết quả Ở DÒNG DƯỚI CÙNG của Preview
- Nếu lưu `Excel + Append mode`: Mở file Excel đã tạo ra và xem kết quả. => sẽ có inovoice đã move ở trên trong kết quả Ở DÒNG DƯỚI CÙNG của excel
- Nếu lưu `google sheet + Append mode`: Mở Google Sheet đã upload và xem kết quả. => sẽ có inovoice đã move ở trên trong kết quả Ở DÒNG DƯỚI CÙNG của google sheet

## 8. Lưu ý quan trọng

- Hai tên sheet không được trùng nhau.
- File `google-service.json` phải đúng và có quyền truy cập Google Sheet.
- File google sheet ở trên drive đã share access mode - edit/write cho google service user
- Nếu thư mục `invoices` không có file PDF thì ứng dụng sẽ báo lỗi.
- Nếu dùng `Append rows`, chỉ các hóa đơn mới sẽ được thêm vào ở dòng dưới cùng

