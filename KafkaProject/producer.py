from confluent_kafka import Producer
import json
conf={
    "bootstrap.servers":'10.1.11.224:9092',
    "client.id": 'test-producer'
}

producer= Producer(conf)
def delivery_report(err,msg):
    if err is not None:
        print(f"Message Delivery failed:{err}")
    else:
        print(f"Message Delivered to {msg.topic} [{msg.partition()}]")

producer=Producer({"bootstrap.servers":"10.1.11.224:9092"})

producer.produce("dpqas",value="Hello, asdfgasdgfrom 224", callback=delivery_report)
producer.flush()



