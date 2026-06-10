import subprocess

def run_cmd(command):
    print(f"Running: {command}")
    result = subprocess.run(command, shell=True)
    if result.returncode != 0:
        print(f"Command failed: {command}")
        exit(1)

# === Step 1: Get user input ===
bucket_name = input("Enter bucket name (used for naming only): ").strip()
target_user = input("Enter target system username: ").strip()
target_ip = input("Enter target system IP: ").strip()

remote_path = f"/home/{target_user}/{bucket_name}"

# === Step 2: Transfer all files ===
print("\nTransferring files to remote system...")
run_cmd(f"scp -r . {target_user}@{target_ip}")

# === Step 3: SSH and execute remote install and setup ===
install_script = f'''
set -e
mkdir {bucket_name}
cd {remote_path}

# Check if python3.13 is installed
PY_VER=$(python3 --version 2>&1 || true)

if [[ "$PY_VER" != *"3.13"* ]]; then
    echo "Python 3.13 not found. Installing from source..."

    TGZ_FILE=$(ls Python-3.*.tgz | head -n1)
    if [[ -z "$TGZ_FILE" ]]; then
        echo "No Python source .tgz file found!"
        exit 1
    fi

    tar -xvf $TGZ_FILE
    cd Python-3.13*
    ./configure --prefix=$HOME/python
    make -j$(nproc)
    make install
    export PATH=$HOME/python/bin:$PATH
    cd ..
else
    echo "Python 3.13 is already installed."
fi

export PATH=$HOME/python/bin:$PATH
PYTHON=$HOME/python/bin/python3

echo "Installing packages from wheel files..."

# Install in dependency order
$PYTHON -m pip install six-1.16.0-py3-none-any.whl
$PYTHON -m pip install python_dateutil-2.8.2-py2.py3-none-any.whl
$PYTHON -m pip install urllib3-2.0.7-py3-none-any.whl
$PYTHON -m pip install jmespath-1.0.1-py3-none-any.whl
$PYTHON -m pip install botocore-1.31.63-py3-none-any.whl
$PYTHON -m pip install s3transfer-0.7.0-py3-none-any.whl
$PYTHON -m pip install boto3-1.28.63-py3-none-any.whl

$PYTHON -m pip install dnspython-2.4.2-py3-none-any.whl
$PYTHON -m pip install pymongo-4.6.1-cp39-cp39-manylinux_2_28_x86_64.whl

$PYTHON -m pip install confluent_kafka-2.3.0-cp39-cp39-manylinux_2_28_x86_64.whl

echo "Creating systemd service..."

SERVICE_NAME="{bucket_name}.service"

cat <<EOF | sudo tee /etc/systemd/system/$SERVICE_NAME
[Unit]
Description=Python App from {bucket_name}
After=network.target

[Service]
SERVICE_NAME="{bucket_name}.service"

cat <<EOF | sudo tee /etc/systemd/system/$SERVICE_NAME
[Unit]
Description=Python App from {bucket_name}
After=network.target

[Service]
User={target_user}
Environment=PATH=/home/{target_user}/python/bin
WorkingDirectory={remote_path}
ExecStart=/home/{target_user}/python/bin/python3 {remote_path}/main.py {bucket_name}
Restart=always

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reexec
sudo systemctl daemon-reload
sudo systemctl enable $SERVICE_NAME
sudo systemctl start $SERVICE_NAME

echo "Service $SERVICE_NAME started successfully"
'''
escaped_script=install_script.replace('"','\\"').replace('$','\\$')
print("Setting up...")
run_cmd(f'ssh {target_user}@{target_ip} "bash -c \\"{escaped_script}\\""')