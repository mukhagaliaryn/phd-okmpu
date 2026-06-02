from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, BooleanField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, EqualTo


class UserCreateForm(FlaskForm):
    username = StringField('Логин', validators=[DataRequired(), Length(min=3, max=64)])
    full_name = StringField('Аты-жөні', validators=[DataRequired(), Length(max=200)])
    role = SelectField('Рөлі', choices=[('operator', 'Оператор'), ('admin', 'Әкімші')])
    password = PasswordField('Құпия сөз', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Құпия сөзді қайталаңыз',
                              validators=[DataRequired(), EqualTo('password', message='Құпия сөздер сәйкес келмейді')])
    submit = SubmitField('Жасау')


class UserEditForm(FlaskForm):
    full_name = StringField('Аты-жөні', validators=[DataRequired(), Length(max=200)])
    role = SelectField('Рөлі', choices=[('operator', 'Оператор'), ('admin', 'Әкімші')])
    is_active = BooleanField('Белсенді')
    submit = SubmitField('Сақтау')


class ProgramForm(FlaskForm):
    code = StringField('Бағдарлама шифры',
                       validators=[DataRequired(message='Міндетті өріс'),
                                   Length(max=50)],
                       description='Мысалы: 8D01503')
    title = StringField('Бағдарлама атауы',
                        validators=[DataRequired(message='Міндетті өріс'),
                                    Length(max=300)],
                        description='Мысалы: Информатика')
    is_active = BooleanField('Белсенді (тізімде көрсетіледі)', default=True)
    submit = SubmitField('Сақтау')


class SupervisorForm(FlaskForm):
    full_name = StringField('Жетекшінің аты-жөні',
                            validators=[DataRequired(), Length(max=300)])
    degree = StringField('Ғылыми дәреже / атақ',
                         validators=[Optional(), Length(max=200)],
                         description='Мысалы: д.т.н., проф.')
    orcid = StringField('ORCID',
                        validators=[Optional(), Length(max=200)],
                        description='https://orcid.org/0000-0000-0000-0000')
    scopus = StringField('Scopus Author ID / URL',
                         validators=[Optional(), Length(max=200)])
    wos = StringField('Web of Science ResearcherID / URL',
                      validators=[Optional(), Length(max=200)])
    scholar = StringField('Google Scholar URL',
                          validators=[Optional(), Length(max=200)])
    is_active = BooleanField('Белсенді (тізімде көрсетіледі)', default=True)
    submit = SubmitField('Сақтау')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('Жаңа құпия сөз', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Құпия сөзді қайталаңыз',
                              validators=[DataRequired(), EqualTo('password', message='Құпия сөздер сәйкес келмейді')])
    submit = SubmitField('Құпия сөзді өзгерту')
