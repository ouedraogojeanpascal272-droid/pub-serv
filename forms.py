from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, BooleanField, TextAreaField, SelectField, FloatField
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, NumberRange, ValidationError

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Mot de passe', validators=[DataRequired()])
    remember = BooleanField('Se souvenir de moi')
    submit = SubmitField('Se connecter')

class RegistrationForm(FlaskForm):
    nom = StringField('Nom complet', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Mot de passe', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirmer le mot de passe', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField("S'inscrire")

class ServiceForm(FlaskForm):
    titre = StringField('Titre du service', validators=[DataRequired(), Length(max=150)])
    categorie = SelectField('Catégorie', coerce=int, validators=[DataRequired()])
    description = TextAreaField('Description détaillée', validators=[DataRequired()])
    prix = FloatField('Prix (€)', validators=[DataRequired(), NumberRange(min=0, message="Le prix doit être positif")])
    image = FileField('Image illustrative (optionnelle)', validators=[FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images uniquement !')])
    contact_whatsapp = BooleanField('Je souhaite être contacté par WhatsApp')
    whatsapp_number = StringField('Numéro WhatsApp', validators=[Optional(), Length(max=20)])
    submit = SubmitField('Publier')

    def validate_whatsapp_number(self, field):
        if self.contact_whatsapp.data and not field.data:
            raise ValidationError('Veuillez entrer votre numéro WhatsApp si vous souhaitez être contacté ainsi.')
