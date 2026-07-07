import csv, io, os
from datetime import datetime, timedelta, date
from functools import wraps
from flask import Flask, jsonify, request, send_from_directory, session, Response
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR=os.path.abspath(os.path.dirname(__file__))
DB_PATH=os.path.join(BASE_DIR,'beinventoryspace.db')
def db_url(v):
    v=(v or '').strip()
    if not v:return 'sqlite:///'+DB_PATH
    if v.startswith('postgres://'):return v.replace('postgres://','postgresql+psycopg://',1)
    if v.startswith('postgresql://') and '+psycopg' not in v:return v.replace('postgresql://','postgresql+psycopg://',1)
    return v
app=Flask(__name__,static_folder=None)
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY','change-me-in-production'),SQLALCHEMY_DATABASE_URI=db_url(os.getenv('DATABASE_URL')),SQLALCHEMY_TRACK_MODIFICATIONS=False,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=os.getenv('SESSION_COOKIE_SECURE','false').lower()=='true',MAX_CONTENT_LENGTH=12*1024*1024)
db=SQLAlchemy(app)

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True);name=db.Column(db.String(120),nullable=False);phone=db.Column(db.String(50),default='');business=db.Column(db.String(150),nullable=False);email=db.Column(db.String(180),unique=True,nullable=False,index=True);password_hash=db.Column(db.String(255),nullable=False);secret_hash=db.Column(db.String(255),nullable=False);status=db.Column(db.String(20),default='pending',nullable=False);role=db.Column(db.String(20),default='user',nullable=False);profile_photo=db.Column(db.Text,default='');subscription_due=db.Column(db.Date,nullable=True);suspension_reason=db.Column(db.String(255),default='')
class UserSetting(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),unique=True,nullable=False,index=True);theme=db.Column(db.String(20),default='light');accent=db.Column(db.String(20),default='#174a7e');density=db.Column(db.String(20),default='comfortable');font_size=db.Column(db.String(20),default='normal');currency=db.Column(db.String(10),default='FC');start_page=db.Column(db.String(30),default='home')
class Product(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);name=db.Column(db.String(160),nullable=False);sku=db.Column(db.String(80),default='');category=db.Column(db.String(100),default='Général');unit=db.Column(db.String(40),default='Pièce');supplier=db.Column(db.String(150),default='');location=db.Column(db.String(120),default='');quantity=db.Column(db.Integer,default=0,nullable=False);minimum=db.Column(db.Integer,default=5,nullable=False);cost=db.Column(db.Float,default=0,nullable=False);price=db.Column(db.Float,default=0,nullable=False);description=db.Column(db.Text,default='')
class Sale(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);product_id=db.Column(db.Integer,db.ForeignKey('product.id'),nullable=False);product_name=db.Column(db.String(160),nullable=False);quantity=db.Column(db.Integer,nullable=False);price=db.Column(db.Float,nullable=False);cost=db.Column(db.Float,default=0);discount=db.Column(db.Float,default=0);customer=db.Column(db.String(160),default='Client comptoir');customer_phone=db.Column(db.String(60),default='');payment_method=db.Column(db.String(60),default='Caisse principale');currency=db.Column(db.String(15),default='FC');reference=db.Column(db.String(80),default='');notes=db.Column(db.Text,default='');date=db.Column(db.Date,nullable=False,index=True);due_date=db.Column(db.Date,nullable=True);status=db.Column(db.String(30),default='Payée');paid_amount=db.Column(db.Float,default=0);created_at=db.Column(db.DateTime,default=datetime.utcnow)
class Expense(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);category=db.Column(db.String(100),nullable=False);description=db.Column(db.String(255),nullable=False);amount=db.Column(db.Float,nullable=False);currency=db.Column(db.String(15),default='FC');supplier=db.Column(db.String(160),default='');payment_method=db.Column(db.String(80),default='Caisse principale');account_name=db.Column(db.String(100),default='Caisse principale');reference=db.Column(db.String(80),default='');receipt_number=db.Column(db.String(80),default='');receipt_image=db.Column(db.Text,default='');recorded_by=db.Column(db.String(120),default='');project=db.Column(db.String(150),default='');notes=db.Column(db.Text,default='');status=db.Column(db.String(40),default='Brouillon');paid_amount=db.Column(db.Float,default=0);recurrence=db.Column(db.String(20),default='Aucune');date=db.Column(db.Date,nullable=False,index=True);created_at=db.Column(db.DateTime,default=datetime.utcnow)
class ExpenseCategory(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);name=db.Column(db.String(100),nullable=False);__table_args__=(db.UniqueConstraint('user_id','name',name='uq_expense_category'),)
class CashAccount(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);name=db.Column(db.String(100),nullable=False);type=db.Column(db.String(40),default='Caisse');currency=db.Column(db.String(15),default='FC');balance=db.Column(db.Float,default=0);__table_args__=(db.UniqueConstraint('user_id','name',name='uq_cash_account'),)
class CashMovement(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);account_id=db.Column(db.Integer,db.ForeignKey('cash_account.id'),nullable=True);account_name=db.Column(db.String(100),default='');movement_type=db.Column(db.String(20),nullable=False);amount=db.Column(db.Float,nullable=False);currency=db.Column(db.String(15),default='FC');label=db.Column(db.String(255),nullable=False);reference=db.Column(db.String(80),default='');date=db.Column(db.Date,nullable=False,index=True);created_at=db.Column(db.DateTime,default=datetime.utcnow)
class Budget(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);period=db.Column(db.String(7),nullable=False,index=True);scope_type=db.Column(db.String(20),default='general');scope_name=db.Column(db.String(150),default='Général');amount=db.Column(db.Float,nullable=False);alert80=db.Column(db.Boolean,default=True);alert100=db.Column(db.Boolean,default=True);__table_args__=(db.UniqueConstraint('user_id','period','scope_type','scope_name',name='uq_budget_scope'),)
class Supplier(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);name=db.Column(db.String(160),nullable=False);phone=db.Column(db.String(60),default='');address=db.Column(db.String(255),default='');services=db.Column(db.String(255),default='');__table_args__=(db.UniqueConstraint('user_id','name',name='uq_supplier'),)
class StockMovement(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);product_id=db.Column(db.Integer,db.ForeignKey('product.id'),nullable=False,index=True);product_name=db.Column(db.String(160),nullable=False);movement_type=db.Column(db.String(20),nullable=False);quantity=db.Column(db.Integer,nullable=False);reason=db.Column(db.String(160),default='');reference=db.Column(db.String(80),default='');date=db.Column(db.Date,nullable=False,index=True);created_at=db.Column(db.DateTime,default=datetime.utcnow)
class Operation(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);type=db.Column(db.String(50),nullable=False);label=db.Column(db.String(255),nullable=False);amount=db.Column(db.Float,default=0,nullable=False);date=db.Column(db.Date,nullable=False);created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
class AuditLog(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);entity=db.Column(db.String(50),nullable=False);entity_id=db.Column(db.Integer,nullable=False);action=db.Column(db.String(40),nullable=False);details=db.Column(db.Text,default='');created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
class Promo(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);product_name=db.Column(db.String(160),nullable=False);message=db.Column(db.Text,nullable=False);image=db.Column(db.Text,default='');created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
class Reaction(db.Model):
    id=db.Column(db.Integer,primary_key=True);promo_id=db.Column(db.Integer,db.ForeignKey('promo.id',ondelete='CASCADE'),nullable=False,index=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);value=db.Column(db.Integer,nullable=False);__table_args__=(db.UniqueConstraint('promo_id','user_id',name='uq_reaction_promo_user'),)
