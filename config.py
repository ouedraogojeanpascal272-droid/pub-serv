import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'une-cle-secrete-tres-longue-et-aleatoire'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///' + os.path.join(basedir, 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(basedir, 'static', 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    # ---- AJOUTS EMAIL ----
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = 'ouedraogojeanpascal272@gmail.com'          # ← ton adresse Gmail qui enverra
    MAIL_PASSWORD = 'bkab eyet xrmv aemc'         # ← mot de passe d'application Google
    ADMIN_EMAIL = 'ouedraogojeanpascal272@gmail.com' # ← ton adresse de réception