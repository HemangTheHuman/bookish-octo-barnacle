from confluent_kafka import Consumer ,KafkaException,KafkaError
import pymongo
import json
import sys
import boto3
bucket_name=sys.argv[1]
print(bucket_name)
s3=boto3.client("s3",endpoint_url="https://qas.private.nrsc.gov.in")
# response=s3.head_object(Bucket="project",Key="meta_test.txt")
# print(response)

consumer=Consumer({
    "bootstrap.servers":"10.1.11.224:9092",
    "group.id":"mygroup",
    "auto.offset.reset":"earliest"
})

client=pymongo.MongoClient("mongodb://10.1.11.224:27017/")
db = client['DPQAS']
collection=db["notification_collection"]

consumer.subscribe([bucket_name])
try:
    while True:
        msg=consumer.poll(1.0)
        if msg is None:
            continue
        if msg.error():
            if msg.error().code()== KafkaError._PARTITION_EOF:
                print(f"End of partition reached {msg.topic()} {msg.partition()}")
            else:
                raise KafkaException(msg.error())
        else:
            # print(f"consumed message: {msg.value().decode("utf-8")}")
            notif=json.loads(msg.value().decode("utf-8"))
            # print(notif.type)
            bucket=notif["Records"][0]["s3"]["bucket"]["name"]
            print(bucket)
            key=notif['Records'][0]["s3"]["object"]['key'].replace("%2F","/")
            print(key)
            if "ObjectCreated" in notif['Records'][0]["eventName"]:
                response=s3.head_object(Bucket=bucket,Key=key)
                notif["metadata"]=response
            collection.insert_one(notif)
            # pprint(notif)
            

finally:
    consumer.close()






    
