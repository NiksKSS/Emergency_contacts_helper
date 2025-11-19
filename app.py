from flask import Flask, render_template, redirect, url_for, request, flash, send_file
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from models import EmergencyContact, User, AuditLog, Base, Responder
from utils import SessionLocal, log_action
from forms import LoginForm, ContactForm, UserForm, ResponderForm
from datetime import datetime, timedelta
import io
import csv
from sqlalchemy.exc import IntegrityError
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
import pandas as pd

app = Flask(__name__)
app.secret_key = 'change-this-secret-for-production'  

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

REGIONS = [
    "Алтайский край", "Амурская область", "Архангельская область",
    "Белгородская область", "Брянская область", "Владимирская область",
    "Волгоградская область", "Вологодская область", "Воронежская область",
    "Еврейская автономная область", "Забайкальский край", "Ивановская область",
    "Иркутская область", "Кабардино-Балкарская Республика", "Калининградская область",
    "Калужская область", "Камчатский край", "Кемеровская область",
    "Кировская область", "Костромская область", "Краснодарский край",
    "Красноярский край", "Курганская область", "Курская область",
    "Ленинградская область", "Липецкая область", "Магаданская область",
    "Московская область", "Мурманская область", "Нижегородская область",
    "Новгородская область", "Новосибирская область", "Омская область",
    "Оренбургская область", "Орловская область", "Пензенская область",
    "Пермский край", "Приморский край", "Псковская область"
]


class UserLogin(UserMixin):
    def __init__(self, user):
        self.user = user
        self.id = str(user.id)
        self.role = user.role
        self.username = user.username
        self.can_edit = bool(getattr(user, 'can_edit', False))

@login_manager.user_loader
def load_user(user_id):
    session = SessionLocal()
    try:
        user = session.get(User, int(user_id))
    finally:
        session.close()
    if user:
        return UserLogin(user)
    return None

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    session = SessionLocal()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        user = session.query(User).filter_by(username=username).first()
        if user:
            # проверяем блокировку
            if user.locked_until and user.locked_until > datetime.utcnow():
                flash('Аккаунт заблокирован. Попробуйте позже.', 'danger')
                session.close()
                return render_template('login.html', form=form)
            if check_password_hash(user.password_hash, password):
                # сброс неудачных попыток
                user.failed_attempts = 0
                user.locked_until = None
                session.commit()
                login_user(UserLogin(user))
                # логирование в отдельной сессии
                log_action(None, user.username, user.id, 'login', ip=request.remote_addr)
                session.close()
                return redirect(url_for('index'))
            else:
                user.failed_attempts = (user.failed_attempts or 0) + 1
                if user.failed_attempts >= 3:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=15)
                session.commit()
        flash('Неверный логин/пароль', 'danger')
    session.close()
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    # логируем выход
    log_action(None, current_user.username, int(current_user.id), 'logout', ip=request.remote_addr)
    logout_user()
    return redirect(url_for('login'))

