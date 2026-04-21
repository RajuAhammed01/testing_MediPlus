import tkinter as tk
from tkinter import messagebox
import database
from styles import *

class AdminLoginWindow:
    """Admin login screen before accessing AdminPortal"""
    
    def __init__(self, root, login_success_callback):
        self.root = root
        self.login_success_callback = login_success_callback
        self.setup_ui()
    
    def setup_ui(self):
        """Create the admin login interface"""
        # Clear existing content
        for widget in self.root.winfo_children():
            widget.destroy()
        
        self.root.title("MediPlus - Admin Login")
        self.root.geometry("500x400")
        
        # Main container
        main_frame = tk.Frame(self.root, bg=NAVY)
        main_frame.pack(fill="both", expand=True)
        
        # Header
        header = tk.Frame(main_frame, bg=NAVY, pady=40)
        header.pack(fill="x")
        tk.Label(header, text="🔐 ADMIN PORTAL", 
                font=("Georgia", 24, "bold"), 
                fg=GOLD, bg=NAVY).pack()
        tk.Label(header, text="Secure Administrator Access", 
                font=FONT_BODY, fg=WHITE, bg=NAVY).pack(pady=5)
        
        # Login Form Card
        card_outer, card = make_card(main_frame, padx=40, pady=30)
        card_outer.pack(pady=40, padx=50, fill="both", expand=True)
        
        # Username
        tk.Label(card, text="ADMIN USERNAME", 
                font=FONT_SUB, fg=NAVY, bg=WHITE).pack(anchor="w", pady=(0, 5))
        self.username_entry = make_entry(card, width=30)
        self.username_entry.pack(fill="x", pady=(0, 15), ipady=8)
        
        # Password
        tk.Label(card, text="PASSWORD", 
                font=FONT_SUB, fg=NAVY, bg=WHITE).pack(anchor="w", pady=(0, 5))
        self.password_entry = make_entry(card, width=30, show="•")
        self.password_entry.pack(fill="x", pady=(0, 20), ipady=8)
        
        # Login Button
        make_button(card, "LOGIN", self.do_login, 
                   color=GOLD, pady=12, padx=30).pack(pady=10)
        
        # Bind Enter key
        self.password_entry.bind("<Return>", lambda e: self.do_login())
        self.username_entry.bind("<Return>", lambda e: self.do_login())
        
        # Focus on username
        self.username_entry.focus()
    
    def do_login(self):
        """Perform admin authentication"""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showwarning("Login Failed", "Please enter both username and password")
            return
        
        # Call the database login_admin function
        admin_user = database.login_admin(username, password)
        
        if admin_user:
            messagebox.showinfo("Success", f"Welcome back, {username}!")
            # Call the success callback with the admin user data
            self.login_success_callback(admin_user)
        else:
            messagebox.showerror("Access Denied", 
                               "Invalid admin credentials.\nPlease check your username and password.")
            self.password_entry.delete(0, tk.END)
            self.username_entry.focus()