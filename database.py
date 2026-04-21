
import sqlite3
import hashlib
from datetime import datetime

DB_PATH = "mediplus.db"

# ========== HELPER FUNCTION (Not OOP, but needed) ==========
def hash_password(password):
    """Utility function - kept separate as it's stateless"""
    return hashlib.sha256(password.encode()).hexdigest()


# ========== BASE CLASS - INHERITANCE STARTS HERE ==========
class BaseRepository:
    """
    PARENT CLASS - All database repositories INHERIT from this class.
    Contains common database operations that child classes will inherit.
    """
    
    def __init__(self):
        """ENCAPSULATION: Private attribute _connection"""
        self._connection = None
    
    def _get_connection(self):
        """
        ENCAPSULATION: Private method - only accessible within class and child classes.
        Child classes INHERIT this method automatically.
        """
        if not self._connection:
            self._connection = sqlite3.connect(DB_PATH)
            self._connection.row_factory = sqlite3.Row
        return self._connection
    
    def _execute(self, sql, params=None):
        """
        ENCAPSULATION: Private method - handles all SQL execution.
        ABSTRACTION: Child classes don't need to know about connection management.
        """
        conn = self._get_connection()
        if params:
            return conn.execute(sql, params)
        return conn.execute(sql)
    
    def _commit(self):
        """ENCAPSULATION: Private method - commits transactions"""
        if self._connection:
            self._connection.commit()
    
    def _close(self):
        """ENCAPSULATION: Private method - closes connection"""
        if self._connection:
            self._connection.close()
            self._connection = None
    
    def __enter__(self):
        """Context manager support - allows 'with' statement"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Auto-close connection when exiting context"""
        self._close()
    
    # ========== POLYMORPHISM METHODS (Overridden by child classes) ==========
    def get_all(self):
        """POLYMORPHISM: Each child class implements this differently"""
        raise NotImplementedError("Child class must implement get_all()")
    
    def get_by_id(self, id):
        """POLYMORPHISM: Each child class implements this differently"""
        raise NotImplementedError("Child class must implement get_by_id()")
    
    def save(self, data):
        """POLYMORPHISM: Each child class implements this differently"""
        raise NotImplementedError("Child class must implement save()")
    
    def delete(self, id):
        """POLYMORPHISM: Each child class implements this differently"""
        raise NotImplementedError("Child class must implement delete()")


