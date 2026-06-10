from confluent_kafka import Consumer ,KafkaException,KafkaError
import json
consumer=Consumer({
    "bootstrap.servers":"10.1.11.224:9092",
    "group.id":"mygroup",
    "auto.offset.reset":"earliest"
})
consumer.subscribe(["dpqas"])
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
            print(f"consumed message: {msg.value().decode("utf-8")}")

finally:
    consumer.close()
