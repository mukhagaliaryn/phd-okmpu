from flask_wtf import FlaskForm
from wtforms import SelectField, SelectMultipleField, SubmitField, TextAreaField, StringField
from wtforms.validators import DataRequired, Length, Optional
from wtforms.widgets import ListWidget, CheckboxInput


class MultiCheckboxField(SelectMultipleField):
    widget = ListWidget(prefix_label=False)
    option_widget = CheckboxInput()


class CandidateForm(FlaskForm):
    fio = StringField('Докторанттың аты-жөні',
                      validators=[DataRequired(message='Міндетті өріс'),
                                  Length(max=300)])

    program = SelectField('Білім беру бағдарламасы',
                          validators=[DataRequired(message='Бағдарламаны таңдаңыз')],
                          choices=[])

    topic_kz = TextAreaField('Диссертация тақырыбы (қазақша)',
                             validators=[Optional(), Length(max=1000)])
    topic_ru = TextAreaField('Диссертация тақырыбы (орысша)',
                             validators=[Optional(), Length(max=1000)])
    topic_en = TextAreaField('Dissertation topic (English)',
                             validators=[Optional(), Length(max=1000)])

    supervisor_ids = MultiCheckboxField('Ғылыми жетекшілер',
                                        choices=[], coerce=int,
                                        validators=[Optional()])

    order_number = StringField('Бұйрық нөмірі',
                               validators=[Optional(), Length(max=150)],
                               description='Мысалы: № 145-П')
    order_date = StringField('Бұйрық күні',
                             validators=[Optional(), Length(max=50)],
                             description='Мысалы: 01.09.2023')

    submit = SubmitField('Сақтау')
