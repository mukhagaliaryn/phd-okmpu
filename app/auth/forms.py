from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired


class LoginForm(FlaskForm):
    username = StringField('Логин', validators=[DataRequired(message='Логинді енгізіңіз')])
    password = PasswordField('Құпия сөз', validators=[DataRequired(message='Құпия сөзді енгізіңіз')])
    submit = SubmitField('Кіру')