class Comment(db.Model):
    id=db.Column(db.Integer,primary_key=True);promo_id=db.Column(db.Integer,db.ForeignKey('promo.id',ondelete='CASCADE'),nullable=False,index=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);body=db.Column(db.String(800),nullable=False);created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False)
class Story(db.Model):
    id=db.Column(db.Integer,primary_key=True);user_id=db.Column(db.Integer,db.ForeignKey('user.id'),nullable=False,index=True);image=db.Column(db.Text,nullable=False);caption=db.Column(db.String(300),default='');created_at=db.Column(db.DateTime,default=datetime.utcnow,nullable=False);expires_at=db.Column(db.DateTime,nullable=False,index=True)

def parse_date(v):return datetime.strptime(str(v),'%Y-%m-%d').date()
def f(v,default=0):
    try:return float(v)
    except:return default
def me():
    uid=session.get('user_id');return db.session.get(User,uid) if uid else None
def auth(fn):
    @wraps(fn)
    def w(*a,**k):
        u=me()
        if not u:return jsonify(error='Connexion requise'),401
        if u.status=='suspended':return jsonify(error='Compte suspendu. Veuillez régulariser votre paiement mensuel.'),403
        if u.status!='active':return jsonify(error='Compte non actif'),403
        return fn(*a,**k)
    return w
def admin(fn):
    @wraps(fn)
    def w(*a,**k):
        u=me()
        if not u or u.role!='admin' or u.status!='active':return jsonify(error='Accès administrateur requis'),403
        return fn(*a,**k)
    return w
def user_json(u):return {'id':u.id,'name':u.name,'business':u.business,'email':u.email,'phone':u.phone,'role':u.role,'status':u.status,'profilePhoto':u.profile_photo or '','subscriptionDue':u.subscription_due.isoformat() if u.subscription_due else '', 'suspensionReason':u.suspension_reason or ''}
def setting_json(s):return {'theme':s.theme,'accent':s.accent,'density':s.density,'fontSize':s.font_size,'currency':s.currency,'startPage':s.start_page}
def get_settings(uid):
    s=UserSetting.query.filter_by(user_id=uid).first()
    if not s:s=UserSetting(user_id=uid);db.session.add(s);db.session.commit()
    return s
