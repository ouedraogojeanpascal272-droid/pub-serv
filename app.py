# -*- coding: utf-8 -*-
import os
from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from config import Config
from models import db, User, Categorie, Service
from forms import LoginForm, RegistrationForm, ServiceForm
from datetime import datetime
import urllib.parse
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

app = Flask(__name__)
app.config.from_object(Config)

from flask_wtf.csrf import CSRFProtect, generate_csrf
csrf = CSRFProtect(app)

@app.context_processor
def inject_csrf_token():
    return dict(csrf_token=generate_csrf)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Veuillez vous connecter pour accéder à cette page.'

OWNER_WHATSAPP = '0503339270'

def send_admin_notification(service, user):
    subject = f"Nouveau service : {service.titre}"
    body = f"""
    Un nouveau service a été publié sur FreelancePro.

    Titre : {service.titre}
    Catégorie : {service.categorie.nom}
    Prix : {service.prix} €
    Auteur : {user.nom} ({user.email})
    Description : {service.description[:200]}...

    Lien : {url_for('service_detail', service_id=service.id, _external=True)}
    """
    msg = MIMEMultipart()
    msg['From'] = app.config['MAIL_USERNAME']
    msg['To'] = app.config['ADMIN_EMAIL']
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        server = smtplib.SMTP(app.config['MAIL_SERVER'], app.config['MAIL_PORT'])
        server.starttls()
        server.login(app.config['MAIL_USERNAME'], app.config['MAIL_PASSWORD'])
        server.send_message(msg)
        server.quit()
        print("Email de notification envoyé à l'admin.")
    except Exception as e:
        print(f"Erreur d'envoi email : {e}")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()
    if not Categorie.query.first():
        categories = ['Développement', 'Design', 'Rédaction', 'Marketing', 'Autre']
        for nom in categories:
            db.session.add(Categorie(nom=nom))
        db.session.commit()
    if not User.query.filter_by(email='ouedraogojeanpascal272@gmail.com').first():
        admin = User(nom='Administrateur', email='ouedraogojeanpascal272@gmail.com', is_admin=True)
        admin.set_password('Admin123!')
        db.session.add(admin)
        db.session.commit()
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    q = request.args.get('q', '').strip()
    cat_id = request.args.get('categorie', None, type=int)

    query = Service.query.order_by(Service.date_publication.desc())

    if q:
        query = query.filter(Service.titre.ilike(f'%{q}%') | Service.description.ilike(f'%{q}%'))
    if cat_id:
        query = query.filter_by(categorie_id=cat_id)

    services = query.paginate(page=page, per_page=10, error_out=False)
    categories = Categorie.query.all()

    return render_template('index.html', services=services, categories=categories, q=q, cat_id=cat_id)

