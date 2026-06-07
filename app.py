import os
import time
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
# SỬA ĐỔI: Import thêm thực thể Review từ models
from models import db, User, Book, Rental, Review

# ─── Cấu hình ứng dụng ────────────────────────────────────────────────────────

app = Flask(__name__)
app.secret_key = 'booksecret2024'  # Khóa bí mật để mã hóa session

# Đường dẫn tới file cơ sở dữ liệu SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Thư mục lưu ảnh upload
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Tạo thư mục uploads nếu chưa tồn tại để tránh lỗi crash khi lưu file
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Các định dạng ảnh được phép upload
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

db.init_app(app)

# ─── Hàm tiện ích ─────────────────────────────────────────────────────────────

def allowed_file(filename):
    """Kiểm tra file có đúng định dạng ảnh không"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def login_required(f):
    """Decorator: Chỉ cho vào trang nếu đã đăng nhập"""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Vui lòng đăng nhập để tiếp tục.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: Chỉ cho vào trang nếu là admin"""
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('is_admin'):
            flash('Bạn không có quyền truy cập trang này.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


# Thêm property vào class Book một cách linh hoạt để Front-end dễ gọi
@app.context_processor
def utility_processor():
    def get_image_url(book_image_field):
        """Tự động xử lý trả về URL đúng cho ảnh online hoặc ảnh local"""
        if not book_image_field:
            return url_for('static', filename='uploads/default.jpg')
        if book_image_field.startswith('http://') or book_image_field.startswith('https://'):
            return book_image_field
        return url_for('static', filename='uploads/' + book_image_field)
    return dict(get_image_url=get_image_url)


# ─── Trang chủ ────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    keyword  = request.args.get('q', '').strip()  # Lấy từ khóa tìm kiếm
    category = request.args.get('category', '').strip()

    query = Book.query

    if keyword:
        # Tìm kiếm theo tên sách HOẶC tác giả HOẶC thể loại
        query = query.filter(
            db.or_(
                Book.title.ilike(f'%{keyword}%'),
                Book.author.ilike(f'%{keyword}%'),
                Book.category.ilike(f'%{keyword}%')
            )
        )

    if category:
        query = query.filter(Book.category == category)

    books      = query.all()
    categories = db.session.query(Book.category).distinct().all()
    categories = [c[0] for c in categories]

    return render_template('index.html',
                           books=books,
                           categories=categories,
                           keyword=keyword,
                           selected_category=category)

# ─── Đăng ký ──────────────────────────────────────────────────────────────────

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        # Kiểm tra username đã tồn tại chưa
        if User.query.filter_by(username=username).first():
            flash('Tên đăng nhập đã tồn tại!', 'danger')
            return redirect(url_for('register'))

        if len(username) < 3 or len(password) < 4:
            flash('Username tối thiểu 3 ký tự, password tối thiểu 4 ký tự.', 'warning')
            return redirect(url_for('register'))

        # Mã hóa mật khẩu trước khi lưu
        hashed_pw = generate_password_hash(password)
        new_user  = User(username=username, password=hashed_pw)
        db.session.add(new_user)
        db.session.commit()

        flash('Đăng ký thành công! Hãy đăng nhập.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

# ─── Đăng nhập ────────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            # Lưu thông tin vào session
            session['user_id']  = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            flash(f'Chào mừng {user.username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Sai tên đăng nhập hoặc mật khẩu!', 'danger')

    return render_template('login.html')

# ─── Đăng xuất ────────────────────────────────────────────────────────────────

@app.route('/logout')
def logout():
    session.clear()
    flash('Đã đăng xuất thành công.', 'info')
    return redirect(url_for('login'))

# ─── Thêm sách (Admin) ────────────────────────────────────────────────────────

@app.route('/add_book', methods=['GET', 'POST'])
@login_required
@admin_required
def add_book():
    if request.method == 'POST':
        title    = request.form['title'].strip()
        author   = request.form['author'].strip()
        category = request.form['category'].strip()
        quantity = int(request.form['quantity'])
        price    = int(request.form.get('price', 0))
        description = request.form.get('description', '').strip() or 'Chưa có cốt truyện tóm tắt.'
        image_filename = 'default.jpg'

        # Xử lý upload ảnh
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename = f"{int(time.time())}_{secure_filename(file.filename)}"
            image_filename = filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        new_book = Book(title=title, author=author,
                        category=category, quantity=quantity,
                        price=price, image=image_filename, description=description)
        db.session.add(new_book)
        db.session.commit()
        flash('Thêm sách thành công!', 'success')
        return redirect(url_for('index'))

    return render_template('add_book.html')

# ─── Sửa sách (Admin) ─────────────────────────────────────────────────────────

@app.route('/edit_book/<int:book_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)

    if request.method == 'POST':
        book.title    = request.form['title'].strip()
        book.author   = request.form['author'].strip()
        book.category = request.form['category'].strip()
        book.quantity = int(request.form['quantity'])
        book.price    = int(request.form.get('price', 0))
        book.description = request.form.get('description', '').strip() or 'Chưa có cốt truyện tóm tắt.'

        # Xử lý upload ảnh mới
        file = request.files.get('image')
        if file and file.filename and allowed_file(file.filename):
            filename   = f"{int(time.time())}_{secure_filename(file.filename)}"
            book.image = filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        db.session.commit()
        flash('Cập nhật sách thành công!', 'success')
        return redirect(url_for('index'))

    return render_template('edit_book.html', book=book)

# ─── Xóa sách (Admin) ─────────────────────────────────────────────────────────

@app.route('/delete_book/<int:book_id>')
@login_required
@admin_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    flash('Đã xóa sách!', 'success')
    return redirect(url_for('index'))

# ─── Thuê sách ────────────────────────────────────────────────────────────────

@app.route('/rent/<int:book_id>')
@login_required
def rent_book(book_id):
    book = Book.query.get_or_404(book_id)

    if book.quantity <= 0:
        flash('Sách này hiện đã hết!', 'danger')
        return redirect(url_for('index'))

    existing = Rental.query.filter_by(
        user_id=session['user_id'],
        book_id=book_id,
        return_date=None
    ).first()

    if existing:
        flash('Bạn đang thuê cuốn sách này rồi!', 'warning')
        return redirect(url_for('index'))

    rental        = Rental(user_id=session['user_id'], book_id=book_id)
    book.quantity -= 1
    db.session.add(rental)
    db.session.commit()
    flash(f'Thuê sách "{book.title}" thành công! Vui lòng kiểm tra hóa đơn thanh toán.', 'success')
    return redirect(url_for('my_rentals'))

# ─── Trả sách ─────────────────────────────────────────────────────────────────

@app.route('/return/<int:rental_id>')
@login_required
def return_book(rental_id):
    rental = Rental.query.get_or_404(rental_id)

    if rental.user_id != session['user_id'] and not session.get('is_admin'):
        flash('Bạn không có quyền trả sách này.', 'danger')
        return redirect(url_for('my_rentals'))

    rental.return_date    = datetime.now()
    rental.book.quantity += 1
    db.session.commit()
    flash('Trả sách thành công!', 'success')
    return redirect(url_for('my_rentals'))

# ─── Hiển thị trang hóa đơn chứa mã QR Chuyển Khoản Ngân Hàng ─────────────────

@app.route('/pay/<int:rental_id>')
@login_required
def pay_rental(rental_id):
    rental = Rental.query.get_or_404(rental_id)
    
    if rental.user_id != session['user_id']:
        flash('Bạn không có quyền thực hiện thanh toán hóa đơn này.', 'danger')
        return redirect(url_for('my_rentals'))
        
    if rental.payment_status == 'Đã thanh toán':
        flash('Hóa đơn này đã được thanh toán hoàn tất.', 'info')
        return redirect(url_for('my_rentals'))

    BANK_ID = "ocb"
    ACCOUNT_NO = "0987720227"
    ACCOUNT_NAME = "LE TUAN ANH"
    
    purpose = f"ThueSach{rental.id}"
    qr_url = f"https://img.vietqr.io/image/{BANK_ID}-{ACCOUNT_NO}-compact2.png?amount={rental.book.price}&addInfo={purpose}&accountName={ACCOUNT_NAME}"

    return render_template('pay_invoice.html', rental=rental, qr_url=qr_url)

# ─── Xử lý khi người dùng xác nhận đã chuyển tiền ─────────────────────────────

@app.route('/pay/confirm/<int:rental_id>', methods=['POST'])
@login_required
def confirm_payment(rental_id):
    rental = Rental.query.get_or_404(rental_id)
    
    if rental.user_id != session['user_id']:
        flash('Yêu cầu không hợp lệ.', 'danger')
        return redirect(url_for('my_rentals'))
        
    rental.payment_status = 'Chờ duyệt tiền'
    db.session.commit()
    
    flash(f'Yêu cầu thanh toán cho cuốn "{rental.book.title}" đã được gửi đi! Vui lòng chờ Admin xác nhận.', 'warning')
    return redirect(url_for('my_rentals'))

# ─── Duyệt thanh toán chính thức (Dành cho Admin) ─────────────────────────────

@app.route('/admin/confirm_payment/<int:rental_id>')
@login_required
@admin_required
def admin_confirm_payment(rental_id):
    rental = Rental.query.get_or_404(rental_id)
    rental.payment_status = 'Đã thanh toán'
    db.session.commit()
    
    user = User.query.get(rental.user_id)
    username = user.username if user else f"User #{rental.user_id}"
    
    flash(f'Đã duyệt trạng thái thanh toán hóa đơn thành công cho "{username}"!', 'success')
    return redirect(url_for('all_rentals'))

# ─── Lịch sử thuê của tôi ─────────────────────────────────────────────────────

@app.route('/my_rentals')
@login_required
def my_rentals():
    rentals = Rental.query.filter_by(user_id=session['user_id'])\
                          .order_by(Rental.rent_date.desc()).all()
    return render_template('rentals.html', rentals=rentals)

# ─── Quản lý tất cả thuê (Admin) ──────────────────────────────────────────────

@app.route('/all_rentals')
@login_required
@admin_required
def all_rentals():
    rentals = Rental.query.order_by(Rental.rent_date.desc()).all()
    return render_template('rentals.html', rentals=rentals, is_all=True)


# ─── THÊM MỚI: Route xem chi tiết cuốn sách & review ─────────────────────────

@app.route('/book/<int:book_id>')
def book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    return render_template('book_detail.html', book=book)


# ─── THÊM MỚI: Route xử lý viết bài đánh giá (Review) ─────────────────────────

@app.route('/book/<int:book_id>/review', methods=['POST'])
@login_required
def add_review(book_id):
    book = Book.query.get_or_404(book_id)
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '').strip()

    if comment:
        new_review = Review(user_id=session['user_id'], book_id=book.id, rating=rating, comment=comment)
        db.session.add(new_review)
        db.session.commit()
        flash('Cảm ơn bạn đã gửi đánh giá cho cuốn sách này!', 'success')
    else:
        flash('Nội dung bình luận không được bỏ trống.', 'danger')
        
    return redirect(url_for('book_detail', book_id=book.id))


# ─── Khởi tạo database và nạp dữ liệu mẫu ──────────────────────────────────────

with app.app_context():
    db.create_all()

    # Tạo tài khoản admin mặc định nếu chưa có
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("✅ Tạo tài khoản admin (admin / admin123)")

    # Khởi tạo giá tiền và cốt truyện cho 21 cuốn sách mẫu
    if Book.query.count() == 0:
        sample_books = [
            # Phát triển bản thân / Kỹ năng
            Book(title='Đắc Nhân Tâm', author='Dale Carnegie', category='Phát triển bản thân', quantity=5, price=15000, image='dac-nhan-tam.jpg',
                 description='Tác phẩm nghệ thuật ứng xử kinh điển mọi thời đại, đưa ra các nguyên tắc cốt lõi giúp thấu hiểu lòng người và xây dựng mối quan hệ tốt đẹp.'),
            Book(title='Đi Tìm Lẽ Sống', author='Viktor Frankl', category='Phát triển bản thân', quantity=4, price=12000, image='di-tim-le-song.jpg',
                 description='Hồi ký của một bác sĩ tâm thần sống sót qua trại tập trung Đức Quốc Xã, đúc kết về sức mạnh ý chí và việc tìm kiếm ý nghĩa cuộc sống.'),
            Book(title='Hiệu Ứng Bướm', author='Andy Andrews', category='Phát triển bản thân', quantity=3, price=10000, image='hieu-ung-buom.jpg',
                 description='Cuốn sách truyền cảm hứng sâu sắc, chứng minh rằng mỗi hành động nhỏ bé của bạn hôm nay đều có thể thay đổi cục diện thế giới ngày mai.'),
            Book(title='Tuổi Trẻ Đáng Giá Bao Nhiêu?', author='Rosie Nguyễn', category='Kỹ năng sống', quantity=7, price=15000, image='tuoi-tre-dang-gia-bao-nhieu.jpg',
                 description='Những lời tâm sự mộc mạc và bài học quý giá dành cho người trẻ về việc định vị bản thân, học tập, đi và cống hiến hết mình.'),
            Book(title='Khuyến Học', author='Fukuzawa Yukichi', category='Phát triển bản thân', quantity=5, price=12000, image='khuyen-hoc.jpg',
                 description='Tác phẩm làm thay đổi lịch sử giáo dục Nhật Bản, nhấn mạnh tầm quan trọng của sự hiếu học và tinh thần độc lập tự cường.'),
            
            # Văn học / Tiểu thuyết kinh điển
            Book(title='Nhà Giả Kim', author='Paulo Coelho', category='Văn học', quantity=10, price=15000, image='nha-gia-kim.jpg',
                 description='Hành trình băng qua sa mạc của cậu bé chăn cừu Santiago đi tìm kho báu, để rồi nhận ra chân lý tối cao nằm ngay trong tim mình.'),
            Book(title='Giết Con Chim Nhại', author='Harper Lee', category='Văn học kinh điển', quantity=4, price=18000, image='giet-con-chim-nhai.jpg',
                 description='Thông qua đôi mắt của cô bé Scout, tác phẩm bóc trần định kiến sắc tộc sâu sắc và bài học về lòng vị tha, công lý tại miền Nam nước Mỹ.'),
            Book(title='Tội Ác Và Hình Phạt', author='Fyodor Dostoevsky', category='Văn học kinh điển', quantity=3, price=20000, image='toi-ac-va-hinh-phat.jpg',
                 description='Cuộc đấu tranh nội tâm dữ dội đầy ám ảnh của chàng sinh viên nghèo Raskolnikov sau khi thực hiện một vụ giết người để thực thi công lý rởm.'),
            Book(title='Chiến Tranh Và Hòa Bình', author='Leo Tolstoy', category='Văn học kinh điển', quantity=2, price=25000, image='chien-tranh-va-hoa-binh.jpg',
                 description='Bức tranh sử thi hoành tráng tái hiện số phận con người và đất nước Nga trong giai đoạn cuộc chiến tranh chống Napoléon diễn ra khốc liệt.'),
            Book(title='Rừng Na Uy', author='Haruki Murakami', category='Tiểu thuyết', quantity=5, price=15000, image='rung-na-uy.jpg',
                 description='Cuốn tiểu thuyết nhuốm màu u buồn, hoài niệm về sự cô đơn, tình yêu, cái chết và những khủng hoảng tâm lý của tuổi trưởng thành.'),
            Book(title='Người Đua Diều', author='Khaled Hosseini', category='Tiểu thuyết', quantity=4, price=15000, image='nguoi-dua-dieu.jpg',
                 description='Câu chuyện cảm động đầy đau đớn về tình bạn, sự phản bội và hành trình chuộc lỗi của Amir trên nền bối cảnh Afghanistan loạn lạc.'),
            Book(title='Bắt Trẻ Đồng Xanh', author='J.D. Salinger', category='Tiểu thuyết', quantity=5, price=12000, image='bat-tre-dong-xanh.jpg',
                 description='Lời tự sự nổi loạn, chán chường nhưng đầy chân thật của cậu thiếu niên Holden Caulfield trước thế giới người lớn giả dối.'),
            Book(title='1984', author='George Orwell', category='Tiểu thuyết viễn tưởng', quantity=6, price=14000, image='1984-book.jpg',
                 description='Tác phẩm phản địa đàng kinh điển vẽ nên một xã hội giả tưởng bị kiểm soát toàn diện về cả tư tưởng, hành vi thông qua Big Brother.'),
            
            # Kinh doanh / Tài chính
            Book(title='Cha Giàu Cha Nghèo', author='Robert Kiyosaki', category='Kinh doanh', quantity=8, price=18000, image='cha-giau-cha-ngheo.jpg',
                 description='Cuốn sách định hình lại tư duy tài chính, vạch rõ sự khác biệt giữa tài sản - tiêu sản và cách người giàu bắt tiền bạc làm việc cho mình.'),
            Book(title='Hiệu Ứng Chim Mồi', author='Podolny & Joel', category='Kinh doanh', quantity=5, price=12000, image='hieu-ung-chim-moi.jpg',
                 description='Khám phá các đòn bẩy tâm lý tinh tế trong kinh doanh giúp người bán định giá và điều hướng hành vi mua hàng của khách một cách kỳ diệu.'),
            
            # Khoa học / Lịch sử
            Book(title='Sapiens: Lược Sử Loài Người', author='Yuval Noah Harari', category='Khoa học lịch sử', quantity=6, price=22000, image='sapiens-luoc-su-loai-nguoi.jpg',
                 description='Góc nhìn đột phá giải mã toàn bộ tiến trình lịch sử loài người từ một sinh vật vô danh vươn lên làm chủ thế giới nhờ khả năng hư cấu.'),
            Book(title='Vũ Trụ', author='Carl Sagan', category='Khoa học vũ trụ', quantity=3, price=20000, image='vu-tru.jpg',
                 description='Cuốn sách khoa học đại chúng tuyệt vời đưa độc giả du hành không gian, tìm hiểu về nguồn gốc của sự sống, các vì sao và nền văn minh.'),
            Book(title='Tư Duy Nhanh Và Chậm', author='Daniel Kahneman', category='Tâm lý học', quantity=4, price=18000, image='tu-duy-nhanh-va-cham.jpg',
                 description='Kiệt tác tâm lý học bóc tách hai hệ thống tư duy kiểm soát não bộ con người: Hệ thống 1 tự động, nhanh chóng và Hệ thống 2 chậm rãi, logic.'),
            
            # Tâm linh / Triết học / Chữa lành
            Book(title='Muôn Kiếp Nhân Sinh', author='Nguyên Phong', category='Tâm linh triết học', quantity=5, price=18000, image='muon-kiep-nhan-sinh.jpg',
                 description='Những câu chuyện tiền kiếp kỳ bí đan xen các bài học sâu sắc về luật nhân quả, luân hồi và tương lai của nền văn minh nhân loại.'),
            Book(title='Sức Mạnh Của Hiện Tại', author='Eckhart Tolle', category='Tâm linh triết học', quantity=4, price=15000, image='suc-manh-cua-hien-tai.jpg',
                 description='Cuốn sách chữa lành chỉ ra con đường giải thoát tâm trí khỏi những muộn phiền quá khứ và lo lắng tương lai bằng cách sống trọn vẹn ở hiện tại.'),
            Book(title='Không Diệt Không Sinh Đừng Sợ Hãi', author='Thích Nhất Hạnh', category='Tâm linh triết học', quantity=5, price=15000, image='khong-diet-khong-sinh-dung-so-hai.jpg',
                 description='Lời giảng thiền định nhẹ nhàng giúp ta nhìn thấu bản chất của sự sống và cái chết, xóa bỏ mọi nỗi sợ hãi để đạt đến sự bình yên nội tại.')
        ]
        db.session.add_all(sample_books)
        db.session.commit()
        print("✅ Đã khởi tạo thành công 21 cuốn sách kèm tóm tắt cốt truyện và giá thuê.")

if __name__ == '__main__':
    app.run(debug=True)