DEFAULT_CATS=['Achat de marchandises','Transport','Carburant','Salaires','Loyer','Électricité et eau','Communication et internet','Fournitures de bureau','Entretien et réparation','Impôts et taxes','Publicité et marketing','Frais bancaires','Remboursement de dettes','Dépenses diverses']
DEFAULT_ACCOUNTS=[('Caisse principale','Caisse'),('Petite caisse','Caisse'),('Compte bancaire','Banque'),('Mobile money','Mobile'),('Carte bancaire','Carte'),('Crédit fournisseur','Crédit'),('Avance sur salaire','Avance')]
def seed_user_defaults(uid):
    if ExpenseCategory.query.filter_by(user_id=uid).count()==0:db.session.add_all([ExpenseCategory(user_id=uid,name=x) for x in DEFAULT_CATS])
    if CashAccount.query.filter_by(user_id=uid).count()==0:db.session.add_all([CashAccount(user_id=uid,name=n,type=t,currency='FC',balance=0) for n,t in DEFAULT_ACCOUNTS])
    db.session.commit()
def audit(uid,entity,eid,action,details=''):db.session.add(AuditLog(user_id=uid,entity=entity,entity_id=eid,action=action,details=details))

def migrate_sqlite():
    if not app.config['SQLALCHEMY_DATABASE_URI'].startswith('sqlite'):return
    adds={'user':{'profile_photo':"TEXT DEFAULT ''",'subscription_due':'DATE','suspension_reason':"VARCHAR(255) DEFAULT ''"},'sale':{'cost':'FLOAT DEFAULT 0','status':"VARCHAR(30) DEFAULT 'Payée'",'customer_phone':"VARCHAR(60) DEFAULT ''",'currency':"VARCHAR(15) DEFAULT 'FC'",'due_date':'DATE','paid_amount':'FLOAT DEFAULT 0','created_at':'DATETIME'},'expense':{'currency':"VARCHAR(15) DEFAULT 'FC'",'account_name':"VARCHAR(100) DEFAULT 'Caisse principale'",'receipt_image':"TEXT DEFAULT ''",'recorded_by':"VARCHAR(120) DEFAULT ''",'project':"VARCHAR(150) DEFAULT ''",'status':"VARCHAR(40) DEFAULT 'Brouillon'",'paid_amount':'FLOAT DEFAULT 0','recurrence':"VARCHAR(20) DEFAULT 'Aucune'"}}
    for table,cols in adds.items():
        existing=[r[1] for r in db.session.execute(text(f'PRAGMA table_info("{table}")')).all()]
        for c,typ in cols.items():
            if existing and c not in existing:db.session.execute(text(f'ALTER TABLE "{table}" ADD COLUMN {c} {typ}'))
    db.session.commit()
def seed_admin():
    email=os.getenv('ADMIN_EMAIL','admin@beinventoryspace.com').lower();pwd=os.getenv('ADMIN_PASSWORD','Admin12345!');u=User.query.filter_by(email=email).first()
    if not u:u=User(name=os.getenv('ADMIN_NAME','Administrateur Beinventoryspace'),business='Administration Beinventoryspace',email=email,password_hash=generate_password_hash(pwd),secret_hash=generate_password_hash(os.getenv('ADMIN_SECRET','admin').lower()),status='active',role='admin');db.session.add(u);db.session.commit()
    else:
        u.status='active';u.role='admin'
        if os.getenv('RESET_ADMIN_ON_START','false').lower()=='true':u.password_hash=generate_password_hash(pwd)
        db.session.commit()
    get_settings(u.id);seed_user_defaults(u.id)
with app.app_context():db.create_all();migrate_sqlite();seed_admin()

@app.errorhandler(Exception)
def err(e):
    if isinstance(e,HTTPException):return jsonify(error=e.description),e.code
    app.logger.exception('Erreur');db.session.rollback();return jsonify(error='Erreur interne du serveur'),500
@app.get('/health')
def health():return jsonify(status='ok',app='Beinventoryspace')
@app.get('/')
def index():return send_from_directory(BASE_DIR,'index.html')
@app.get('/<path:path>')
def files(path):
    if path.startswith('api/'):return jsonify(error='Route introuvable'),404
    return send_from_directory(BASE_DIR,path)

@app.post('/api/register')
def register():
    d=request.get_json() or {};email=str(d.get('email','')).lower().strip()
    if not email or User.query.filter_by(email=email).first():return jsonify(error='Adresse email déjà utilisée ou invalide'),400
    u=User(name=d.get('name','').strip(),business=d.get('business','').strip(),phone=d.get('phone','').strip(),email=email,password_hash=generate_password_hash(d.get('password','')),secret_hash=generate_password_hash(str(d.get('secret','')).lower()),status='pending',profile_photo=d.get('profilePhoto',''))
    db.session.add(u);db.session.commit();get_settings(u.id);seed_user_defaults(u.id);return jsonify(message='Compte créé. Il doit être validé par l’administrateur.')
