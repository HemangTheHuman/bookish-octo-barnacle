import subprocess
import json

def run_cmd_capture(command):
    """Runs a shell command and returns stdout"""
    print(f"Running: {command}")
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Command failed: {command}")
        print(result.stderr)
        exit(1)
    return result.stdout

def configure_activescale(bucket_name):
    print("\n--- ActiveScale Kafka Notification Setup ---")
    # Login non-interactively
    login_cmd = f'/home/mgmt/project/KafkaProject/asci/ascli login '
    run_cmd(login_cmd)

    # Fetch current config
    print("Fetching current notification config...")
    raw_config = run_cmd_capture("/home/mgmt/project/KafkaProject/asci/ascli object-notification setup show")
    current_config = json.loads(raw_config)
    # print(raw_config)
    # Compute next key
    # print(current_config.get("topicResource", {}).keys())
    numeric_keys = [int(k) for k in current_config.get("topicResource", {}).keys()]
    # print(numeric_keys)
    next_key = str(max(numeric_keys) + 1) if numeric_keys else "0"

    # Append new topic resource
    new_topic = {
        "topicnames": [bucket_name],
        "notificationConnection": {
            "ipPorts": [
                {"ip": "10.1.11.224", "port": 9092}
            ],
            "caCertGuid": "",
            "caCertName": "",
            "clientSslKeypairGuid": "",
            "clientSslKeypairName": "",
            "enableHostNameVerification": False
        }
    }

    # if "topicResource" not in current_config:
    #     current_config["topicResource"] = {}

    current_config["topicResource"][next_key] = new_topic

    # Write back to file
    config_path = "configs/ascli_config.json"
    with open(config_path, "w") as f:
        json.dump(current_config, f, indent=2)

    # # Apply new config
    print(f"Applying updated config with new topic key '{next_key}'...")
    run_cmd(f"ascli object-notification setup configure --configFile {config_path}")
    print("✅ ActiveScale configuration updated.\n")
    return next_key


def run_cmd(command):
    print(f"Running: {command}")
    result = subprocess.run(command, shell=True)
    if result.returncode != 0:
        print(f"Command failed: {command}")
        exit(1)

# === Step 1: Get user input ===
bucket_name = input("Enter bucket name (used for naming only): ").strip()



ask=input("Create new topic for the bucket? Y/N : ")
if ask=="y" or ask=="Y":
    print("creating new topic")
    run_cmd(f"/home/mgmt/project/KafkaProject/kafka_2.13-3.9.0/bin/kafka-topics.sh --create --topic {bucket_name} --bootstrap-server 10.1.11.224:9092 || true")
    print("topic created")


ask=input("Configure ActiveScale? Y/N : ")
if ask=="y" or ask=="Y":
    print("configuring active scale")
    next_key=configure_activescale(bucket_name)
    print("active Scale Configured")
else:
    next_key=input("enter topic key: ")

ask=input("Configure AWS Bucket? Y/N : ")
if ask=="y" or ask=="Y":
    print("configuring aws bucket")
    arn=f"arn:aws:sns:us-east-1:{next_key}:{bucket_name}"
    aws_config={
        "TopicConfigurations":[
            {
                "Events":["s3:ObjectCreated:*","s3:ObjectRemoved:*"],
                "TopicArn":arn
            }
        ]
    }
    config_file =f"configs/{bucket_name}_config.json"
    run_cmd(f"touch {config_file}")
    print(aws_config)
    with open(config_file,"w") as f:
        json.dump(aws_config,f,indent=2)
    # run_cmd(f"aws s3api put-bucket-notification-configuration --bucket {bucket_name} --notification-configuration file://{config_file} --endpoint-url https://qas.nrsc.gov.in")
    print("bucket configured")

    
ask=input("Set Consumer as a service in Target? Y/N : ")
if ask=="y" or ask=="Y":
    target_user = input("Enter target system username (the user must have sudo access): ").strip()
    target_ip = input("Enter target system IP(the user must have sudo access): ").strip()

    remote_path = f"/home/{target_user}/{bucket_name}"




    # === Step 2: Transfer all files ===
    ask=input("Transfer packages to remote system? Y/N : ")
    if ask=="y" or ask=="Y":
        print("\n ----Transferring files to remote system---")
        run_cmd(f"scp -r . {target_user}@{target_ip}:{remote_path}")
    print(f'''\n\n
    after logging in run the following command:\n
    =========================================================\n
    chmod +x {bucket_name}/run_consumer.sh \n
    ./{bucket_name}/run_consumer.sh {bucket_name}
    \n\n''')
    
    run_cmd(f'ssh {target_user}@{target_ip}')
    # print("all done")