# ========== USER REPOSITORY - INHERITS FROM BaseRepository ==========
class UserRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all user-related database operations.
    """
    
    def nid_exists(self, nid):
        """Check if NID already exists in database"""
        row = self._execute("SELECT id FROM users WHERE nid=?", (nid,)).fetchone()
        return row is not None
    
    def user_id_exists(self, user_id):
        """Check if User ID already exists"""
        row = self._execute("SELECT id FROM users WHERE user_id=?", (user_id,)).fetchone()
        return row is not None
    
    def register(self, data):
        """Register a new user (patient, doctor, or intern)"""
        try:
            self._execute('''INSERT INTO users
                (user_type,name,gender,birth_date,weight,age,nid,degree,
                 specialization,institution,joined_date,user_id,password,approved)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
                (data['user_type'], data['name'], data.get('gender'), 
                 data.get('birth_date'), data.get('weight'), data.get('age'), 
                 data['nid'], data.get('degree'), data.get('specialization'),
                 data.get('institution'), data.get('joined_date'), data['user_id'],
                 hash_password(data['password']), 1 if data['user_type'] == 'patient' else 0))
            self._commit()
            return True, "Account created successfully!"
        except sqlite3.IntegrityError as e:
            return False, str(e)
    
    def login(self, user_id, password, user_type):
        """Authenticate user login"""
        row = self._execute(
            "SELECT * FROM users WHERE user_id=? AND password=? AND user_type=?",
            (user_id, hash_password(password), user_type)
        ).fetchone()
        return dict(row) if row else None
    
    def login_admin(self, username, password):
        """Special admin login (hardcoded for now)"""
        ADMINS = {
            "Raju": "242014131",
            "Tamid": "242014085",
            "Durjoy": "242014211"
        }
        if username in ADMINS and ADMINS[username] == password:
            return {"user_id": username, "name": username, "user_type": "admin", "approved": 1}
        return None
    
    def get_approved_doctors(self):
        """Get all approved doctors and interns"""
        rows = self._execute(
            "SELECT * FROM users WHERE user_type IN ('doctor','intern') AND approved=1"
        ).fetchall()
        return [dict(r) for r in rows]
    
    def get_all_doctors_interns(self):
        """Get all doctors and interns (including pending)"""
        rows = self._execute(
            "SELECT * FROM users WHERE user_type IN ('doctor','intern')"
        ).fetchall()
        return [dict(r) for r in rows]
    
    def approve_user(self, user_id):
        """Approve a doctor/intern account"""
        self._execute("UPDATE users SET approved=1 WHERE user_id=?", (user_id,))
        self._commit()
    
    def reject_user(self, user_id):
        """Reject and delete a doctor/intern account"""
        self._execute("DELETE FROM users WHERE user_id=?", (user_id,))
        self._commit()
    
    def get_by_id(self, user_id):
        """POLYMORPHISM: Get user by ID"""
        row = self._execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None
    
    def update_fee(self, user_id, fee):
        """Update doctor's consultation fee"""
        self._execute("UPDATE users SET fee=? WHERE user_id=?", (fee, user_id))
        self._commit()
    
    def get_all(self):
        """POLYMORPHISM: Get all non-admin users"""
        rows = self._execute("SELECT * FROM users WHERE user_type != 'admin' ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]
    
    def delete(self, user_id):
        """POLYMORPHISM: Delete a user"""
        self._execute("DELETE FROM users WHERE user_id=?", (user_id,))
        self._commit()
    
    def get_by_type(self, user_type):
        """Get users filtered by type"""
        query_type = "intern" if user_type.lower() == "intern doctor" else user_type.lower()
        rows = self._execute(
            "SELECT * FROM users WHERE user_type = ? AND user_type != 'admin' ORDER BY created_at DESC",
            (query_type,)
        ).fetchall()
        return [dict(r) for r in rows]


# ========== MEDICINE REPOSITORY - INHERITS FROM BaseRepository ==========
class MedicineRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all medicine-related database operations.
    """
    
    def get_all(self):
        """POLYMORPHISM: Get all medicines"""
        rows = self._execute("SELECT * FROM medicines ORDER BY name").fetchall()
        return [dict(r) for r in rows]
    
    def get_by_id(self, med_id):
        """POLYMORPHISM: Get medicine by ID"""
        row = self._execute("SELECT * FROM medicines WHERE id=?", (med_id,)).fetchone()
        return dict(row) if row else None
    
    def save(self, medicine_data):
        """POLYMORPHISM: Add or update medicine"""
        name = medicine_data.get('name')
        quantity = medicine_data.get('quantity', 0)
        price = medicine_data.get('price', 0)
        
        try:
            self._execute("INSERT INTO medicines (name,quantity,price) VALUES (?,?,?)", 
                         (name, quantity, price))
            self._commit()
            return True
        except sqlite3.IntegrityError:
            # Medicine exists - update quantity and price
            self._execute("UPDATE medicines SET quantity=quantity+?, price=? WHERE name=?", 
                         (quantity, price, name))
            self._commit()
            return True
    
    def update(self, med_id, name, quantity, price):
        """Update medicine details"""
        self._execute("UPDATE medicines SET name=?,quantity=?,price=? WHERE id=?", 
                     (name, quantity, price, med_id))
        self._commit()
    
    def delete(self, med_id):
        """POLYMORPHISM: Delete a medicine"""
        self._execute("DELETE FROM medicines WHERE id=?", (med_id,))
        self._commit()
    
    def order(self, patient_id, medicine_name, quantity):
        """Place an order for medicine"""
        med = self._execute(
            "SELECT * FROM medicines WHERE name=? AND quantity>=?", 
            (medicine_name, quantity)
        ).fetchone()
        
        if not med:
            return False, "Medicine not available or insufficient stock"
        
        total = med['price'] * quantity
        self._execute(
            "INSERT INTO medicine_orders (patient_id,medicine_name,quantity,unit_price,total_cost,status) VALUES (?,?,?,?,?,?)",
            (patient_id, medicine_name, quantity, med['price'], total, 'ordered')
        )
        self._execute("UPDATE medicines SET quantity=quantity-? WHERE name=?", (quantity, medicine_name))
        self._commit()
        return True, f"Order placed! Total: ৳{total:.2f}"
    
    def get_all_orders(self):
        """Get all medicine orders with patient names"""
        rows = self._execute(
            '''SELECT mo.*, u.name as patient_name FROM medicine_orders mo
               JOIN users u ON mo.patient_id=u.user_id ORDER BY mo.created_at DESC'''
        ).fetchall()
        return [dict(r) for r in rows]


# ========== APPOINTMENT REPOSITORY - INHERITS FROM BaseRepository ==========
class AppointmentRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all appointment-related database operations.
    """
    
    def book(self, patient_id, doctor_id, problem):
        """Book a new appointment"""
        # Get waiting number
        count = self._execute(
            "SELECT COUNT(*) as c FROM appointments WHERE doctor_id=? AND status='waiting'",
            (doctor_id,)
        ).fetchone()['c']
        waiting_num = count + 1
        
        # Create appointment
        self._execute(
            "INSERT INTO appointments (patient_id,doctor_id,problem,status,waiting_number) VALUES (?,?,?,?,?)",
            (patient_id, doctor_id, problem, 'waiting', waiting_num)
        )
        
        # Create payment record
        doctor = self._execute("SELECT fee FROM users WHERE user_id=?", (doctor_id,)).fetchone()
        fee = doctor['fee'] if doctor else 500
        self._execute(
            "INSERT INTO payments (patient_id,doctor_id,amount,status) VALUES (?,?,?,?)",
            (patient_id, doctor_id, fee, 'pending')
        )
        
        self._commit()
        return waiting_num
    
    def get_patient_appointments(self, patient_id):
        """Get all appointments for a patient"""
        rows = self._execute(
            "SELECT a.*, u.name as doctor_name FROM appointments a JOIN users u ON a.doctor_id=u.user_id WHERE a.patient_id=?",
            (patient_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    
    def get_doctor_patients(self, doctor_id):
        """Get all waiting patients for a doctor"""
        rows = self._execute(
            '''SELECT a.*, u.name as patient_name, u.age, u.weight, u.gender
               FROM appointments a JOIN users u ON a.patient_id=u.user_id
               WHERE a.doctor_id=? AND a.status='waiting' ORDER BY a.waiting_number''',
            (doctor_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    
    def update_status(self, appt_id, status):
        """Update appointment status"""
        self._execute("UPDATE appointments SET status=? WHERE id=?", (status, appt_id))
        self._commit()
    
    def cancel(self, appt_id):
        """Cancel an appointment"""
        self._execute("DELETE FROM appointments WHERE id=?", (appt_id,))
        self._commit()


# ========== PRESCRIPTION REPOSITORY - INHERITS FROM BaseRepository ==========
class PrescriptionRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all prescription-related database operations.
    """
    
    def save(self, doctor_id, patient_id, appt_id, medicines, notes):
        """POLYMORPHISM: Save a prescription"""
        try:
            self._execute(
                "INSERT INTO prescriptions (doctor_id, patient_id, appointment_id, medicines, notes) VALUES (?, ?, ?, ?, ?)",
                (doctor_id, patient_id, appt_id, medicines, notes)
            )
            # Update appointment status
            self._execute("UPDATE appointments SET status='prescribed' WHERE id=?", (appt_id,))
            self._commit()
            return True
        except Exception as e:
            print(f"Error saving prescription: {e}")
            return False
    
    def get_all(self):
        """POLYMORPHISM: Get all prescriptions"""
        rows = self._execute('''SELECT p.*, 
                                       d.name as doctor_name, 
                                       pt.name as patient_name 
                                FROM prescriptions p
                                JOIN users d ON p.doctor_id = d.user_id
                                JOIN users pt ON p.patient_id = pt.user_id
                                ORDER BY p.created_at DESC''').fetchall()
        return [dict(r) for r in rows]
    
    def get_by_id(self, presc_id):
        """POLYMORPHISM: Get prescription by ID"""
        row = self._execute('''SELECT p.*, 
                                      d.name as doctor_name, 
                                      pt.name as patient_name 
                               FROM prescriptions p
                               JOIN users d ON p.doctor_id = d.user_id
                               JOIN users pt ON p.patient_id = pt.user_id
                               WHERE p.id=?''', (presc_id,)).fetchone()
        return dict(row) if row else None


# ========== PAYMENT REPOSITORY - INHERITS FROM BaseRepository ==========
class PaymentRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all payment-related database operations.
    """
    
    def get_all(self):
        """POLYMORPHISM: Get all payments with doctor and patient names"""
        rows = self._execute(
            '''SELECT p.*, u1.name as patient_name, u2.name as doctor_name
               FROM payments p
               JOIN users u1 ON p.patient_id=u1.user_id
               JOIN users u2 ON p.doctor_id=u2.user_id
               ORDER BY p.created_at DESC'''
        ).fetchall()
        return [dict(r) for r in rows]
    
    def approve(self, payment_id):
        """Approve a payment and credit doctor's earnings"""
        pay = self._execute("SELECT * FROM payments WHERE id=?", (payment_id,)).fetchone()
        if pay:
            self._execute("UPDATE payments SET status='approved' WHERE id=?", (payment_id,))
            
            # Update doctor earnings
            existing = self._execute("SELECT id FROM doctor_earnings WHERE doctor_id=?", 
                                    (pay['doctor_id'],)).fetchone()
            if existing:
                self._execute(
                    "UPDATE doctor_earnings SET total_earned=total_earned+?, available=available+? WHERE doctor_id=?",
                    (pay['amount'], pay['amount'], pay['doctor_id'])
                )
            else:
                self._execute(
                    "INSERT INTO doctor_earnings (doctor_id,total_earned,available) VALUES (?,?,?)",
                    (pay['doctor_id'], pay['amount'], pay['amount'])
                )
            self._commit()
    
    def has_prescription_for_payment(self, payment_id):
        """Check if prescription exists for this payment's appointment"""
        payment = self._execute("SELECT appointment_id FROM payments WHERE id=?", (payment_id,)).fetchone()
        if payment and payment['appointment_id']:
            presc = self._execute("SELECT id FROM prescriptions WHERE appointment_id=?", 
                                 (payment['appointment_id'],)).fetchone()
            return presc is not None
        return False
    
    def get_doctor_earnings(self, doctor_id):
        """Get earnings for a specific doctor"""
        row = self._execute("SELECT * FROM doctor_earnings WHERE doctor_id=?", (doctor_id,)).fetchone()
        return dict(row) if row else {'total_earned': 0, 'available': 0}
    
    def withdraw(self, doctor_id, phone):
        """Withdraw available earnings"""
        row = self._execute("SELECT * FROM doctor_earnings WHERE doctor_id=?", (doctor_id,)).fetchone()
        if row and row['available'] > 0:
            amount = row['available']
            self._execute("UPDATE doctor_earnings SET available=0 WHERE doctor_id=?", (doctor_id,))
            self._execute("UPDATE users SET phone=? WHERE user_id=?", (phone, doctor_id))
            self._commit()
            return True, amount
        return False, 0


# ========== FUNDING REPOSITORY - INHERITS FROM BaseRepository ==========
class FundingRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles all funding campaign-related database operations.
    """
    
    def create_campaign(self, patient_id, title, description, target):
        """Create a new funding campaign"""
        self._execute(
            "INSERT INTO funding_campaigns (patient_id,title,description,target_amount) VALUES (?,?,?,?)",
            (patient_id, title, description, target)
        )
        self._commit()
    
    def get_all(self):
        """POLYMORPHISM: Get all campaigns"""
        rows = self._execute('''SELECT fc.*, u.name as creator_name 
                                FROM funding_campaigns fc 
                                JOIN users u ON fc.patient_id=u.user_id 
                                ORDER BY fc.created_at DESC''').fetchall()
        return [dict(r) for r in rows]
    
    def approve(self, campaign_id):
        """Approve a campaign"""
        self._execute("UPDATE funding_campaigns SET approved=1 WHERE id=?", (campaign_id,))
        self._commit()
    
    def get_approved(self):
        """Get only approved campaigns"""
        rows = self._execute('''SELECT fc.*, u.name as creator_name 
                                FROM funding_campaigns fc 
                                JOIN users u ON fc.patient_id=u.user_id 
                                WHERE fc.approved=1 
                                ORDER BY fc.created_at DESC''').fetchall()
        return [dict(r) for r in rows]
    
    def donate(self, campaign_id, donor_name, amount):
        """Make a donation to a campaign"""
        self._execute(
            "INSERT INTO donations (campaign_id,donor_name,amount) VALUES (?,?,?)",
            (campaign_id, donor_name, amount)
        )
        self._execute(
            "UPDATE funding_campaigns SET raised_amount=raised_amount+? WHERE id=?", 
            (amount, campaign_id)
        )
        self._commit()


# ========== SCHEDULE REPOSITORY - INHERITS FROM BaseRepository ==========
class ScheduleRepository(BaseRepository):
    """
    CHILD CLASS - INHERITS all database methods from BaseRepository.
    Handles doctor schedule-related database operations.
    """
    
    def get_doctor_schedule(self, doctor_id):
        """Get schedule for a specific doctor"""
        rows = self._execute("SELECT * FROM doctor_schedule WHERE doctor_id=?", (doctor_id,)).fetchall()
        return [dict(r) for r in rows]
    
    def set_day_off(self, doctor_id, day, note=""):
        """Mark a day as off for a doctor"""
        existing = self._execute(
            "SELECT id FROM doctor_schedule WHERE doctor_id=? AND day=?", 
            (doctor_id, day)
        ).fetchone()
        
        if existing:
            self._execute(
                "UPDATE doctor_schedule SET available=0,note=? WHERE doctor_id=? AND day=?", 
                (note, doctor_id, day)
            )
        else:
            self._execute(
                "INSERT INTO doctor_schedule (doctor_id,day,available,note) VALUES (?,?,0,?)", 
                (doctor_id, day, note)
            )
        self._commit()
    
    def set_day_available(self, doctor_id, day):
        """Mark a day as available for a doctor"""
        self._execute(
            "UPDATE doctor_schedule SET available=1,note='' WHERE doctor_id=? AND day=?", 
            (doctor_id, day)
        )
        self._commit()


# ========== DATABASE INITIALIZER (Standalone function) ==========
def initialize_db():
    """Initialize database - creates all tables if they don't exist"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Create all tables (same as original)
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_type TEXT NOT NULL,
        name TEXT NOT NULL,
        gender TEXT,
        birth_date TEXT,
        weight REAL,
        age INTEGER,
        nid TEXT UNIQUE NOT NULL,
        degree TEXT,
        specialization TEXT,
        institution TEXT,
        joined_date TEXT,
        user_id TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        approved INTEGER DEFAULT 0,
        fee REAL DEFAULT 500,
        phone TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT NOT NULL,
        doctor_id TEXT NOT NULL,
        problem TEXT,
        status TEXT DEFAULT 'waiting',
        waiting_number INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS prescriptions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id TEXT NOT NULL,
        patient_id TEXT NOT NULL,
        appointment_id INTEGER,
        medicines TEXT NOT NULL,
        notes TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS medicines (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        quantity INTEGER DEFAULT 0,
        price REAL DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS medicine_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT NOT NULL,
        medicine_name TEXT NOT NULL,
        quantity INTEGER DEFAULT 1,
        unit_price REAL,
        total_cost REAL,
        status TEXT DEFAULT 'pending',
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT NOT NULL,
        doctor_id TEXT NOT NULL,
        amount REAL NOT NULL,
        status TEXT DEFAULT 'pending',
        appointment_id INTEGER,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS doctor_earnings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id TEXT UNIQUE NOT NULL,
        total_earned REAL DEFAULT 0,
        available REAL DEFAULT 0
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS doctor_schedule (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id TEXT NOT NULL,
        day TEXT NOT NULL,
        available INTEGER DEFAULT 1,
        note TEXT
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS funding_campaigns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT,
        target_amount REAL NOT NULL,
        raised_amount REAL DEFAULT 0,
        approved INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS donations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_id INTEGER NOT NULL,
        donor_name TEXT DEFAULT 'Anonymous',
        amount REAL NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    
    # Insert permanent admins
    fixed_admins = [
        ("Raju", "242014131"),
        ("Tamid", "242014085"),
        ("Durjoy", "242014211")
    ]
    
    for name, uid in fixed_admins:
        c.execute("SELECT id FROM users WHERE user_id = ?", (uid,))
        if not c.fetchone():
            hashed_pw = hash_password(uid)
            c.execute('''INSERT INTO users 
                         (user_type, name, user_id, password, approved, nid) 
                         VALUES (?, ?, ?, ?, ?, ?)''', 
                      ('admin', name, uid, hashed_pw, 1, f"ADMIN_NID_{uid}"))
    
    conn.commit()
    conn.close()


# ========== DATABASE FACADE (Simplified interface for backward compatibility) ==========
class Database:
    """
    FACADE PATTERN - Provides a simplified interface to all repositories.
    This maintains backward compatibility with existing code.
    """
    
    def __init__(self):
        self.users = UserRepository()
        self.medicines = MedicineRepository()
        self.appointments = AppointmentRepository()
        self.prescriptions = PrescriptionRepository()
        self.payments = PaymentRepository()
        self.funding = FundingRepository()
        self.schedules = ScheduleRepository()
    
    # ========== User Methods (Delegate to UserRepository) ==========
    def nid_exists(self, nid):
        return self.users.nid_exists(nid)
    
    def user_id_exists(self, user_id):
        return self.users.user_id_exists(user_id)
    
    def register_user(self, data):
        return self.users.register(data)
    
    def login_user(self, user_id, password, user_type):
        return self.users.login(user_id, password, user_type)
    
    def login_admin(self, username, password):
        return self.users.login_admin(username, password)
    
    def get_approved_doctors(self):
        return self.users.get_approved_doctors()
    
    def get_all_doctors_interns(self):
        return self.users.get_all_doctors_interns()
    
    def approve_user(self, user_id):
        return self.users.approve_user(user_id)
    
    def reject_user(self, user_id):
        return self.users.reject_user(user_id)
    
    def get_user_by_id(self, user_id):
        return self.users.get_by_id(user_id)
    
    def update_user_fee(self, user_id, fee):
        return self.users.update_fee(user_id, fee)
    
    def get_all_users(self):
        return self.users.get_all()
    
    def delete_user(self, user_id):
        return self.users.delete(user_id)
    
    def get_users_by_type(self, user_type):
        return self.users.get_by_type(user_type)
    
    # ========== Medicine Methods (Delegate to MedicineRepository) ==========
    def get_all_medicines(self):
        return self.medicines.get_all()
    
    def add_medicine(self, name, quantity, price):
        return self.medicines.save({'name': name, 'quantity': quantity, 'price': price})
    
    def update_medicine(self, med_id, name, quantity, price):
        return self.medicines.update(med_id, name, quantity, price)
    
    def delete_medicine(self, med_id):
        return self.medicines.delete(med_id)
    
    def order_medicine(self, patient_id, medicine_name, quantity):
        return self.medicines.order(patient_id, medicine_name, quantity)
    
    def get_all_medicine_orders(self):
        return self.medicines.get_all_orders()
    
    # ========== Appointment Methods (Delegate to AppointmentRepository) ==========
    def book_appointment(self, patient_id, doctor_id, problem):
        return self.appointments.book(patient_id, doctor_id, problem)
    
    def get_patient_appointments(self, patient_id):
        return self.appointments.get_patient_appointments(patient_id)
    
    def get_doctor_patients(self, doctor_id):
        return self.appointments.get_doctor_patients(doctor_id)
    
    def update_appointment_status(self, appt_id, status):
        return self.appointments.update_status(appt_id, status)
    
    def cancel_appointment(self, appt_id):
        return self.appointments.cancel(appt_id)
    
    # ========== Prescription Methods (Delegate to PrescriptionRepository) ==========
    def save_prescription(self, doctor_id, patient_id, appt_id, medicines, notes):
        return self.prescriptions.save(doctor_id, patient_id, appt_id, medicines, notes)
    
    def get_all_prescriptions(self):
        return self.prescriptions.get_all()
    
    # ========== Payment Methods (Delegate to PaymentRepository) ==========
    def get_all_payments(self):
        return self.payments.get_all()
    
    def approve_payment(self, payment_id):
        return self.payments.approve(payment_id)
    
    def has_prescription_for_payment(self, payment_id):
        return self.payments.has_prescription_for_payment(payment_id)
    
    def get_doctor_earnings(self, doctor_id):
        return self.payments.get_doctor_earnings(doctor_id)
    
    def withdraw_earnings(self, doctor_id, phone):
        return self.payments.withdraw(doctor_id, phone)
    
    # ========== Funding Methods (Delegate to FundingRepository) ==========
    def create_campaign(self, patient_id, title, description, target):
        return self.funding.create_campaign(patient_id, title, description, target)
    
    def get_all_campaigns(self):
        return self.funding.get_all()
    
    def approve_campaign(self, campaign_id):
        return self.funding.approve(campaign_id)
    
    def get_approved_campaigns(self):
        return self.funding.get_approved()
    
    def donate_to_campaign(self, campaign_id, donor_name, amount):
        return self.funding.donate(campaign_id, donor_name, amount)
    
    # ========== Schedule Methods (Delegate to ScheduleRepository) ==========
    def get_doctor_schedule(self, doctor_id):
        return self.schedules.get_doctor_schedule(doctor_id)
    
    def set_day_off(self, doctor_id, day, note=""):
        return self.schedules.set_day_off(doctor_id, day, note)
    
    def set_day_available(self, doctor_id, day):
        return self.schedules.set_day_available(doctor_id, day)


# ========== SINGLETON INSTANCE (For backward compatibility) ==========
_db_instance = None

def get_db():
    """Singleton pattern - returns the same Database instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance


# ========== BACKWARD COMPATIBILITY WRAPPERS ==========
# These maintain compatibility with existing code that expects functions

def get_connection():
    """Legacy function - returns a raw connection"""
    return sqlite3.connect(DB_PATH)

# User functions (backward compatible)
def nid_exists(nid):
    return get_db().nid_exists(nid)

def user_id_exists(user_id):
    return get_db().user_id_exists(user_id)

def register_user(data):
    return get_db().register_user(data)

def login_user(user_id, password, user_type):
    return get_db().login_user(user_id, password, user_type)

def login_admin(username, password):
    return get_db().login_admin(username, password)

def get_approved_doctors():
    return get_db().get_approved_doctors()

def get_all_doctors_interns():
    return get_db().get_all_doctors_interns()

def approve_user(user_id):
    return get_db().approve_user(user_id)

def reject_user(user_id):
    return get_db().reject_user(user_id)

def get_user_by_id(user_id):
    return get_db().get_user_by_id(user_id)

def update_user_fee(user_id, fee):
    return get_db().update_user_fee(user_id, fee)

def get_all_users():
    return get_db().get_all_users()

def delete_user(user_id):
    return get_db().delete_user(user_id)

def get_users_by_type(user_type):
    return get_db().get_users_by_type(user_type)

# Medicine functions
def get_all_medicines():
    return get_db().get_all_medicines()

def add_medicine(name, quantity, price):
    return get_db().add_medicine(name, quantity, price)

def update_medicine(med_id, name, quantity, price):
    return get_db().update_medicine(med_id, name, quantity, price)

def delete_medicine(med_id):
    return get_db().delete_medicine(med_id)

def order_medicine(patient_id, medicine_name, quantity):
    return get_db().order_medicine(patient_id, medicine_name, quantity)

def get_all_medicine_orders():
    return get_db().get_all_medicine_orders()

# Appointment functions
def book_appointment(patient_id, doctor_id, problem):
    return get_db().book_appointment(patient_id, doctor_id, problem)

def get_patient_appointments(patient_id):
    return get_db().get_patient_appointments(patient_id)

def get_doctor_patients(doctor_id):
    return get_db().get_doctor_patients(doctor_id)

def update_appointment_status(appt_id, status):
    return get_db().update_appointment_status(appt_id, status)

def cancel_appointment(appt_id):
    return get_db().cancel_appointment(appt_id)

# Prescription functions
def save_prescription(doctor_id, patient_id, appt_id, medicines, notes):
    return get_db().save_prescription(doctor_id, patient_id, appt_id, medicines, notes)

def get_all_prescriptions():
    return get_db().get_all_prescriptions()

# Payment functions
def get_all_payments():
    return get_db().get_all_payments()

def approve_payment(payment_id):
    return get_db().approve_payment(payment_id)

def has_prescription_for_payment(payment_id):
    return get_db().has_prescription_for_payment(payment_id)

def get_doctor_earnings(doctor_id):
    return get_db().get_doctor_earnings(doctor_id)

def withdraw_earnings(doctor_id, phone):
    return get_db().withdraw_earnings(doctor_id, phone)

# Funding functions
def create_campaign(patient_id, title, description, target):
    return get_db().create_campaign(patient_id, title, description, target)

def get_all_campaigns():
    return get_db().get_all_campaigns()

def approve_campaign(campaign_id):
    return get_db().approve_campaign(campaign_id)

def get_approved_campaigns():
    return get_db().get_approved_campaigns()

def donate_to_campaign(campaign_id, donor_name, amount):
    return get_db().donate_to_campaign(campaign_id, donor_name, amount)

# Schedule functions
def get_doctor_schedule(doctor_id):
    return get_db().get_doctor_schedule(doctor_id)

def set_day_off(doctor_id, day, note=""):
    return get_db().set_day_off(doctor_id, day, note)

def set_day_available(doctor_id, day):
    return get_db().set_day_available(doctor_id, day)