@app.post('/api/login')
def login():
    d=request.get_json() or {};u=User.query.filter_by(email=str(d.get('email','')).lower().strip()).first()
    if not u or not check_password_hash(u.password_hash,d.get('password','')):return jsonify(error='Identifiants incorrects'),401
    if u.status=='pending':return jsonify(error='Compte en attente de validation'),403
    if u.status=='suspended':return jsonify(error='Compte suspendu pour paiement mensuel non réglé. Contactez l’administrateur.'),403
    if u.status!='active':return jsonify(error='Compte désactivé'),403
    session['user_id']=u.id;return jsonify(user=user_json(u),settings=setting_json(get_settings(u.id)))
@app.post('/api/logout')
def logout():session.clear();return jsonify(ok=True)
@app.get('/api/me')
@auth
def get_me():
    u=me();return jsonify(user=user_json(u),settings=setting_json(get_settings(u.id)))
@app.post('/api/forgot-password')
def forgot():
    d=request.get_json() or {};u=User.query.filter_by(email=str(d.get('email','')).lower().strip()).first()
    if not u or not check_password_hash(u.secret_hash,str(d.get('secret','')).lower()):return jsonify(error='Informations incorrectes'),400
    u.password_hash=generate_password_hash(d.get('password',''));db.session.commit();return jsonify(message='Mot de passe réinitialisé')
@app.patch('/api/profile')
@auth
def profile():
    u=me();d=request.get_json() or {};u.name=d.get('name',u.name).strip();u.business=d.get('business',u.business).strip();u.phone=d.get('phone',u.phone).strip();u.profile_photo=d.get('profilePhoto',u.profile_photo);db.session.commit();return jsonify(message='Profil enregistré',user=user_json(u))
@app.patch('/api/settings')
@auth
def settings_patch():
    s=get_settings(me().id);d=request.get_json() or {}
    for a,k in [('theme','theme'),('accent','accent'),('density','density'),('font_size','fontSize'),('currency','currency'),('start_page','startPage')]:setattr(s,a,d.get(k,getattr(s,a)))
    db.session.commit();return jsonify(settings=setting_json(s))

@app.get('/api/data')
@auth
def data():
    u=me();uid=u.id
    products=Product.query.filter_by(user_id=uid).order_by(Product.name).all();sales=Sale.query.filter_by(user_id=uid).order_by(Sale.date.desc(),Sale.id.desc()).all();expenses=Expense.query.filter_by(user_id=uid).order_by(Expense.date.desc(),Expense.id.desc()).all();moves=StockMovement.query.filter_by(user_id=uid).order_by(StockMovement.created_at.desc()).limit(200).all();ops=Operation.query.filter_by(user_id=uid).order_by(Operation.created_at.desc()).limit(100).all();accounts=CashAccount.query.filter_by(user_id=uid).order_by(CashAccount.name).all();cats=ExpenseCategory.query.filter_by(user_id=uid).order_by(ExpenseCategory.name).all();budgets=Budget.query.filter_by(user_id=uid).all();suppliers=Supplier.query.filter_by(user_id=uid).order_by(Supplier.name).all();logs=AuditLog.query.filter_by(user_id=uid).order_by(AuditLog.created_at.desc()).limit(100).all()
    return jsonify(products=[{'id':x.id,'name':x.name,'sku':x.sku,'category':x.category,'unit':x.unit,'supplier':x.supplier,'location':x.location,'quantity':x.quantity,'minimum':x.minimum,'cost':x.cost,'price':x.price,'description':x.description} for x in products],sales=[{'id':x.id,'productId':x.product_id,'productName':x.product_name,'quantity':x.quantity,'price':x.price,'cost':x.cost,'discount':x.discount,'customer':x.customer,'customerPhone':x.customer_phone,'paymentMethod':x.payment_method,'currency':x.currency,'reference':x.reference,'notes':x.notes,'date':x.date.isoformat(),'dueDate':x.due_date.isoformat() if x.due_date else '', 'status':x.status,'paidAmount':x.paid_amount,'total':max(0,x.quantity*x.price-x.discount)} for x in sales],expenses=[{'id':x.id,'category':x.category,'description':x.description,'amount':x.amount,'currency':x.currency,'supplier':x.supplier,'paymentMethod':x.payment_method,'accountName':x.account_name,'reference':x.reference,'receiptNumber':x.receipt_number,'receiptImage':x.receipt_image,'recordedBy':x.recorded_by,'project':x.project,'notes':x.notes,'status':x.status,'paidAmount':x.paid_amount,'recurrence':x.recurrence,'date':x.date.isoformat()} for x in expenses],movements=[{'id':x.id,'productId':x.product_id,'productName':x.product_name,'type':x.movement_type,'quantity':x.quantity,'reason':x.reason,'reference':x.reference,'date':x.date.isoformat()} for x in moves],operations=[{'type':x.type,'label':x.label,'amount':x.amount,'date':x.date.isoformat()} for x in ops],accounts=[{'id':x.id,'name':x.name,'type':x.type,'currency':x.currency,'balance':x.balance} for x in accounts],categories=[{'id':x.id,'name':x.name} for x in cats],budgets=[{'id':x.id,'period':x.period,'scopeType':x.scope_type,'scopeName':x.scope_name,'amount':x.amount} for x in budgets],suppliers=[{'id':x.id,'name':x.name,'phone':x.phone,'address':x.address,'services':x.services} for x in suppliers],auditLogs=[{'entity':x.entity,'entityId':x.entity_id,'action':x.action,'details':x.details,'createdAt':x.created_at.isoformat()} for x in logs])

