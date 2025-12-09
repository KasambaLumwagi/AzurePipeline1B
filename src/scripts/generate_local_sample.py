import csv
import random
import hashlib
from datetime import datetime, timedelta

# Simple lists for generation without external dependencies
FIRST_NAMES = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth",
               "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen"]
LAST_NAMES =  ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
               "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"]
DOMAINS =     ["gmail.com", "yahoo.com", "hotmail.com", "outlook.com"]
CITIES =      ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix"]
STATES =      ["NY", "CA", "IL", "TX", "AZ"]

def generate_local_sample(filename="local_individuals_sample.csv", num_rows=1000):
    print(f"Generating {num_rows} realistic individual records to {filename}...")
    
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['user_id', 'first_name', 'last_name', 'email', 'dob', 'city', 'state', 'signup_date', 'credit_score', 'is_active'])
        
        for i in range(num_rows):
            fn = random.choice(FIRST_NAMES)
            ln = random.choice(LAST_NAMES)
            domain = random.choice(DOMAINS)
            email = f"{fn.lower()}.{ln.lower()}@{domain}"
            
            # Random DOB (18 to 80 years ago)
            start_dob = datetime.now() - timedelta(days=80*365)
            dob = (start_dob + timedelta(days=random.randint(0, 62*365))).strftime('%Y-%m-%d')
            
            city_idx = random.randint(0, len(CITIES)-1)
            city = CITIES[city_idx]
            state = STATES[city_idx] # Simple correlation
            
            signup_date = (datetime.now() - timedelta(days=random.randint(0, 1000))).strftime('%Y-%m-%d')
            credit_score = random.randint(300, 850)
            is_active = random.choice([True, False])
            
            writer.writerow([i, fn, ln, email, dob, city, state, signup_date, credit_score, is_active])
            
    print(f"Done! Created {filename}")

if __name__ == "__main__":
    generate_local_sample()
