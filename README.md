# 📚 Book Rental System
### Hệ thống cho thuê sách trực tuyến — Đồ án môn Lập Trình Web

---

## 🚀 Hướng Dẫn Cài Đặt & Chạy

### Bước 1 — Tạo môi trường ảo (khuyến nghị)
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### Bước 2 — Cài thư viện
```bash
pip install -r requirements.txt
```

### Bước 3 — Chạy ứng dụng
```bash
python app.py
```

### Bước 4 — Mở trình duyệt
```
http://127.0.0.1:5000
```

---

## 👤 Tài Khoản Mặc Định

| Role  | Username | Password |
|-------|----------|----------|
| Admin | admin    | admin123 |

Admin có thể: thêm, sửa, xóa sách và xem tất cả lịch sử thuê.
User thường có thể: đăng ký, đăng nhập, thuê sách, trả sách.

---

## 📁 Cấu Trúc Thư Mục

```
book_rental/
├── app.py              # File chính — routes & logic
├── models.py           # Thiết kế database (User, Book, Rental)
├── database.db         # File SQLite (tự tạo khi chạy)
├── requirements.txt    # Danh sách thư viện cần cài
├── README.md           # Hướng dẫn này
├── static/
│   ├── css/
│   │   └── style.css   # Giao diện
│   └── uploads/        # Ảnh bìa sách upload lên
└── templates/
    ├── base.html        # Layout chung (navbar, flash messages)
    ├── login.html       # Trang đăng nhập
    ├── register.html    # Trang đăng ký
    ├── index.html       # Trang chủ — danh sách & tìm kiếm sách
    ├── add_book.html    # Thêm sách mới (admin)
    ├── edit_book.html   # Sửa thông tin sách (admin)
    └── rentals.html     # Lịch sử thuê sách
```

---

## ✨ Tính Năng

- ✅ Đăng ký / Đăng nhập (mật khẩu được mã hóa)
- ✅ Tìm kiếm sách theo tên, tác giả, thể loại
- ✅ Lọc sách theo thể loại
- ✅ Thuê sách / Trả sách
- ✅ Lịch sử thuê cá nhân
- ✅ CRUD sách (Admin)
- ✅ Upload ảnh bìa sách (tính năng nâng cao)
- ✅ Giao diện responsive (mobile-friendly)