@app.post('/api/products')
@auth
def product_add():
    d=request.get_json() or {};u=me();p=Product(user_id=u.id,name=d['name'],sku=d.get('sku',''),category=d.get('category','Général'),unit=d.get('unit','Pièce'),supplier=d.get('supplier',''),location=d.get('location',''),quantity=int(d.get('quantity',0)),minimum=int(d.get('minimum',5)),cost=f(d.get('cost')),price=f(d.get('price')),description=d.get('description',''));db.session.add(p);db.session.flush();audit(u.id,'product',p.id,'création',p.name);db.session.commit();return jsonify(ok=True)
@app.post('/api/stock-movements')
@auth
def stock_move():
    d=request.get_json() or {};u=me();p=Product.query.filter_by(id=int(d['productId']),user_id=u.id).first_or_404();q=int(d['quantity']);typ=d.get('type','entrée')
    if typ=='sortie' and p.quantity<q:return jsonify(error='Stock insuffisant'),400
    p.quantity+=q if typ=='entrée' else -q
    m=StockMovement(user_id=u.id,product_id=p.id,product_name=p.name,movement_type=typ,quantity=q,reason=d.get('reason',''),reference=d.get('reference',''),date=parse_date(d['date']))
    db.session.add(m);db.session.add(Operation(user_id=u.id,type='Stock',label=f'{typ.title()} {q} {p.unit} — {p.name}',amount=0,date=m.date));db.session.flush();audit(u.id,'stock_movement',m.id,'création',f'{typ} {q} {p.name}')
    purchase=f(d.get('purchaseAmount'))
    if typ=='entrée' and d.get('createExpense')=='yes' and purchase>0:
        acc=CashAccount.query.filter_by(user_id=u.id,name=d.get('accountName','Caisse principale')).first()
        if not acc:return jsonify(error='Compte ou caisse introuvable'),400
        if acc.balance<purchase and acc.type not in ('Crédit','Avance'):return jsonify(error=f'Solde insuffisant dans {acc.name}'),400
        acc.balance-=purchase
        e=Expense(user_id=u.id,category='Achat de marchandises',description=f'Achat stock : {p.name}',amount=purchase,currency=acc.currency,supplier=p.supplier,payment_method=acc.name,account_name=acc.name,reference=m.reference,recorded_by=u.name,status='Payée',paid_amount=purchase,date=m.date)
        db.session.add(e);db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='sortie',amount=purchase,currency=acc.currency,label=e.description,reference=e.reference,date=e.date));db.session.add(Operation(user_id=u.id,type='Dépense',label=e.description,amount=-purchase,date=e.date))
    db.session.commit();return jsonify(ok=True)
@app.delete('/api/products/<int:pid>')
@auth
def product_del(pid):
    u=me();p=Product.query.filter_by(id=pid,user_id=u.id).first_or_404()
    if Sale.query.filter_by(product_id=p.id).first() or StockMovement.query.filter_by(product_id=p.id).first():return jsonify(error='Produit déjà utilisé : archivez-le plutôt que le supprimer'),400
    db.session.delete(p);db.session.commit();return jsonify(ok=True)
@app.post('/api/sales')
@auth
def sale_add():
    d=request.get_json() or {};u=me()
    try:p=Product.query.filter_by(id=int(d.get('productId')),user_id=u.id).first_or_404();q=int(d.get('quantity',0))
    except (TypeError,ValueError):return jsonify(error='Produit et quantité obligatoires'),400
    if q<=0:return jsonify(error='La quantité doit être supérieure à zéro'),400
    price=f(d.get('unitPrice'),p.price);discount=max(0,f(d.get('discount')));total=max(0,q*price-discount);status=d.get('status','Payée');stock_committed=status not in ('Brouillon','Annulée')
    if stock_committed and p.quantity<q:return jsonify(error=f'Stock insuffisant : {p.quantity} {p.unit} disponible(s)'),400
    paid=total if status=='Payée' else min(total,max(0,f(d.get('paidAmount')))) if status=='Partiellement payée' else 0
    acc=None
    if paid>0:
        acc=CashAccount.query.filter_by(user_id=u.id,name=d.get('paymentMethod','')).first()
        if not acc:return jsonify(error='Sélectionnez un compte d’encaissement valide'),400
    ref=(d.get('reference') or '').strip() or f'VTE-{datetime.utcnow().strftime("%Y%m%d%H%M%S")}'
    if Sale.query.filter_by(user_id=u.id,reference=ref).first():return jsonify(error='Cette référence de vente existe déjà'),400
    s=Sale(user_id=u.id,product_id=p.id,product_name=p.name,quantity=q,price=price,cost=p.cost,discount=discount,customer=(d.get('customer') or 'Client comptoir').strip(),customer_phone=(d.get('customerPhone') or '').strip(),payment_method=d.get('paymentMethod','Caisse principale'),currency=d.get('currency','FC'),reference=ref,notes=d.get('notes',''),date=parse_date(d['date']),due_date=parse_date(d['dueDate']) if d.get('dueDate') else None,status=status,paid_amount=paid)
    db.session.add(s);db.session.flush()
    if stock_committed:
        p.quantity-=q;db.session.add(StockMovement(user_id=u.id,product_id=p.id,product_name=p.name,movement_type='sortie',quantity=q,reason='Vente',reference=s.reference,date=s.date))
    if paid>0:
        acc.balance+=paid;db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='entrée',amount=paid,currency=acc.currency,label=f'Encaissement vente {s.reference}',reference=s.reference,date=s.date))
    db.session.add(Operation(user_id=u.id,type='Vente',label=f'{q} × {p.name} — {s.customer}',amount=paid,date=s.date));audit(u.id,'sale',s.id,'création',f'total={total}; payé={paid}; statut={status}');db.session.commit();return jsonify(ok=True,id=s.id,reference=s.reference)

