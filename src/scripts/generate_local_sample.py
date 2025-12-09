import csv
import random
import time
from datetime import datetime, timedelta

def generate_local_sample(filename="local_sample_data.csv", num_rows=1_000_000):
    print(f"Generating {num_rows} rows locally to {filename}...")
    
    categories = ['Electronics', 'Clothing', 'Groceries', 'Home', 'Books']
    start_date = datetime.now() - timedelta(days=365)
    
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['id', 'customer_id', 'amount', 'category', 'event_date'])
        
        for i in range(num_rows):
            # Efficient random generation
            customer_id = random.randint(1, 10000)
            amount = round(random.uniform(5.0, 500.0), 2)
            category = random.choice(categories)
            event_date = (start_date + timedelta(days=random.randint(0, 365))).strftime('%Y-%m-%d')
            
            writer.writerow([i, customer_id, amount, category, event_date])
            
            if i % 100000 == 0:
                print(f"Generated {i} rows...", end='\r')
                
    print(f"\nDone! File size: ~{num_rows * 50 / 1024 / 1024:.2f} MB")

if __name__ == "__main__":
    generate_local_sample()