@app.route('/service/<int:service_id>')
def service_detail(service_id):
    service = Service.query.get_or_404(service_id)
    return render_template('service_detail.html', service=service)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Cet email est déjà utilisé.', 'danger')
            return redirect(url_for('register'))
        user = User(nom=form.nom.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Compte créé avec succès ! Connectez-vous.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            flash('Connexion réussie.', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Email ou mot de passe incorrect.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Vous avez été déconnecté.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    user_services = Service.query.filter_by(user_id=current_user.id).order_by(Service.date_publication.desc()).all()
    return render_template('dashboard.html', services=user_services)

@app.route('/publish', methods=['GET', 'POST'])
@login_required
def publish():
    form = ServiceForm()
    form.categorie.choices = [(c.id, c.nom) for c in Categorie.query.order_by(Categorie.nom).all()]

    if form.validate_on_submit():
        service = Service(
            titre=form.titre.data,
            description=form.description.data,
            prix=form.prix.data,
            categorie_id=form.categorie.data,
            user_id=current_user.id,
            date_publication=datetime.utcnow()
        )
        if form.image.data:
            fichier = secure_filename(form.image.data.filename)
            nom_fichier = f"{datetime.utcnow().timestamp()}_{fichier}"
            chemin = os.path.join(app.config['UPLOAD_FOLDER'], nom_fichier)
            form.image.data.save(chemin)
            service.image = nom_fichier
        else:
            service.image = None

        if form.contact_whatsapp.data:
            service.whatsapp_number = form.whatsapp_number.data.strip()
        else:
            service.whatsapp_number = None

        db.session.add(service)
        db.session.commit()
        send_admin_notification(service, current_user)
        flash('Service publié avec succès !', 'success')
        return redirect(url_for('confirmation', service_id=service.id))

    return render_template('publish.html', form=form, editing=False)

@app.route('/service/<int:service_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_service(service_id):
    service = Service.query.get_or_404(service_id)
    if service.user_id != current_user.id:
        abort(403)

    form = ServiceForm()
    form.categorie.choices = [(c.id, c.nom) for c in Categorie.query.order_by(Categorie.nom).all()]

    if form.validate_on_submit():
        service.titre = form.titre.data
        service.description = form.description.data
        service.prix = form.prix.data
        service.categorie_id = form.categorie.data

        if form.image.data:
            fichier = secure_filename(form.image.data.filename)
            nom_fichier = f"{datetime.utcnow().timestamp()}_{fichier}"
            chemin = os.path.join(app.config['UPLOAD_FOLDER'], nom_fichier)
            form.image.data.save(chemin)
            service.image = nom_fichier

        if form.contact_whatsapp.data:
            service.whatsapp_number = form.whatsapp_number.data.strip()
        else:
            service.whatsapp_number = None

        db.session.commit()
        flash('Service modifié avec succès.', 'success')
        return redirect(url_for('dashboard'))

    if request.method == 'GET':
        form.titre.data = service.titre
        form.categorie.data = service.categorie_id
        form.description.data = service.description
        form.prix.data = service.prix
        if service.whatsapp_number:
            form.contact_whatsapp.data = True
            form.whatsapp_number.data = service.whatsapp_number
        else:
            form.contact_whatsapp.data = False

    return render_template('publish.html', form=form, editing=True, service=service)

@app.route('/service/<int:service_id>/delete', methods=['POST'])
@login_required
def delete_service(service_id):
    service = Service.query.get_or_404(service_id)
    if service.user_id != current_user.id:
        abort(403)
    db.session.delete(service)
    db.session.commit()
    flash('Service supprimé.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/confirmation/<int:service_id>')
@login_required
def confirmation(service_id):
    service = Service.query.get_or_404(service_id)
    if service.user_id != current_user.id:
        abort(403)

    base_url = request.url_root.rstrip('/')
    lien_service = url_for('service_detail', service_id=service.id, _external=True)
    description_courte = (service.description[:100] + '…') if len(service.description) > 100 else service.description
    message = (
        f"Nouveau service publié : {service.titre} – {service.categorie.nom} – {service.prix}€ "
        f"par {current_user.nom}. Description : {description_courte} Lien : {lien_service}"
    )
    whatsapp_url = f"https://wa.me/{OWNER_WHATSAPP}?text={urllib.parse.quote(message)}"

    return render_template('confirmation.html', service=service, whatsapp_url=whatsapp_url)

@app.route('/admin')
@login_required
def admin():
    if not current_user.is_admin:
        abort(403)
    services = Service.query.order_by(Service.date_publication.desc()).all()
    users = User.query.all()
    return render_template('admin.html', services=services, users=users)

@app.route('/admin/delete-service/<int:service_id>', methods=['POST'])
@login_required
def admin_delete_service(service_id):
    if not current_user.is_admin:
        abort(403)
    service = Service.query.get_or_404(service_id)
    db.session.delete(service)
    db.session.commit()
    flash('Service supprimé par l’administration.', 'warning')
    return redirect(url_for('admin'))

@app.route('/admin/delete-user/<int:user_id>', methods=['POST'])
@login_required
def admin_delete_user(user_id):
    if not current_user.is_admin:
        abort(403)
    user = User.query.get_or_404(user_id)
    if user.is_admin:
        flash('Impossible de supprimer le compte administrateur principal.', 'danger')
    else:
        db.session.delete(user)
        db.session.commit()
        flash('Utilisateur supprimé.', 'warning')
    return redirect(url_for('admin'))

@app.route('/admin/resend-whatsapp/<int:service_id>')
@login_required
def admin_resend_whatsapp(service_id):
    if not current_user.is_admin:
        abort(403)
    service = Service.query.get_or_404(service_id)
    base_url = request.url_root.rstrip('/')
    lien_service = url_for('service_detail', service_id=service.id, _external=True)
    description_courte = (service.description[:100] + '…') if len(service.description) > 100 else service.description
    message = (
        f"Rappel service : {service.titre} – {service.categorie.nom} – {service.prix}€ "
        f"par {service.auteur.nom}. Description : {description_courte} Lien : {lien_service}"
    )
    whatsapp_url = f"https://wa.me/{OWNER_WHATSAPP}?text={urllib.parse.quote(message)}"
    return redirect(whatsapp_url)

@app.errorhandler(404)
def not_found(error):
    return render_template('base.html', contenu=render_template('404.html')), 404

@app.errorhandler(403)
def forbidden(error):
    return render_template('base.html', contenu=render_template('403.html')), 403

if __name__ == '__main__':
    app.run(debug=True)