@app.patch('/api/sales/<int:sid>')
@auth
def sale_update(sid):
    u=me();s=Sale.query.filter_by(id=sid,user_id=u.id).first_or_404();d=request.get_json() or {};action=d.get('action');total=max(0,s.quantity*s.price-s.discount);old=s.status;p=Product.query.filter_by(id=s.product_id,user_id=u.id).first()
    if action=='confirm':
        if s.status!='Brouillon':return jsonify(error='Seule une vente en brouillon peut être confirmée'),400
        if not p or p.quantity<s.quantity:return jsonify(error='Stock insuffisant pour confirmer cette vente'),400
        p.quantity-=s.quantity;s.status='En attente';db.session.add(StockMovement(user_id=u.id,product_id=p.id,product_name=p.name,movement_type='sortie',quantity=s.quantity,reason='Confirmation vente',reference=s.reference,date=date.today()))
    elif action=='pay':
        if s.status in ('Annulée','Payée'):return jsonify(error='Cette vente ne peut plus être encaissée'),400
        amount=min(max(0,f(d.get('amount'))),total-s.paid_amount)
        if amount<=0:return jsonify(error='Montant d’encaissement invalide'),400
        acc=CashAccount.query.filter_by(user_id=u.id,name=d.get('accountName') or s.payment_method).first()
        if not acc:return jsonify(error='Compte d’encaissement introuvable'),400
        acc.balance+=amount;s.payment_method=acc.name;s.paid_amount+=amount;s.status='Payée' if s.paid_amount>=total-.001 else 'Partiellement payée';db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='entrée',amount=amount,currency=acc.currency,label=f'Encaissement vente {s.reference}',reference=s.reference,date=date.today()));db.session.add(Operation(user_id=u.id,type='Encaissement',label=f'Vente {s.reference} — {s.customer}',amount=amount,date=date.today()))
    elif action=='cancel':
        if s.status=='Annulée':return jsonify(error='Vente déjà annulée'),400
        if old!='Brouillon' and p:
            p.quantity+=s.quantity;db.session.add(StockMovement(user_id=u.id,product_id=p.id,product_name=p.name,movement_type='entrée',quantity=s.quantity,reason='Annulation vente',reference=s.reference,date=date.today()))
        if s.paid_amount>0:
            acc=CashAccount.query.filter_by(user_id=u.id,name=s.payment_method).first()
            if acc:
                acc.balance-=s.paid_amount;db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='sortie',amount=s.paid_amount,currency=acc.currency,label=f'Remboursement annulation {s.reference}',reference=s.reference,date=date.today()))
        s.status='Annulée'
    else:return jsonify(error='Action de vente inconnue'),400
    audit(u.id,'sale',s.id,action,f'{old} → {s.status}; payé={s.paid_amount}');db.session.commit();return jsonify(ok=True,status=s.status,paidAmount=s.paid_amount)

@app.post('/api/expenses')
@auth
def expense_add():
    d=request.get_json() or {};u=me();status=d.get('status','Brouillon');amount=f(d.get('amount'));paid=amount if status=='Payée' else min(amount,f(d.get('paidAmount')));e=Expense(user_id=u.id,category=d.get('category','Dépenses diverses'),description=d.get('description',''),amount=amount,currency=d.get('currency','FC'),supplier=d.get('supplier',''),payment_method=d.get('paymentMethod','Caisse principale'),account_name=d.get('accountName',d.get('paymentMethod','Caisse principale')),reference=d.get('reference',''),receipt_number=d.get('receiptNumber',''),receipt_image=d.get('receiptImage',''),recorded_by=d.get('recordedBy',u.name),project=d.get('project',''),notes=d.get('notes',''),status=status,paid_amount=paid,recurrence=d.get('recurrence','Aucune'),date=parse_date(d['date']));db.session.add(e);db.session.flush()
    if status in ('Payée','Partiellement payée') and paid>0:
        acc=CashAccount.query.filter_by(user_id=u.id,name=e.account_name).first()
        if not acc:return jsonify(error='Compte ou caisse introuvable'),400
        if acc.balance<paid and acc.type not in ('Crédit','Avance'):return jsonify(error=f'Solde insuffisant dans {acc.name}'),400
        acc.balance-=paid;db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='sortie',amount=paid,currency=e.currency,label=e.description,reference=e.reference,date=e.date))
    db.session.add(Operation(user_id=u.id,type='Dépense',label=e.description,amount=-paid,date=e.date));audit(u.id,'expense',e.id,'création',f'statut={status}; montant={amount}; payé={paid}');db.session.commit();return jsonify(ok=True)