def admin_required(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Требуется роль администратора', 'danger')
            return redirect(url_for('index'))
        return fn(*args, **kwargs)
    return wrapper

@app.route('/', methods=['GET'])
@login_required
def index():
    q = request.args.get('q', '')
    type_filter = request.args.get('type', '')
    region_filter = request.args.get('region', '')
    show_archived = request.args.get('arch', '') == '1'

    session = SessionLocal()
    try:
        qry = session.query(EmergencyContact)
        if q:
            qry = qry.filter(EmergencyContact.name.ilike(f'%{q}%'))
        if type_filter:
            qry = qry.filter(EmergencyContact.type == type_filter)
        if region_filter:
            qry = qry.filter(EmergencyContact.region.ilike(f'%{region_filter}%'))
        if not show_archived:
            qry = qry.filter(EmergencyContact.archived == False)
        contacts = qry.order_by(EmergencyContact.name).all()
    finally:
        session.close()

    # передаём статический список регионов в шаблон
    return render_template('index.html',
                           contacts=contacts,
                           q=q,
                           type_filter=type_filter,
                           region_filter=region_filter,
                           show_archived=show_archived,
                           regions=REGIONS)

@app.route('/contact/add', methods=['GET', 'POST'])
@login_required
def add_contact():
    if not (current_user.role == 'admin' or current_user.can_edit):
        flash("У вас нет прав на добавление записей", "danger")
        return redirect(url_for('index'))

    form = ContactForm()
    session = SessionLocal()
    try:
        if form.validate_on_submit():
            try:
                contact = EmergencyContact(
                    name=form.name.data,
                    type=form.type.data,
                    region=form.region.data,
                    phone=form.phone.data,
                    work_hours=form.work_hours.data,
                    note=form.note.data,
                    updated_at=datetime.utcnow()
                )
                session.add(contact)
                session.commit()
                contact_id = contact.id
                # лог в отдельной сессии
                log_action(None, current_user.username, int(current_user.id), f'create_contact:{contact_id}', ip=request.remote_addr)
                flash('Запись добавлена', 'success')
                return redirect(url_for('index'))
            except Exception as e:
                session.rollback()
                flash('Ошибка при сохранении: ' + str(e), 'danger')

        # используем статический список регионов
        regions = REGIONS
    finally:
        session.close()

    return render_template('add_edit.html', form=form, action='Добавить', regions=regions)

@app.route('/contact/<int:cid>/edit', methods=['GET', 'POST'])
@login_required
def edit_contact(cid):
    if not (current_user.role == 'admin' or current_user.can_edit):
        flash("У вас нет прав на редактирование", "danger")
        return redirect(url_for('index'))

    session = SessionLocal()
    try:
        contact = session.get(EmergencyContact, cid)
        if not contact:
            flash('Не найдено', 'danger')
            return redirect(url_for('index'))
        form = ContactForm(obj=contact)
        if form.validate_on_submit():
            contact.name = form.name.data
            contact.type = form.type.data
            contact.region = form.region.data
            contact.phone = form.phone.data
            contact.work_hours = form.work_hours.data
            contact.note = form.note.data
            contact.archived = bool(form.archived.data)
            contact.updated_at = datetime.utcnow()
            session.commit()
            log_action(None, current_user.username, int(current_user.id), f'edit_contact:{contact.id}', ip=request.remote_addr)
            flash('Изменения сохранены', 'success')
            return redirect(url_for('index'))

        regions = REGIONS
    finally:
        session.close()

    return render_template('add_edit.html', form=form, action='Редактировать', regions=regions)

@app.route('/contact/<int:cid>/delete', methods=['POST'])
@login_required
@admin_required
def delete_contact(cid):
    session = SessionLocal()
    try:
        contact = session.get(EmergencyContact, cid)
        if not contact:
            flash('Не найдено', 'danger')
            return redirect(url_for('index'))
        contact.archived = True
        session.commit()
        log_action(None, current_user.username, int(current_user.id), f'archive_contact:{contact.id}', ip=request.remote_addr)
        flash('Запись перемещена в архив', 'info')
    finally:
        session.close()
    return redirect(url_for('index'))

@app.route('/export')
@login_required
def export_csv():
    session = SessionLocal()
    try:
        qry = session.query(EmergencyContact).filter(EmergencyContact.archived == False).order_by(EmergencyContact.name)
        contacts = qry.all()
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['id','name','type','region','phone','work_hours','note','updated_at'])
        for c in contacts:
            writer.writerow([c.id, c.name, c.type, c.region, c.phone, c.work_hours or '', c.note or '', c.updated_at.isoformat()])
        output.seek(0)
    finally:
        session.close()
    return send_file(io.BytesIO(output.getvalue().encode('utf-8')), mimetype='text/csv', as_attachment=True, download_name='contacts.csv')

@app.route('/audit')
@login_required
@admin_required
def audit():
    session = SessionLocal()
    try:
        logs = session.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(500).all()
    finally:
        session.close()
    return render_template('audit.html', logs=logs)

