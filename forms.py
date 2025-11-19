from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, TextAreaField, PasswordField, BooleanField
from wtforms.validators import DataRequired, Length, Regexp, Optional
from wtforms import StringField, SelectField, TextAreaField, PasswordField, BooleanField, EmailField
from wtforms.validators import DataRequired, Length, Regexp, Optional, EqualTo
PHONE_RE = r'^\+?\d[\d\-\s\(\)]{4,}$'  

class LoginForm(FlaskForm):
    username = StringField('Логин', validators=[DataRequired()])
    password = PasswordField('Пароль', validators=[DataRequired()])

class ContactForm(FlaskForm):
    name = StringField('Название службы', validators=[DataRequired(), Length(max=200)])
    type = SelectField('Тип службы', choices=[
        ('fire', 'Пожарная'), ('medical', 'Скорая помощь'),
        ('police', 'Полиция'), ('mchs', 'МЧС'), ('other', 'Другое')
    ], validators=[DataRequired()])
    region = StringField('Регион', validators=[DataRequired(), Length(max=100)])
    phone = StringField('Телефон', validators=[DataRequired(), Regexp(PHONE_RE, message='Неверный формат телефона')])
    work_hours = StringField('Время работы', validators=[Optional(), Length(max=200)])
    note = TextAreaField('Примечание', validators=[Optional(), Length(max=1000)])
    archived = BooleanField('В архиве')


class UserForm(FlaskForm):
    username = StringField('Логин', validators=[DataRequired(), Length(min=3, max=64)])
    password = PasswordField('Пароль', validators=[Optional(), Length(min=4)])
    password2 = PasswordField('Повтор пароля', validators=[Optional(), EqualTo('password', message='Пароли должны совпадать')])
    role = SelectField('Роль', choices=[('user','Пользователь'),('admin','Админ')], validators=[DataRequired()])
    full_name = StringField('ФИО', validators=[Optional(), Length(max=200)])
    position = StringField('Должность', validators=[Optional(), Length(max=200)])
    comment = TextAreaField('Комментарий', validators=[Optional(), Length(max=1000)])
    identifier = StringField('Идентификатор', validators=[Optional(), Length(max=120)])
    can_edit = BooleanField('Разрешить редактирование контактов')

class ResponderForm(FlaskForm):
    fullname = StringField('ФИО', validators=[DataRequired(), Length(max=200)])
    organization = StringField('Организация', validators=[Optional(), Length(max=200)])
    phone = StringField('Телефон', validators=[DataRequired(), Regexp(PHONE_RE, message='Неверный формат телефона')])
    email = EmailField('Email', validators=[Optional(), Length(max=120)])
    region = StringField('Регион', validators=[Optional(), Length(max=100)])
    comment = TextAreaField('Комментарий', validators=[Optional(), Length(max=1000)])