@app.patch('/api/expenses/<int:eid>')
@auth
def expense_update(eid):
    u=me();e=Expense.query.filter_by(id=eid,user_id=u.id).first_or_404();d=request.get_json() or {};old=e.status
    if old in ('Payée','Annulée') and d.get('action')!='cancel':return jsonify(error='Une dépense payée ou annulée ne peut pas être modifiée directement'),400
    if d.get('action')=='approve':e.status='Approuvée'
    elif d.get('action')=='refuse':e.status='Refusée'
    elif d.get('action')=='cancel':e.status='Annulée'
    elif d.get('action')=='pay':
        amount=f(d.get('paidAmount'),e.amount-e.paid_amount);acc=CashAccount.query.filter_by(user_id=u.id,name=e.account_name).first_or_404();amount=min(amount,e.amount-e.paid_amount)
        if acc.balance<amount and acc.type not in ('Crédit','Avance'):return jsonify(error='Solde insuffisant'),400
        acc.balance-=amount;e.paid_amount+=amount;e.status='Payée' if e.paid_amount>=e.amount else 'Partiellement payée';db.session.add(CashMovement(user_id=u.id,account_id=acc.id,account_name=acc.name,movement_type='sortie',amount=amount,currency=e.currency,label=e.description,reference=e.reference,date=date.today()))
    audit(u.id,'expense',e.id,'modification',f'{old} → {e.status}');db.session.commit();return jsonify(ok=True,status=e.status)
@app.post('/api/expense-categories')
@auth
def cat_add():
    d=request.get_json() or {};name=d.get('name','').strip();
    if not name:return jsonify(error='Nom obligatoire'),400
    db.session.add(ExpenseCategory(user_id=me().id,name=name));db.session.commit();return jsonify(ok=True)
@app.patch('/api/expense-categories/<int:cid>')
@auth
def cat_edit(cid):
    c=ExpenseCategory.query.filter_by(id=cid,user_id=me().id).first_or_404();c.name=(request.get_json() or {}).get('name',c.name).strip();db.session.commit();return jsonify(ok=True)
@app.delete('/api/expense-categories/<int:cid>')
@auth
def cat_delete(cid):
    c=ExpenseCategory.query.filter_by(id=cid,user_id=me().id).first_or_404()
    if Expense.query.filter_by(user_id=me().id,category=c.name).first():return jsonify(error='Catégorie déjà utilisée'),400
    db.session.delete(c);db.session.commit();return jsonify(ok=True)
@app.post('/api/accounts')
@auth
def account_add():
    d=request.get_json() or {};a=CashAccount(user_id=me().id,name=d['name'],type=d.get('type','Caisse'),currency=d.get('currency','FC'),balance=f(d.get('balance')));db.session.add(a);db.session.commit();return jsonify(ok=True)
@app.patch('/api/accounts/<int:aid>')
@auth
def account_adjust(aid):
    u=me()
    a=CashAccount.query.filter_by(id=aid,user_id=u.id).first_or_404()
    d=request.get_json() or {}
    amount=f(d.get('amount'))
    typ=d.get('type','entrée')
    a.balance = a.balance + amount if typ=='entrée' else a.balance - amount
    db.session.add(CashMovement(user_id=u.id,account_id=a.id,account_name=a.name,movement_type=typ,amount=amount,currency=a.currency,label=d.get('label','Ajustement de caisse'),reference=d.get('reference',''),date=parse_date(d.get('date',date.today().isoformat()))))
    db.session.commit()
    return jsonify(ok=True)
@app.post('/api/budgets')
@auth
def budget_save():
    d=request.get_json() or {};u=me();period=d.get('period') or date.today().strftime('%Y-%m');st=d.get('scopeType','general');sn=d.get('scopeName','Général');b=Budget.query.filter_by(user_id=u.id,period=period,scope_type=st,scope_name=sn).first()
    if not b:b=Budget(user_id=u.id,period=period,scope_type=st,scope_name=sn,amount=f(d.get('amount')));db.session.add(b)
    else:b.amount=f(d.get('amount'))
    db.session.commit();return jsonify(ok=True)