# Страница админа: управление пользователями
@app.route('/admin/users', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_users():
    session = SessionLocal()
    form = UserForm()
    try:
        if form.validate_on_submit():
            username = form.username.data
            pwd = form.password.data or 'changeme'
            role = form.role.data
            full_name = form.full_name.data
            position = form.position.data
            comment = form.comment.data
            identifier = form.identifier.data
            can_edit_flag = bool(form.can_edit.data)

            try:
                u = User(
                    username=username,
                    password_hash=generate_password_hash(pwd),
                    role=role,
                    full_name=full_name,
                    position=position,
                    comment=comment,
                    identifier=identifier,
                    can_edit=can_edit_flag
                )
                session.add(u)
                session.commit()
                log_action(None, current_user.username, int(current_user.id), f'create_user:{username}', ip=request.remote_addr)
                flash('Пользователь создан', 'success')
                return redirect(url_for('admin_users'))
            except IntegrityError:
                session.rollback()
                flash('Пользователь с таким логином уже существует', 'danger')

        users = session.query(User).order_by(User.username).all()
    finally:
        session.close()

    return render_template('admin_users.html', users=users, form=form)

# Удаление / блокировка пользователей (админ) 
@app.route('/admin/user/<int:uid>/delete', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(uid):
    session = SessionLocal()
    try:
        user = session.get(User, uid)
        if user:
            # нельзя удалить себя
            if str(user.id) == current_user.id:
                flash('Нельзя удалить себя', 'danger')
            else:
                session.delete(user)
                session.commit()
                log_action(None, current_user.username, int(current_user.id), f'delete_user:{user.username}', ip=request.remote_addr)
                flash('Пользователь удалён', 'info')
    finally:
        session.close()
    return redirect(url_for('admin_users'))

# Публичная регистрация responder (заявка на реакцию) 
@app.route('/register', methods=['GET', 'POST'])
def register_responder():
    form = ResponderForm()
    if form.validate_on_submit():
        session = SessionLocal()
        try:
            r = Responder(
                fullname=form.fullname.data,
                organization=form.organization.data,
                phone=form.phone.data,
                email=form.email.data,
                region=form.region.data,
                comment=form.comment.data
            )
            session.add(r)
            session.commit()
            log_action(None, None, None, f'register_responder:{r.id}', ip=request.remote_addr, details=r.fullname)
            flash('Заявка отправлена — администратор её проверит', 'success')
            return redirect(url_for('index') if current_user.is_authenticated else url_for('login'))
        finally:
            session.close()
    return render_template('register.html', form=form)

# Страница админа: просмотр заявок и управление ими 
@app.route('/admin/responders')
@login_required
@admin_required
def admin_responders():
    session = SessionLocal()
    try:
        rows = session.query(Responder).order_by(Responder.created_at.desc()).all()
    finally:
        session.close()
    return render_template('responders.html', responders=rows)

@app.route('/admin/responder/<int:rid>/action', methods=['POST'])
@login_required
@admin_required
def responder_action(rid):
    action = request.form.get('action')  
    session = SessionLocal()
    try:
        r = session.get(Responder, rid)
        if not r:
            flash('Заявка не найдена', 'danger')
            return redirect(url_for('admin_responders'))
        if action == 'approve':
            r.status = 'approved'
            r.handled_by = int(current_user.id)
            r.handled_at = datetime.utcnow()
            log_action(None, current_user.username, int(current_user.id), f'approve_responder:{r.id}', ip=request.remote_addr)
            flash('Заявка подтверждена', 'success')
        elif action == 'reject':
            r.status = 'rejected'
            r.handled_by = int(current_user.id)
            r.handled_at = datetime.utcnow()
            log_action(None, current_user.username, int(current_user.id), f'reject_responder:{r.id}', ip=request.remote_addr)
            flash('Заявка отклонена', 'info')
        session.commit()
    finally:
        session.close()
    return redirect(url_for('admin_responders'))

@app.route('/export/pdf')
@login_required
def export_pdf():
    # Экспорт всех неархивированных контактов в PDF
    session = SessionLocal()
    try:
        contacts = session.query(EmergencyContact).filter(EmergencyContact.archived == False).order_by(EmergencyContact.name).all()
    finally:
        session.close()

    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    margin = 20 * mm
    y = height - margin

    c.setFont("Helvetica-Bold", 14)
    c.drawString(margin, y, "Телефоны экстренных служб")
    y -= 12 * mm

    c.setFont("Helvetica", 10)
    line_h = 7 * mm

    for idx, ct in enumerate(contacts, start=1):
        text = f"{idx}. {ct.name} | {ct.type} | {ct.region} | {ct.phone}"
        c.drawString(margin, y, text)
        y -= line_h
        if y < margin + 40:
            c.showPage()
            y = height - margin
            c.setFont("Helvetica", 10)

    c.showPage()
    c.save()
    buffer.seek(0)

    return send_file(buffer, as_attachment=True, download_name="contacts.pdf", mimetype='application/pdf')


@app.route('/export/xlsx')
@login_required
def export_xlsx():
    session = SessionLocal()
    try:
        qry = session.query(EmergencyContact).filter(EmergencyContact.archived == False).order_by(EmergencyContact.name)
        contacts = qry.all()
    finally:
        session.close()

    # Подготовим DataFrame
    rows = []
    for c in contacts:
        rows.append({
            'id': c.id,
            'name': c.name,
            'type': c.type,
            'region': c.region,
            'phone': c.phone,
            'work_hours': c.work_hours or '',
            'note': c.note or '',
            'updated_at': c.updated_at
        })
    df = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Contacts')
    output.seek(0)

    return send_file(output, as_attachment=True, download_name='contacts.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')


if __name__ == '__main__':
    app.run(debug=True)
