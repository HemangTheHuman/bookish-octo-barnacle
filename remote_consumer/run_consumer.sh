#!/bin/bash
cd $1
tar -xvf Python-3.13.3.tgz
cd Python-3.13.3
./configure --prefix=$HOME/python
make -j$(nproc)
make install
export PATH=$HOME/python/bin:$PATH
cd ..


export PATH=$HOME/python/bin:$PATH
PYTHON=$HOME/python/bin/python3

echo "Installing packages from wheel files..."

# Install in dependency order
$PYTHON -m pip install six-1.17.0-py2.py3-none-any.whl
$PYTHON -m pip install python_dateutil-2.9.0.post0-py2.py3-none-any.whl
$PYTHON -m pip install urllib3-2.4.0-py3-none-any.whl
$PYTHON -m pip install jmespath-1.0.1-py3-none-any.whl
$PYTHON -m pip install botocore-1.38.22-py3-none-any.whl
$PYTHON -m pip install s3transfer-0.13.0-py3-none-any.whl
$PYTHON -m pip install boto3-1.38.22-py3-none-any.whl

$PYTHON -m pip install dnspython-2.7.0-py3-none-any.whl
$PYTHON -m pip install pymongo-4.13.0-cp313-cp313-manylinux_2_17_x86_64.manylinux2014_x86_64.whl

$PYTHON -m pip install confluent_kafka-2.10.0-cp313-cp313-manylinux_2_28_x86_64.whl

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

echo "Service $SERVICE_NAME started successfully