@app.delete('/api/budgets/<int:bid>')
@auth
def budget_delete(bid):
    b=Budget.query.filter_by(id=bid,user_id=me().id).first_or_404()
    db.session.delete(b)
    db.session.commit()
    return jsonify(ok=True)

@app.post('/api/suppliers')
@auth
def supplier_add():
    d=request.get_json() or {};s=Supplier(user_id=me().id,name=d['name'],phone=d.get('phone',''),address=d.get('address',''),services=d.get('services',''));db.session.add(s);db.session.commit();return jsonify(ok=True)

@app.get('/api/social')
@auth
def social():
    u=me();now=datetime.utcnow();Story.query.filter(Story.expires_at<=now).delete();db.session.commit();promos=Promo.query.order_by(Promo.created_at.desc()).all();stories=Story.query.filter(Story.expires_at>now).order_by(Story.created_at.desc()).all()
    def au(uid):x=db.session.get(User,uid);return user_json(x)
    return jsonify(promos=[{'id':p.id,'productName':p.product_name,'message':p.message,'image':p.image,'createdAt':p.created_at.isoformat(),'author':au(p.user_id),'likes':Reaction.query.filter_by(promo_id=p.id,value=1).count(),'dislikes':Reaction.query.filter_by(promo_id=p.id,value=-1).count(),'myReaction':(Reaction.query.filter_by(promo_id=p.id,user_id=u.id).first().value if Reaction.query.filter_by(promo_id=p.id,user_id=u.id).first() else 0),'comments':[{'id':c.id,'body':c.body,'createdAt':c.created_at.isoformat(),'author':au(c.user_id)} for c in Comment.query.filter_by(promo_id=p.id).order_by(Comment.created_at).all()]} for p in promos],stories=[{'id':s.id,'image':s.image,'caption':s.caption,'createdAt':s.created_at.isoformat(),'expiresAt':s.expires_at.isoformat(),'author':au(s.user_id)} for s in stories])
@app.post('/api/promos')
@auth
def promo_add():
    d=request.get_json() or {};db.session.add(Promo(user_id=me().id,product_name=d['productName'],message=d['message'],image=d.get('image','')));db.session.commit();return jsonify(ok=True)
@app.post('/api/stories')
@auth
def story_add():
    d=request.get_json() or {};db.session.add(Story(user_id=me().id,image=d['image'],caption=d.get('caption',''),expires_at=datetime.utcnow()+timedelta(hours=24)));db.session.commit();return jsonify(ok=True)
@app.post('/api/promos/<int:pid>/reaction')
@auth
def react(pid):
    u=me();v=int((request.get_json() or {}).get('value',1));r=Reaction.query.filter_by(promo_id=pid,user_id=u.id).first()
    if r and r.value==v:db.session.delete(r)
    elif r:r.value=v
    else:db.session.add(Reaction(promo_id=pid,user_id=u.id,value=v))
    db.session.commit();return jsonify(ok=True)
@app.post('/api/promos/<int:pid>/comments')
@auth
def comment(pid):
    body=(request.get_json() or {}).get('body','').strip();
    if not body:return jsonify(error='Commentaire vide'),400
    db.session.add(Comment(promo_id=pid,user_id=me().id,body=body));db.session.commit();return jsonify(ok=True)

@app.get('/api/admin/users')
@admin
def admin_users():return jsonify(users=[user_json(x) for x in User.query.order_by(User.id.desc()).all() if x.role!='admin'])
@app.get('/api/admin/pending')
@admin
def pending():return jsonify(users=[user_json(x) for x in User.query.filter_by(status='pending').all()])
@app.post('/api/admin/users/<int:uid>/approve')
@admin
def approve(uid):
    u=db.session.get(User,uid);u.status='active';u.subscription_due=date.today()+timedelta(days=30);u.suspension_reason='';db.session.commit();return jsonify(ok=True)
@app.post('/api/admin/users/<int:uid>/suspend')
@admin
def suspend(uid):
    u=db.session.get(User,uid);d=request.get_json() or {};u.status='suspended';u.suspension_reason=d.get('reason','Paiement mensuel non réglé');db.session.commit();return jsonify(ok=True)
@app.post('/api/admin/users/<int:uid>/activate')
@admin
def activate(uid):
    u=db.session.get(User,uid);d=request.get_json() or {};u.status='active';u.subscription_due=parse_date(d.get('subscriptionDue',(date.today()+timedelta(days=30)).isoformat()));u.suspension_reason='';db.session.commit();return jsonify(ok=True)

@app.get('/api/export/expenses.csv')
@auth
def export_expenses():
    rows=Expense.query.filter_by(user_id=me().id).order_by(Expense.date.desc()).all();out=io.StringIO();w=csv.writer(out);w.writerow(['Date','Référence','Catégorie','Description','Fournisseur','Projet','Compte','Statut','Montant','Payé','Devise']);[w.writerow([x.date,x.reference,x.category,x.description,x.supplier,x.project,x.account_name,x.status,x.amount,x.paid_amount,x.currency]) for x in rows];return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=depenses.csv'})

if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.getenv('PORT','5000')),debug=False)
