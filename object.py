import random
import string
import subprocess
import os
from datetime import datetime

# Function to generate a random satellite name (3 characters)
def generate_satellite_name():
    return ''.join(random.choices(string.digits + string.ascii_lowercase, k=3))

# Function to generate a random centre name (3 uppercase alphabets)
def generate_centre_name():
    return ''.join(random.choices(string.ascii_uppercase, k=3))

# Function to generate a random 4-digit orbit number
def generate_orbit_number():
    return str(random.randint(1000, 9999))

# Function to generate a random date in ddMonthYYYY format
def generate_date():
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    day = random.randint(1, 31)
    month = random.choice(month_names)
    year = random.randint(2000, 2030)
    
    # Format the day to two digits
    day = f'{day:02}'
    
    return f'{day}{month}{year}'

# Function to generate a random object name in the specified format
def generate_object_name():
    satellite = generate_satellite_name()
    centre = generate_centre_name()
    orbit = generate_orbit_number()
    date = generate_date()
    
    return f'{satellite}{centre}{orbit}{date}'

# Function to create an empty file with the object name using the touch command
def create_local_file(object_name):
    try:
        # Use the touch command to create an empty file
        subprocess.run(f'touch test/f{object_name}.txt', shell=True, check=True)
        print(f"Created file: f{object_name}.txt")
    except subprocess.CalledProcessError as e:
        print(f"Error creating file {object_name}: {e}")

# Function to upload the file to S3 using AWS CLI
def upload_to_s3(object_name):
    # Define your bucket URL
    
    # Construct the AWS CLI command to upload the object
    command = f'aws --no-verify-ssl --endpoint-url=https://qas.private.nrsc.gov.in s3 cp test/f{object_name}.txt s3://test/notif_test/seg/ --metadata "type=ots"'
    print(command)
    try:
        # Execute the command using subprocess
        subprocess.run(command, shell=True, check=True)
#       print(f"Successfully uploaded {object_name} to {bucket_url}")
    except subprocess.CalledProcessError as e:
        print(f"Error uploading {object_name}: {e}")

# Generate and handle 10 random object names
for _ in range(100):
#    obj_name = generate_object_name()
    
   # Create the file first using touch
    create_local_file(_)
    
    # Then upload the created file to S3
    upload_to_s3(_)
    
    # Optionally, remove the file after upload (uncomment next line if you want to clean up)
input()
print("starting delete")    # os.remove(obj_name)
files=os.listdir("/home/mgmt/project/test/")
for file in files:
	print(file)
	command = f'aws --no-verify-ssl --endpoint-url=https://qas.private.nrsc.gov.in s3 rm  s3://test/notif_test/seg/{file}'
	subprocess.run(command,shell=True,check=True)


