from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# ─── BẢNG USER (TÀI KHOẢN NGƯỜI DÙNG) ─────────────────────────────────────────
class User(db.Model):
    __tablename__ = 'user'
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

    # Liên kết: 1 user có nhiều lịch sử thuê sách
    rentals  = db.relationship('Rental', backref='user', lazy=True)


# ─── BẢNG BOOK (THÔNG TIN SÁCH) ────────────────────────────────────────────────
class Book(db.Model):
    __tablename__ = 'book'
    id       = db.Column(db.Integer, primary_key=True)
    title    = db.Column(db.String(200), nullable=False)
    author   = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    image    = db.Column(db.String(300), default='default.jpg')
    price    = db.Column(db.Integer, default=0, nullable=False)
    
    # SỬA ĐỔI: Thêm trường lưu tóm tắt cốt truyện của cuốn sách
    description = db.Column(db.Text, nullable=True, default='Chưa có tóm tắt nội dung cho cuốn sách này.')

    # Liên kết: 1 sách có nhiều lịch sử thuê
    rentals  = db.relationship('Rental', backref='book', lazy=True)


# ─── BẢNG RENTAL (LỊCH SỬ THUÊ SÁCH) ──────────────────────────────────────────
class Rental(db.Model):
    __tablename__ = 'rental'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id     = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    rent_date   = db.Column(db.DateTime, default=datetime.now)
    return_date = db.Column(db.DateTime, nullable=True)  # None = chưa trả
    
    # Trạng thái thanh toán (Chưa thanh toán, Chờ duyệt tiền, Đã thanh toán)
    payment_status = db.Column(db.String(50), default='Chưa thanh toán', nullable=False)


# ─── THÊM MỚI: BẢNG REVIEW (ĐÁNH GIÁ & BÌNH LUẬN) ──────────────────────────────
class Review(db.Model):
    __tablename__ = 'review'
    id          = db.Column(db.Integer, primary_key=True)
    user_id     = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id     = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    rating      = db.Column(db.Integer, nullable=False)  # Điểm số chấm từ 1 đến 5 sao
    comment     = db.Column(db.Text, nullable=False)     # Nội dung bình luận cảm nghĩ
    created_at  = db.Column(db.DateTime, default=datetime.now)

    # Thiết lập mối quan hệ liên kết ngược để lấy nhanh thông tin người dùng đã viết review
    user = db.relationship('User', backref=db.backref('reviews', lazy=True))
    book = db.relationship('Book', backref=db.backref('reviews', lazy=True))